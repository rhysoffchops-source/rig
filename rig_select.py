import modal
from rig.app import app, OUT
from rig.pipeline import run_job
from judge import score
from jobrun import PROMPT, NEG

@app.local_entrypoint()
def pick(tag: str = "s1", n: int = 6):
    spec = {
        "kind": "stills", "card": "/vol/ref/card.json", "beats": n,
        "seed": 400, "w": 1216, "h": 1664,
        "face": "/vol/ref/her_face.png", "swap_weight": 1.0, "base": "lustify",
        "prompt": PROMPT, "negative": NEG,
    }
    run_job.remote(tag, spec)
    paths = [f"{OUT}/{tag}/{str(i).zfill(3)}.png" for i in range(n)]
    res = score.remote(paths)
    res.sort(key=lambda r: r["score"].get("total", -1), reverse=True)
    for r in res:
        print(r["score"].get("total", -1), r["path"], r["score"])
