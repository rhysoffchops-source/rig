import os, json, shutil, subprocess, time, modal
from rig.app import app, vol, image, VOL, MOD

@app.function(image=image, volumes={VOL: vol}, gpu="L40S", timeout=900)
def fix():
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

    def schema(cls):
        return requests.get("http://127.0.0.1:8188/object_info/" + cls).json()[cls]["input"]

    def build(cls, over):
        req = schema(cls).get("required", {})
        inputs = {}
        for k, spec in req.items():
            if k in over:
                inputs[k] = over[k]
                continue
            t = spec[0] if isinstance(spec, list) else spec
            if isinstance(t, list):
                inputs[k] = t[0]
            elif t in ("INT", "FLOAT", "STRING", "BOOLEAN"):
                d = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
                inputs[k] = d.get("default", 0 if t != "STRING" else "")
        return {"class_type": cls, "inputs": inputs}

    te = sorted(os.listdir("/opt/comfy/models/text_encoders"))
    t5 = next((f for f in te if "t5xxl" in f.lower() and "fp16" in f.lower()), te[0])
    types = schema("CLIPLoader")["required"]["type"][0]
    ctype = "chroma" if "chroma" in types else types[0]

    g = {}
    g["1"] = build("UNETLoader", {"unet_name": "Chroma1-HD-fp8mixed.safetensors"})
    g["11"] = build("CLIPLoader", {"clip_name": t5, "type": ctype})
    g["12"] = build("VAELoader", {"vae_name": "vae/ae.safetensors"})
    g["2"] = build("CLIPTextEncode", {"clip": ["11", 0]})
    g["3"] = build("CLIPTextEncode", {"clip": ["11", 0]})
    g["4"] = build("EmptySD3LatentImage", {"width": 832, "height": 1216})
    g["5"] = build("KSampler", {"model": ["1", 0], "positive": ["2", 0],
                                "negative": ["3", 0], "latent_image": ["4", 0]})
    g["6"] = build("VAEDecode", {"samples": ["5", 0], "vae": ["12", 0]})
    g["7"] = build("SaveImage", {"images": ["6", 0]})
    g["5"]["inputs"].update({"steps": 30, "cfg": 4.0, "sampler_name": "euler",
                             "scheduler": "simple", "denoise": 1.0})

    r = requests.post("http://127.0.0.1:8188/prompt", json={"prompt": g})
    print("STATUS", r.status_code)
    print("CLIP_INPUTS", json.dumps(g["11"]["inputs"]))
    if r.status_code != 200:
        print("RESP", json.dumps(r.json())[:1500])
    p.terminate()
    return g

@app.local_entrypoint()
def go():
    g = fix.remote()
    if g:
        import pathlib
        pathlib.Path("rig/workflows/chroma.json").write_text(json.dumps(g, indent=1))
        print("workflow rewritten")
