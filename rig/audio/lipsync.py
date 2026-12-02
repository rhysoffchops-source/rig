import os, subprocess

def sync(face_mp4, voice_wav, out_mp4):
    if os.path.isdir("/opt/LatentSync"):
        subprocess.run(["python", "-m", "scripts.inference",
                        "--video_path", face_mp4, "--audio_path", voice_wav,
                        "--outfile", out_mp4], cwd="/opt/LatentSync", check=True)
        return out_mp4
    subprocess.run(["python", "inference.py", "--face", face_mp4,
                    "--audio", voice_wav, "--outfile", out_mp4],
                   cwd="/opt/wav2lip", check=True)
    return out_mp4
