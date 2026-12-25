import modal
from rig.app import app
from rig.pipeline import run_job

PROMPT = (
    "explicit photo, nude woman on her back, knees up, thighs wide apart, "
    "thick cock entering her, overhead POV, freckles, dark brown hair, "
    "striped blanket, warm lamp light, 35mm, film grain"
)

NEG = ("cartoon, 3d render, airbrushed, overexposed, flat lighting, generic face, "
       "different eye color, blonde, thin body, extra fingers, warped hands, text, watermark, "
       "plastic, blurry, extra limbs, fused, cropped at the waist, half body, no cock, empty hands")

@app.local_entrypoint()
def main(tag: str = "x1"):
    spec = {
        "kind": "stills", "card": "/vol/ref/card.json", "beats": 1,
        "seed": 101, "w": 832, "h": 1216,
        "face": None, "swap_weight": 0.92, "base": "chroma",
        "prompt": PROMPT, "negative": NEG,
    }
    print(run_job.remote(tag, spec))
