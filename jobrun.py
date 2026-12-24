import modal
from rig.app import app
from rig.pipeline import run_job

PROMPT = (
    "ultra-realistic explicit photograph, hard vaginal sex, extreme overhead POV: camera directly "
    "above her head looking straight down her body, open space above her head. "
    "COMPOSITION top to bottom: her face in the upper third, bare breasts, soft stomach, her thighs "
    "spread wide open with knees bent up and feet planted, a man's torso and hips between her legs, "
    "his thick pale cock sliding into her, cock in the lower centre of the frame, his balls beneath it, "
    "his arms braced either side of her shoulders. "
    "completely nude, bare pussy, full body in frame from head to feet. "
    "wrecked expression, brows pinched, eyes rolled up, lips parted and soft, mouth relaxed, jaw slack, "
    "sweat at her hairline. "
    "warm lamp light, 35mm, f/2, shallow depth of field, real pores, film grain, no retouching."
)

NEG = ("cartoon, 3d render, airbrushed, overexposed, flat lighting, generic face, "
       "different eye color, blonde, thin body, extra fingers, warped hands, text, watermark, "
       "plastic, blurry, extra limbs, fused, cropped at the waist, half body, no cock, empty hands")

@app.local_entrypoint()
def main(tag: str = "x1"):
    spec = {
        "kind": "stills", "card": "/vol/ref/card.json", "beats": 1,
        "seed": 101, "w": 832, "h": 1216,
        "face": "/vol/ref/her_face.png", "swap_weight": 0.92, "base": "lustify",
        "prompt": PROMPT, "negative": NEG,
    }
    print(run_job.remote(tag, spec))
