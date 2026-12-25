import os, json, shutil, subprocess, time, modal
from rig.app import app, vol, image, VOL, MOD

@app.function(image=image, volumes={VOL: vol}, gpu="L40S", timeout=900)
def t():
    import requests
    for sub in ("checkpoints", "diffusion_models", "text_encoders", "vae"):
        d = "/opt/comfy/models/" + sub
        if os.path.islink(d):
            continue
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.symlink(MOD, d)
    p = subprocess.Popen(["python", "main.py", "--listen", "127.0.0.1",
                          "--port", "8188", "--disable-auto-launch"], cwd="/opt/comfy")
    for _ in range(90):
        try:
            requests.get("http://127.0.0.1:8188/system_stats", timeout=2)
            break
        except Exception:
            time.sleep(2)
    g = {
      "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": "t5xxl_fp16.safetensors", "type": "chroma"}},
      "2": {"class_type": "CLIPTextEncode", "inputs": {"text": "a photo of a nude woman on a bed", "clip": ["1", 0]}},
      "3": {"class_type": "CLIPTextEncode", "inputs": {"text": "cartoon, 3d", "clip": ["1", 0]}},
      "4": {"class_type": "EmptySD3LatentImage", "inputs": {"width": 832, "height": 1216, "batch_size": 1}},
      "5": {"class_type": "KSampler", "inputs": {"model": ["8", 0], "positive": ["2", 0], "negative": ["3", 0],
            "latent_image": ["4", 0], "seed": 7, "steps": 20, "cfg": 4.0, "sampler_name": "euler",
            "scheduler": "simple", "denoise": 1.0}},
      "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["9", 0]}},
      "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": "d2"}},
      "8": {"class_type": "UNETLoader", "inputs": {"unet_name": "Chroma1-HD-fp8mixed.safetensors", "weight_dtype": "default"}},
      "9": {"class_type": "VAELoader", "inputs": {"vae_name": "vae/ae.safetensors"}},
    }
    r = requests.post("http://127.0.0.1:8188/prompt", json={"prompt": g})
    print("STATUS", r.status_code, json.dumps(r.json())[:400])
    pid = r.json().get("prompt_id")
    for _ in range(120):
        h = requests.get("http://127.0.0.1:8188/history/" + pid).json()
        if pid in h:
            print("DONE", json.dumps(h[pid].get("status"))[:300])
            print("OUTS", json.dumps(h[pid].get("outputs"))[:300])
            break
        time.sleep(2)
    p.terminate()

@app.local_entrypoint()
def go():
    t.remote()
