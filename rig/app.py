import modal, os

app = modal.App("rig")
vol = modal.Volume.from_name("rig-vol", create_if_missing=True)
jobs = modal.Dict.from_name("rig-jobs", create_if_missing=True)
hf = modal.Secret.from_name("hf")

VOL = "/vol"
OUT = f"{VOL}/out"
REJ = f"{VOL}/reject"
REF = f"{VOL}/ref"
MOD = f"{VOL}/models"

GPU = {"caption": "T4", "qc": "T4", "still": "L40S", "detail": "L40S",
       "upscale": "L40S", "swap": "L40S", "face": "L40S", "tts": "T4",
       "sfx": "T4", "lipsync": "L40S", "mux": "T4", "video": "A100-80GB",
       "train": "A100-80GB"}

SP = "/usr/local/lib/python3.11/site-packages/nvidia"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git", "ffmpeg", "libgl1", "libglib2.0-0")
    .pip_install("torch==2.9.0", "torchvision==0.24.0", "torchaudio==2.9.0",
                 index_url="https://download.pytorch.org/whl/cu130")
    .pip_install(
        "nvidia-cublas-cu12==12.4.5.8", "nvidia-cudnn-cu12==9.1.0.70",
        "nvidia-cufft-cu12==11.2.1.3", "nvidia-curand-cu12==10.3.5.147",
        "nvidia-cuda-runtime-cu12==12.4.127", "nvidia-cuda-nvrtc-cu12==12.4.127",
    )
    .env({"LD_LIBRARY_PATH": f"{SP}/cublas/lib:{SP}/cudnn/lib:{SP}/cufft/lib:"
                             f"{SP}/curand/lib:{SP}/cuda_runtime/lib:{SP}/nvrtc/lib"})
    .pip_install(
        "numpy<2", "ultralytics", "piexif", "dill", "imageio-ffmpeg", "fastapi[standard]", "httpx",
        "insightface==0.7.3", "onnxruntime-gpu==1.19.2", "opencv-python-headless",
        "pillow", "diffusers==0.31.0", "transformers==4.44.2",
        "accelerate", "safetensors", "huggingface_hub", "soundfile",
        "TTS==0.22.0",
    )
    .run_commands(
        "python -m pip install git+https://github.com/facebookresearch/segment-anything.git",
        "git clone --depth 1 https://github.com/comfyanonymous/ComfyUI /opt/comfy",
        "cd /opt/comfy && python -m pip install -r requirements.txt",
        "mkdir -p /opt/comfy/custom_nodes && cd /opt/comfy/custom_nodes && "
        "git clone --depth 1 https://github.com/ltdrdata/ComfyUI-Impact-Pack && "
        "git clone --depth 1 https://github.com/ltdrdata/ComfyUI-Impact-Subpack && "
        "git clone --depth 1 https://github.com/rgthree/rgthree-comfy && "
        "git clone --depth 1 https://github.com/kijai/ComfyUI-KJNodes && "
        "git clone --depth 1 https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite && "
        "git clone --depth 1 https://github.com/WASasquatch/was-node-suite-comfyui",
    )
    .add_local_dir("rig", "/root/rig")
    .add_local_file("studio.py", "/root/studio.py")
)

def stage(job_id, name, data):
    rec = jobs.get(job_id) or {"stages": []}
    rec.setdefault("stages", []).append({"stage": name, **data})
    try:
        try:
            vol.commit()
        except Exception:
            pass
    except Exception:
        pass
    jobs[job_id] = rec

def fail(job_id, name, err):
    rec = jobs.get(job_id) or {"stages": []}
    rec["state"] = "failed"
    rec["error"] = f"{name}: {err}"
    jobs[job_id] = rec
