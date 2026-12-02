import uuid, modal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from rig.app import app, jobs, image
from rig.pipeline import run_job

web = FastAPI()

RATIOS = {"1:1": (1024, 1024), "4:5": (896, 1152),
          "5:4": (1152, 896), "2:3": (832, 1216),
          "3:2": (1216, 832), "9:16": (768, 1344),
          "16:9": (1344, 768)}

class Spec(BaseModel):
    kind: str = "stills"
    card: str = "/vol/ref/card.json"
    base: str = "lustify"
    beats: int = 6
    seed: int = 1
    w: int = 1024
    h: int = 1024
    aspect_ratio: str = "1:1"

@web.get("/health")
def health():
    return {"ok": True}

@web.post("/jobs")
def submit(spec: Spec):
    if spec.kind not in ("stills", "video"):
        raise HTTPException(400, "kind must be stills or video")
    if spec.aspect_ratio in RATIOS:
        spec.w, spec.h = RATIOS[spec.aspect_ratio]
    spec.w = max(512, min(1536, spec.w // 64 * 64))
    spec.h = max(512, min(1536, spec.h // 64 * 64))
    jid = uuid.uuid4().hex[:12]
    jobs[jid] = {"state": "queued", "stages": []}
    run_job.spawn(jid, spec.model_dump())
    return {"job": jid}

@web.get("/jobs/{jid}")
def status(jid: str):
    r = jobs.get(jid)
    if not r:
        raise HTTPException(404, "no such job")
    return r

@web.get("/jobs/{jid}/artifacts")
def artifacts(jid: str):
    r = jobs.get(jid) or {}
    return {"artifacts": r.get("artifacts", []), "state": r.get("state")}

@app.function(image=image, scaledown_window=600, max_containers=2)
@modal.asgi_app(requires_proxy_auth=True)
def api():
    return web
