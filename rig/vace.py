import glob
import json
import math
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

FPS = 16
CHUNK_FRAMES = 81
CHUNK_STEP = 80
MAX_DURATION_SECONDS = 20
MAX_VIDEO_BYTES = 100 * 1024 * 1024
DIFFUSION_MODEL = "wan2.1_vace_14B_fp16.safetensors"
TEXT_ENCODER = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
VAE_MODEL = "wan_2.1_vae.safetensors"


def _run(command, timeout=300):
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Command failed")[-1800:])
    return result.stdout


def _probe(path):
    data = json.loads(_run([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path
    ]))
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise ValueError("The uploaded file does not contain a video stream")
    duration = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise ValueError("Could not determine the source video's duration")
    if duration > MAX_DURATION_SECONDS:
        raise ValueError(
            f"Wan VACE video-to-video currently accepts clips up to {MAX_DURATION_SECONDS} seconds. "
            "Trim the source clip and upload it again."
        )
    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    if width < 1 or height < 1:
        raise ValueError("Could not determine the source video's dimensions")
    audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    scale = min(1280 / width, 720 / height, 1.0)
    out_width = max(16, int(width * scale) // 16 * 16)
    out_height = max(16, int(height * scale) // 16 * 16)
    return {
        "duration": duration,
        "width": out_width,
        "height": out_height,
        "has_audio": audio,
    }


def build_workflow(video_filename, prompt, reference_filename, width, height,
                   strength, seed, filename_prefix, length=CHUNK_FRAMES):
    workflow = {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": DIFFUSION_MODEL, "weight_dtype": "default"},
        },
        "2": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": TEXT_ENCODER, "type": "wan"},
        },
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": VAE_MODEL}},
        "4": {"class_type": "LoadVideo", "inputs": {"file": video_filename}},
        "5": {"class_type": "GetVideoComponents", "inputs": {"video": ["4", 0]}},
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["2", 0], "text": prompt},
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "clip": ["2", 0],
                "text": "low quality, flicker, jitter, unstable geometry, warped anatomy, "
                        "duplicate subjects, malformed hands, text, watermark, compression artifacts",
            },
        },
        "8": {
            "class_type": "WanVaceToVideo",
            "inputs": {
                "positive": ["6", 0],
                "negative": ["7", 0],
                "vae": ["3", 0],
                "width": width,
                "height": height,
                "length": length,
                "batch_size": 1,
                "strength": strength,
                "control_video": ["5", 0],
            },
        },
        "9": {
            "class_type": "ModelSamplingSD3",
            "inputs": {"model": ["1", 0], "shift": 8.0},
        },
        "10": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["9", 0],
                "positive": ["8", 0],
                "negative": ["8", 1],
                "latent_image": ["8", 2],
                "seed": seed,
                "steps": 20,
                "cfg": 6.0,
                "sampler_name": "uni_pc",
                "scheduler": "simple",
                "denoise": 1.0,
            },
        },
        "11": {
            "class_type": "TrimVideoLatent",
            "inputs": {"samples": ["10", 0], "trim_amount": ["8", 3]},
        },
        "12": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["11", 0], "vae": ["3", 0]},
        },
        "13": {
            "class_type": "CreateVideo",
            "inputs": {"images": ["12", 0], "fps": float(FPS)},
        },
        "14": {
            "class_type": "SaveVideo",
            "inputs": {
                "video": ["13", 0],
                "filename_prefix": filename_prefix,
                "format": "mp4",
                "codec": {"codec": "h264"},
            },
        },
    }
    if reference_filename:
        workflow["15"] = {
            "class_type": "LoadImage",
            "inputs": {"image": reference_filename, "upload": "image"},
        }
        workflow["8"]["inputs"]["reference_image"] = ["15", 0]
    return workflow


