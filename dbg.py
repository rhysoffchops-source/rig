import os, json, shutil, subprocess, time, modal
from rig.app import app, vol, image, VOL, MOD

@app.function(image=image, volumes={VOL: vol}, gpu="L40S", timeout=900)
def dbg():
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
    print("TE_FILES", sorted(os.listdir("/opt/comfy/models/text_encoders"))[:6])
    info = requests.get("http://127.0.0.1:8188/object_info/CLIPLoader").json()
    print("TYPES", json.dumps(info["CLIPLoader"]["input"]["required"]["type"]))
    g = json.load(open("rig/workflows/chroma.json"))
    r = requests.post("http://127.0.0.1:8188/prompt", json={"prompt": g})
    print("STATUS", r.status_code)
    print("RESP", json.dumps(r.json(), indent=1)[:3000])
    p.terminate()

@app.local_entrypoint()
def go():
    dbg.remote()
