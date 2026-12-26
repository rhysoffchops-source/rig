import os, shutil, modal

app = modal.App("rig-fetch")
vol = modal.Volume.from_name("rig-vol")
MOD = "/vol/models"

IMG_INSIGHT = (modal.Image.debian_slim(python_version="3.11")
    .apt_install("build-essential", "cmake", "python3-dev", "libgl1", "libglib2.0-0")
    .pip_install("insightface", "onnxruntime", "numpy<2"))

IMG = (modal.Image.debian_slim(python_version="3.11")
       .pip_install("huggingface_hub[hf_transfer]"))

FILES = [
    ("andro-flock/LUSTIFY-SDXL-NSFW-checkpoint-v2-0-INPAINTING",
     "lustifySDXLNSFW_v20-inpainting.safetensors", "lustifySDXL.safetensors"),
    ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
     "split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors",
     "wan2.2_ti2v_5B_fp16.safetensors"),
    ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
     "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
     "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
     "split_files/vae/wan2.2_vae.safetensors", "wan2.2_vae.safetensors"),
]


@app.function(image=IMG, volumes={"/vol": vol}, timeout=7200)
def fetch():
    os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    from huggingface_hub import hf_hub_download
    os.makedirs(MOD, exist_ok=True)
    for repo, src, dst in FILES:
        out = os.path.join(MOD, dst)
        if os.path.exists(out):
            print("skip", dst)
            continue
        p = hf_hub_download(repo, src, token=os.environ.get("HF_TOKEN"),
                            local_dir="/tmp/dl")
        shutil.move(p, out)
        print("got", dst, os.path.getsize(out))
    try:
        vol.commit()
    except Exception:
        pass


if __name__ == "__main__":
    fetch.remote()


@app.function(image=IMG_INSIGHT, volumes={"/vol": vol}, timeout=3600)
def fetch_insight():
    import os
    os.makedirs("/vol/models/insightface", exist_ok=True)
    try:
        from insightface.utils import ensure_available
    except ImportError:
        from insightface.utils.storage import ensure_available
    ensure_available("models", "buffalo_l", root="/vol/models/insightface")
    try:
        vol.commit()
    except Exception:
        pass


@app.function(image=IMG, volumes={"/vol": vol}, timeout=7200)
def fetch_chroma():
    os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    from huggingface_hub import hf_hub_download
    jobs = [
        ("Comfy-Org/Chroma1-HD",
         "split_files/diffusion_models/Chroma1-HD-fp8mixed.safetensors",
         "Chroma1-HD-fp8mixed.safetensors"),
        ("ffxvs/vae-flux", "ae.safetensors", "vae/ae.safetensors"),
    ]
    for repo, src, dst in jobs:
        out = os.path.join(MOD, dst)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out):
            print("skip", dst)
            continue
        p = hf_hub_download(repo, src, token=os.environ.get("HF_TOKEN"), local_dir="/tmp/dl")
        shutil.move(p, out)
        print("got", dst, os.path.getsize(out))
    try:
        vol.commit()
    except Exception:
        pass


@app.function(image=IMG, volumes={"/vol": vol}, timeout=3600)
def fetch_t5():
    os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    from huggingface_hub import hf_hub_download
    out = os.path.join(MOD, "t5xxl_fp8_e4m3fn.safetensors")
    if os.path.exists(out):
        print("skip")
        return
    p = hf_hub_download("comfyanonymous/flux_text_encoders",
                        "t5xxl_fp8_e4m3fn.safetensors",
                        token=os.environ.get("HF_TOKEN"), local_dir="/tmp/dl")
    shutil.move(p, out)
    print("got", os.path.getsize(out))
    try:
        vol.commit()
    except Exception:
        pass


@app.function(image=IMG, volumes={"/vol": vol}, timeout=3600)
def fetch_t5fp16():
    os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    from huggingface_hub import hf_hub_download
    out = os.path.join(MOD, "t5xxl_fp16.safetensors")
    if os.path.exists(out):
        print("skip")
        return
    p = hf_hub_download("comfyanonymous/flux_text_encoders",
                        "t5xxl_fp16.safetensors",
                        token=os.environ.get("HF_TOKEN"), local_dir="/tmp/dl")
    shutil.move(p, out)
    print("got", os.path.getsize(out))
    try:
        vol.commit()
    except Exception:
        pass


@app.function(image=IMG, volumes={"/vol": vol}, timeout=7200)
def fetch_vace():
    os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    from huggingface_hub import hf_hub_download
    files = [
        ("Comfy-Org/Wan_2.1_ComfyUI_repackaged",
         "split_files/diffusion_models/wan2.1_vace_14B_fp16.safetensors",
         "wan2.1_vace_14B_fp16.safetensors"),
        ("Comfy-Org/Wan_2.1_ComfyUI_repackaged",
         "split_files/vae/wan_2.1_vae.safetensors",
         "wan_2.1_vae.safetensors"),
    ]
    os.makedirs(MOD, exist_ok=True)
    for repo, source, filename in files:
        destination = os.path.join(MOD, filename)
        if os.path.isfile(destination):
            print("verified existing", filename, os.path.getsize(destination), flush=True)
            continue
        print("downloading", filename, flush=True)
        downloaded = hf_hub_download(
            repo_id=repo,
            filename=source,
            token=os.environ.get("HF_TOKEN"),
            local_dir="/tmp/rig-vace-download"
        )
        shutil.copy2(downloaded, destination)
        print("installed", filename, os.path.getsize(destination), flush=True)
        try:
            vol.commit()
        except Exception:
            pass
    try:
        vol.commit()
    except Exception:
        pass
    print("VACE MODEL INSTALL COMPLETE", flush=True)
