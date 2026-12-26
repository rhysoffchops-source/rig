import os, shutil, modal

vol = modal.Volume.from_name("rig-vol", create_if_missing=True)
app = modal.App("fetchckpt")

IMG = modal.Image.debian_slim().pip_install("huggingface_hub")
REPO = "andro-flock/LUSTIFY-SDXL-NSFW-checkpoint-v2-0-INPAINTING"
FILE = "lustifySDXLNSFW_v20-inpainting.safetensors"
DEST = "/vol/models/lustifySDXL.safetensors"

@app.function(image=IMG, volumes={"/vol": vol}, timeout=3600)
def get():
    if os.path.exists(DEST) and os.path.getsize(DEST) > 1_000_000_000:
        print("already present", os.path.getsize(DEST)); return
    from huggingface_hub import hf_hub_download, HfApi
    try:
        p = hf_hub_download(REPO, FILE, token=os.environ.get("HF_TOKEN"))
    except Exception as e:
        print("direct fetch failed:", e)
        for f in HfApi().list_repo_files(REPO):
            if f.endswith(".safetensors"):
                print("candidate:", f)
        raise
    shutil.copy(p, DEST)
    try:
        vol.commit()
    except Exception:
        pass
    print("done", os.path.getsize(DEST))

@app.local_entrypoint()
def main():
    get.remote()
