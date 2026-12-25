import os, json, shutil, subprocess, time, modal
from rig.app import app, vol, image, VOL, OUT, MOD

PROMPT = ("explicit photo, nude woman on her back, knees up, thighs wide apart, "
          "thick cock entering her, overhead POV, freckles, dark brown hair, "
          "striped blanket, warm lamp light, 35mm, film grain")
NEG = "cartoon, 3d, plastic skin, extra limbs, warped hands, text, watermark"

@app.function(image=image, volumes={VOL: vol}, gpu="L40S", timeout=1800)
def gen(tag, seed=7, w=832, h=1216, steps=30, cfg=4.0, swap_it=True):
    import requests
    B = "http://127.0.0.1:8188"
    for sub in ("checkpoints", "diffusion_models", "text_encoders", "vae"):
        d = "/opt/comfy/models/" + sub
        if os.path.islink(d):
            continue
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.symlink(MOD, d)
    p = subprocess.Popen(["python", "main.py", "--listen", "127.0.0.1",
                          "--port", "8188", "--disable-auto-launch",
                          "--output-directory", OUT + "/raw"], cwd="/opt/comfy")
    for _ in range(120):
        try:
            requests.get(B + "/system_stats", timeout=2)
            break
        except Exception:
            time.sleep(2)

    def fill(cls, over):
        info = requests.get(f"{B}/object_info/{cls}").json()[cls]["input"]["required"]
        ins = {}
        for k, spec in info.items():
            if k in over:
                ins[k] = over[k]
            elif isinstance(spec[0], list):
                ins[k] = spec[0][0]
            elif spec[0] == "INT":
                ins[k] = spec[1].get("default", 1)
            elif spec[0] == "FLOAT":
                ins[k] = spec[1].get("default", 1.0)
            else:
                ins[k] = spec[1].get("default", "")
        return ins

    g = {
        "1": {"class_type": "UNETLoader",
              "inputs": fill("UNETLoader", {"unet_name": "Chroma1-HD-fp8mixed.safetensors"})},
        "11": {"class_type": "CLIPLoader",
               "inputs": fill("CLIPLoader", {"clip_name": "t5xxl_fp16.safetensors", "type": "chroma"})},
        "12": {"class_type": "VAELoader",
               "inputs": fill("VAELoader", {"vae_name": "vae/ae.safetensors"})},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": PROMPT, "clip": ["11", 0]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["11", 0]}},
        "4": {"class_type": "EmptySD3LatentImage",
              "inputs": {"width": w, "height": h, "batch_size": 1}},
        "5": {"class_type": "KSampler",
              "inputs": {"model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
                         "latent_image": ["4", 0], "seed": seed, "steps": steps,
                         "cfg": cfg, "sampler_name": "euler", "scheduler": "simple",
                         "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["12", 0]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": "chroma"}},
    }
    r = requests.post(B + "/prompt", json={"prompt": g}).json()
    if "node_errors" in r:
        print("VALIDATION", json.dumps(r["node_errors"])[:1500])
        p.terminate()
        return None
    pid = r["prompt_id"]
    out = None
    for _ in range(600):
        h = requests.get(f"{B}/history/{pid}").json().get(pid, {})
        if h.get("outputs"):
            imgs = h["outputs"].get("7", {}).get("images", [])
            if imgs:
                out = os.path.join(OUT, "raw", imgs[0]["filename"])
            break
        time.sleep(2)
    if not out or not os.path.exists(out):
        print("NO OUTPUT")
        p.terminate()
        return None
    d = os.path.join(OUT, tag)
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, "000.png")
    shutil.copy(out, dst)
    if swap_it:
        from rig.face import swap
        os.environ["INSIGHT_ROOT"] = "/vol/models/insightface"
        try:
            swap.still512("/vol/ref/her_face.png", dst, dst, weight=0.95, boost=2.0, enhance=False)
        except Exception as e:
            print("SWAP FAIL", e)
    vol.commit()
    p.terminate()
    print("OK", dst)
    return dst

@app.local_entrypoint()
def go(tag: str = "c7"):
    print(gen.remote(tag))
