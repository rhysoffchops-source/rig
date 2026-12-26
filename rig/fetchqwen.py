import os, shutil, modal

vol = modal.Volume.from_name("rig-vol")
app = modal.App("fetchqwen")
IMG = modal.Image.debian_slim().pip_install("huggingface_hub")

JOBS = [
    ("orabazes/Qwen_Image_Edit_2509_FP8", "Qwen_Image_Edit_2509_FP8.safetensors",
     "qwen_image_edit_2509_fp8.safetensors"),
    ("Comfy-Org/Qwen-Image", "split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors",
     "qwen_2.5_vl_7b_fp8_scaled.safetensors"),
    ("Comfy-Org/Qwen-Image", "split_files/vae/qwen_image_vae.safetensors",
     "vae/qwen_image_vae.safetensors"),
]

@app.function(image=IMG, volumes={"/vol": vol}, timeout=5400)
def get():
    from huggingface_hub import hf_hub_download
    for repo, src, dst in JOBS:
        dest = "/vol/models/" + dst
        if os.path.exists(dest) and os.path.getsize(dest) > 50_000_000:
            print("skip", dst); continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        p = hf_hub_download(repo, src, token=None)
        shutil.copy(p, dest)
        try:
            vol.commit()
        except Exception:
            pass
        print("ok", dst, os.path.getsize(dest))

@app.local_entrypoint()
def main():
    get.remote()
