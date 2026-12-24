import modal
from rig.app import app, vol

JIMG = (modal.Image.debian_slim(python_version="3.11")
        .apt_install("libgl1", "libglib2.0-0")
        .pip_install("torch==2.6.0", "torchvision==0.21.0", "transformers==4.57.1", "accelerate",
                     "pillow", "qwen-vl-utils", "numpy<2")
        .add_local_python_source("rig"))

RUBRIC = (
    "You are grading an explicit photo against a brief. Score each criterion 0-10.\n"
    "- legs_spread: thighs clearly wide apart, knees up, not together\n"
    "- cock_visible: a penis visibly entering her, positioned in the lower part of frame\n"
    "- nudity: fully nude, no underwear or bra\n"
    "- face_visible: face in frame, not cropped, eyes visible\n"
    "- mouth: lips parted and soft, not a wide shout showing teeth\n"
    "- crop: full body head to feet, nothing important cut off\n"
    "Reply with ONLY compact JSON, no prose:\n"
    '{"legs_spread":n,"cock_visible":n,"nudity":n,"face_visible":n,"mouth":n,"crop":n,"total":n}'
)

@app.function(image=JIMG, volumes={"/vol": vol}, gpu="L40S", timeout=2400)
def score(paths):
    import os, json
    os.environ["HF_HOME"] = "/vol/models/hf"
    import torch
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForImageTextToText
    mid = "Qwen/Qwen3-VL-8B-Instruct"
    proc = AutoProcessor.from_pretrained(mid)
    model = AutoModelForImageTextToText.from_pretrained(
        mid, dtype=torch.bfloat16, device_map="auto")
    out = []
    for p in paths:
        if not os.path.exists(p):
            continue
        try:
            img = Image.open(p).convert("RGB")
        except Exception:
            continue
        msgs = [{"role": "user", "content": [
            {"type": "image", "image": img},
            {"type": "text", "text": RUBRIC}]}]
        inp = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True,
                                       return_dict=True, return_tensors="pt").to(model.device)
        ids = model.generate(**inp, max_new_tokens=120)
        txt = proc.batch_decode(ids[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        try:
            s = txt[txt.index("{"): txt.rindex("}") + 1]
            d = json.loads(s)
        except Exception:
            d = {"total": -1}
        out.append({"path": p, "score": d})
    return out
