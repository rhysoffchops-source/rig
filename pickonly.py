import modal
from rig.app import app, OUT
from judge import score

@app.local_entrypoint()
def pick(tag: str = "s1"):
    paths = [f"{OUT}/{tag}/{str(i).zfill(3)}.png" for i in range(6)]
    res = score.remote(paths)
    res.sort(key=lambda r: r["score"].get("total", -1), reverse=True)
    for r in res:
        print(r["score"].get("total", -1), r["path"], r["score"])
