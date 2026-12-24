import os, json, uuid, base64
import cv2, numpy as np
from rig.planner import Planner
from rig import tools
from rig.face import quality

SYS = """You are the director of a private adult image studio. You see the attached images, you decide the operations, and you answer briefly.

Return ONLY JSON:
{"reply":"<1-2 sentences, plain>","ops":[{"op":"...","...":"..."}]}

Ops, executed in order on the LAST image:
{"op":"swap","source":<index>}      face from that image onto the target
{"op":"edit","prompt":"..."}        any other change: clothes, pose, body, light, background, style. Expand it yourself, be specific, and name what must stay identical
{"op":"upscale"}                    sharper/bigger
{"op":"restore"}                    repair a soft or broken face
{"op":"vary","n":2}                 branches of the current state

Rules: no ops means you only answered. Never emit an op the images cannot support. Keep replies concrete, no markdown."""

CRIT = """You are grading an edit. You get the intent and the result.
Return ONLY JSON: {"score":0-100,"notes":"<what is wrong, or empty>"}
Score under 60 if the intent is unmet, anatomy is broken, the face is not the requested person, or text/clothing is wrong."""

def _b64(raw, maxpx=1024):
    arr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    h, w = arr.shape[:2]
    s = min(1.0, maxpx / max(h, w))
    if s < 1.0:
        arr = cv2.resize(arr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return "data:image/jpeg;base64," + base64.b64encode(
        cv2.imencode(".jpg", arr, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()).decode()

def _ask(msgs):
    raw = Planner().plan.remote(msgs)
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()
    try:
        return json.loads(raw)
    except Exception:
        return {"reply": raw[:400], "ops": []}

def plan(text, blobs, hist):
    msgs = [{"role": "system", "content": SYS}]
    for m in hist[-8:]:
        msgs.append({"role": m.get("role", "user"), "content": m.get("text", "")})
    c = [{"type": "text", "text": text or "what should we do with this?"}]
    for i, b in enumerate(blobs):
        c.append({"type": "text", "text": "image " + str(i)})
        c.append({"type": "image_url", "image_url": {"url": _b64(b)}})
    msgs.append({"role": "user", "content": c})
    return _ask(msgs)

def critic(intent, out):
    return _ask([{"role": "system", "content": CRIT},
                 {"role": "user", "content": [
                     {"type": "text", "text": "intent: " + intent},
                     {"type": "image_url", "image_url": {"url": _b64(out)}}]}])

def run(text, blobs, hist, base="lustify", seed=1, gate=True):
    jid = uuid.uuid4().hex[:8]
    p = plan(text, blobs, hist)
    reply = p.get("reply", "")
    ops = p.get("ops") or []
    out = blobs[-1]
    log, sims, scores = [], [], []
    for op in ops:
        kind = op.get("op")
        log.append(kind)
        try:
            if kind == "swap":
                si = int(op.get("source", 0))
                face = blobs[si] if si < len(blobs) else blobs[0]
                out, sim = tools.faceswap(jid, face, out)
                sims.append(round(sim, 3))
                if gate and sim < 0.45:
                    out, sim = tools.faceswap(jid, face, out, weight=1.0)
                    sims.append(round(sim, 3))
                    log.append("swap_retry")
            elif kind == "edit":
                out = tools.edit(jid, out, op.get("prompt", text), seed)
            elif kind == "upscale":
                out = tools.upscale(jid, out)
            elif kind == "restore":
                out = tools.restore(jid, out)
            elif kind == "vary":
                for _ in range(max(1, int(op.get("n", 2)))):
                    yield {"event": "branch", "data": {"image": "data:image/png;base64," +
                           base64.b64encode(tools.edit(jid, out, text, seed)).decode()}}
        except Exception as ex:
            reply = (reply + "  (" + str(kind) + " failed: " + str(ex)[:120] + ")").strip()
    if gate and ops and text:
        try:
            g = critic(text, out)
            scores.append(g.get("score"))
            if isinstance(g.get("score"), int) and g["score"] < 60 and g.get("notes"):
                log.append("retry")
                out = tools.edit(jid, out, text + " — fix: " + g["notes"], seed)
                g2 = critic(text, out)
                scores.append(g2.get("score"))
        except Exception:
            pass
    yield {"event": "final", "data": {
        "reply": reply, "ops": log, "sim": sims, "score": scores,
        "image": "data:image/png;base64," + base64.b64encode(out).decode()}}