def generate_video(source_path, prompt, comfy, reference_path=None, strength=0.9, progress_callback=None, reference_images_supported=True):
    from PIL import Image
    from rig import comfy as comfy_module
    from urllib.parse import urlencode
    from urllib.request import urlopen

    if not os.path.isfile(source_path):
        raise FileNotFoundError("Source video upload is missing")
    if os.path.getsize(source_path) > MAX_VIDEO_BYTES:
        raise ValueError("Source video exceeds the 100 MB upload limit")
    if not prompt or not prompt.strip():
        raise ValueError("A transformation prompt is required")
    strength = max(0.1, min(1.0, float(strength)))
    info = _probe(source_path)
    if progress_callback:
        progress_callback("source_probed", {"duration": info["duration"], "width": info["width"], "height": info["height"], "has_audio": info["has_audio"]})
    work = tempfile.mkdtemp(prefix="rig-vace-")
    deadline = time.monotonic() + 6900
    try:
        source_frames = os.path.join(work, "source-frames")
        os.makedirs(source_frames)
        pattern = os.path.join(source_frames, "frame-%06d.png")
        _run([
            "ffmpeg", "-y", "-i", source_path,
            "-vf", f"fps={FPS},scale={info['width']}:{info['height']}:flags=lanczos,setsar=1",
            "-vsync", "0", "-start_number", "0", pattern,
        ], timeout=300)
        frames = sorted(glob.glob(os.path.join(source_frames, "frame-*.png")))
        if not frames:
            raise ValueError("No usable frames could be decoded from the source video")
        if len(frames) > MAX_DURATION_SECONDS * FPS:
            frames = frames[:MAX_DURATION_SECONDS * FPS]
        source_count = len(frames)
        if source_count < 1:
            raise ValueError("The source video contains no usable frames")
        if progress_callback:
            progress_callback("source_frames_decoded", {"frames": source_count, "fps": FPS, "source_dimensions": [info["width"], info["height"]]})

        reference_name = None
        if reference_path:
            if not os.path.isfile(reference_path):
                raise FileNotFoundError("Style reference image is missing")
            reference_name = comfy.upload(reference_path, "rig-vace-style-" + uuid.uuid4().hex + ".png")
            if progress_callback:
                progress_callback("reference_uploaded", {"comfy_filename": reference_name, "graph_input": "WanVaceToVideo.reference_image"})

        final_frames = os.path.join(work, "final-frames")
        os.makedirs(final_frames)
        chunk_count = 0
        previous_output_frame = None

        chunk_start = 0
        while chunk_start < source_count:
            remaining = source_count - chunk_start
            actual_count = min(CHUNK_FRAMES, remaining)
            chunk_dir = os.path.join(work, f"chunk-{chunk_count:03d}")
            os.makedirs(chunk_dir)
            selected = frames[chunk_start:chunk_start + actual_count]
            for index, source_frame in enumerate(selected):
                shutil.copy2(source_frame, os.path.join(chunk_dir, f"frame-{index:06d}.png"))
            last = selected[-1]
            model_length = min(CHUNK_FRAMES, max(1, math.ceil((actual_count - 1) / 4) * 4 + 1))
            for index in range(actual_count, model_length):
                shutil.copy2(last, os.path.join(chunk_dir, f"frame-{index:06d}.png"))

            segment_path = os.path.join(work, f"source-{chunk_count:03d}.mp4")
            _run([
                "ffmpeg", "-y", "-framerate", str(FPS),
                "-i", os.path.join(chunk_dir, "frame-%06d.png"),
                "-frames:v", str(model_length), "-an", "-c:v", "libx264",
                "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", segment_path,
            ], timeout=300)
            video_name = comfy.upload_file(
                segment_path, "rig-vace-source-" + uuid.uuid4().hex + ".mp4"
            )

            chunk_reference = reference_name
            if not chunk_reference and previous_output_frame and reference_images_supported:
                chunk_reference = comfy.upload(
                    previous_output_frame,
                    "rig-vace-continuity-" + uuid.uuid4().hex + ".png",
                )

            workflow = build_workflow(
                video_filename=video_name,
                prompt=prompt.strip(),
                reference_filename=chunk_reference,
                width=info["width"],
                height=info["height"],
                strength=strength,
                seed=int.from_bytes(os.urandom(4), "big"),
                filename_prefix="video/rig-vace-" + uuid.uuid4().hex,
                length=model_length,
            )
            if progress_callback:
                progress_callback("vace_chunk_prepared", {
                    "chunk": chunk_count + 1,
                    "source_video_filename": video_name,
                    "graph_inputs": {
                        "LoadVideo.file": video_name,
                        "GetVideoComponents.video": ["4", 0],
                        "WanVaceToVideo.control_video": ["5", 0],
                        "WanVaceToVideo.reference_image": ["15", 0] if chunk_reference else None
                    },
                    "frames": model_length,
                    "strength": strength
                })
            remaining_time = int(deadline - time.monotonic())
            if remaining_time < 60:
                raise TimeoutError("VACE generation exceeded the 115-minute job budget")
            media = comfy_module.run_media(
                workflow, timeout=min(remaining_time, 2400),
                progress_callback=progress_callback
            )
            videos = [item for item in media if item.get("media_type") == "video"]
            if not videos:
                raise RuntimeError("Wan VACE completed without returning a video file")
            output = videos[0]
            if progress_callback:
                progress_callback("vace_chunk_completed", {"chunk": chunk_count + 1, "output_filename": output.get("filename"), "media_type": output.get("media_type")})
            query = urlencode({
                "filename": output["filename"],
                "subfolder": output.get("subfolder", ""),
                "type": output.get("type", "output"),
            })
            with urlopen("http://127.0.0.1:8188/api/view?" + query, timeout=300) as response:
                generated_bytes = response.read()
            if output.get("type", "output") == "output":
                subfolder = Path(output.get("subfolder", ""))
                if ".." not in subfolder.parts:
                    saved_path = os.path.abspath(os.path.join(
                        "/vol/library/files", *subfolder.parts,
                        Path(output["filename"]).name
                    ))
                    output_root = os.path.abspath("/vol/library/files") + os.sep
                    if saved_path.startswith(output_root) and os.path.isfile(saved_path):
                        os.remove(saved_path)
            generated_path = os.path.join(work, f"generated-{chunk_count:03d}.mp4")
            with open(generated_path, "wb") as handle:
                handle.write(generated_bytes)

            decoded_dir = os.path.join(work, f"decoded-{chunk_count:03d}")
            os.makedirs(decoded_dir)
            _run([
                "ffmpeg", "-y", "-i", generated_path,
                "-vf", f"fps={FPS}", "-vsync", "0", "-start_number", "0",
                os.path.join(decoded_dir, "frame-%06d.png"),
            ], timeout=300)
            generated_frames = sorted(glob.glob(os.path.join(decoded_dir, "frame-*.png")))
            if len(generated_frames) < actual_count:
                raise RuntimeError(
                    f"VACE chunk {chunk_count + 1} returned {len(generated_frames)} frames; "
                    f"{actual_count} were required"
                )
            skip = 1 if chunk_start else 0
            for frame_index in range(skip, actual_count):
                destination = os.path.join(final_frames, f"frame-{len(os.listdir(final_frames)):06d}.png")
                shutil.copy2(generated_frames[frame_index], destination)
            previous_output_frame = generated_frames[actual_count - 1]
            chunk_count += 1
            if chunk_start + CHUNK_FRAMES >= source_count:
                break
            chunk_start += CHUNK_STEP

        final_video = os.path.join(work, "vace-video.mp4")
        _run([
            "ffmpeg", "-y", "-framerate", str(FPS),
            "-i", os.path.join(final_frames, "frame-%06d.png"),
            "-frames:v", str(source_count), "-c:v", "libx264", "-preset", "medium",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", final_video,
        ], timeout=600)

        final_with_audio = final_video
        if info["has_audio"]:
            final_with_audio = os.path.join(work, "vace-video-audio.mp4")
            _run([
                "ffmpeg", "-y", "-i", final_video, "-i", source_path,
                "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                final_with_audio,
            ], timeout=600)

        result_name = "rig-vace-" + uuid.uuid4().hex + ".mp4"
        result_path = os.path.join(work, result_name)
        shutil.copy2(final_with_audio, result_path)
        return {
            "path": result_path,
            "filename": result_name,
            "width": info["width"],
            "height": info["height"],
            "fps": FPS,
            "frames": source_count,
            "chunks": chunk_count,
            "duration": round(source_count / FPS, 3),
            "audio_preserved": info["has_audio"],
            "strength": strength,
            "workflow": "wan2.1_vace_14B_video_to_video",
            "work_dir": work,
        }
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise
