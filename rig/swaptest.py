import os
import modal
from rig.face import swap

app = modal.App("rig-swaptest")
vol = modal.Volume.from_name("rig-vol", create_if_missing=True)

IMG = (modal.Image.debian_slim(python_version="3.11")
       .apt_install("libgl1", "libglib2.0-0")
       .pip_install("numpy<2", "insightface==0.7.3", "onnxruntime",
                    "opencv-python-headless", "pillow")
       .add_local_python_source("rig"))

@app.function(image=IMG, volumes={"/vol": vol}, gpu="L40S", timeout=1800)
def run(src, tgt, out):
    os.environ["INSIGHT_ROOT"] = "/vol/models/insightface"
    swap.still(src, tgt, out)
    try:
        vol.commit()
    except Exception:
        pass
    return out

@app.local_entrypoint()
def main(src, tgt, out):
    print(run.remote(src, tgt, out))
