import os, shutil, subprocess, time
from rig.app import app, vol, jobs, OUT, REJ, image, VOL, fail
from rig.engine import Engine
from rig.persona import scene as scenemod

THRESH = 0.45

@app.function(image=image, volumes={VOL: vol}, timeout=14400)
def run_job(job_id, spec):
    # Refresh the shared volume snapshot before resolving newly uploaded character assets.
    for _ in range(6):
        try:
            vol.reload()
            break
        except Exception:
            import time as _t; _t.sleep(3)
    e = Engine()
    try:
        base = spec.get("base", "lustify")
        c = scenemod.card(spec["card"])
        outdir = os.path.join(OUT, job_id)
        os.makedirs(outdir, exist_ok=True)
        beats = scenemod.plan(c, n=spec.get("beats", 6), seed=spec.get("seed", 0))
        jobs[job_id] = {
            **(jobs.get(job_id) or {}),
            "state": "running",
            "stages": [],
            "kind": spec["kind"]
        }
        face = spec.get("face") or c.get("face")
        if face and not os.path.exists(face):
            face = None
        refs = [r for r in (spec.get("reference_images") or []) if os.path.exists(r)]
        sw_w = spec.get("swap_weight", 0.92)

        stills = []
        for b in beats:
            p = (spec.get("prompt") or scenemod.prompt(c, b))[:1500]
            files = _retry(lambda: e.still.remote(
                job_id, base, p, (spec.get("negative") or c["negative"]),
                spec["seed"] + b["i"], spec["w"], spec["h"],
                refs))
            if not files:
                continue
            local = os.path.join(outdir, str(b["i"]).zfill(3) + "_raw.png")
            raw = _fetch(files[0])
            det = os.path.join(outdir, str(b["i"]).zfill(3) + ".png")
            if spec.get("detail", True):
                d = _retry(lambda: e.detail.remote(
                    job_id, base, raw, spec["seed"] + b["i"]))
                if not d:
                    continue
                _pull(d[0], det)
            else:
                with open(det, "wb") as handle:
                    handle.write(raw)
            if face:
                data = open(det, "rb").read()
                res = _retry(lambda: e.swap.remote(job_id, face, data, sw_w))
                with open(det, "wb") as f:
                    f.write(res if res else data)
            stills.append((b, det))

        if spec["kind"] == "stills":
            jobs[job_id] = {**jobs[job_id], "state": "done",
                            "artifacts": [s[1] for s in stills]}
            try:
                vol.commit()
            except Exception:
                pass
            return

        from rig.video import chain
        SEG_FRAMES, SEG_FPS, TARGET_S = 81, 16, 15
        n_seg = max(1, min(3, int(TARGET_S * SEG_FPS / SEG_FRAMES)))
        segs, kept, prev = [], [], None
        for b, det in stills[:n_seg]:
            s = _retry(lambda: e.video_segment.remote(
                job_id, base, open(det, "rb").read(), scenemod.prompt(c, b)[:1500],
                spec["seed"] + b["i"]))
            if not s:
                continue
            mp4 = os.path.join(outdir, str(b["i"]).zfill(3) + "_seg.mp4")
            _pull(s[0], mp4)
            if face:
                open(mp4, "wb").write(_retry(lambda: e.swap_video.remote(
                    job_id, face, open(mp4, "rb").read(), SEG_FPS, sw_w)))
            segs.append(mp4)

        for s in segs:
            if prev:
                a = chain.last_frame(prev, "/tmp/a.png")
                b2 = chain.last_frame(s, "/tmp/b.png")
                if chain.similarity(a, b2) < THRESH:
                    os.replace(s, os.path.join(REJ, os.path.basename(s)))
                    continue
            kept.append(s)
            prev = s

        if kept:
            joined = os.path.join(outdir, "chain.mp4")
            chain.join(kept, joined)
            final = os.path.join(outdir, "final.mp4")
            post = "/root/rig/video/post.sh"
            if os.path.exists(post):
                subprocess.run(["sh", post, joined, final], check=False)
                if os.path.exists(final):
                    joined = final
            jobs[job_id] = {**jobs[job_id], "state": "done", "artifacts": [joined]}
        else:
            jobs[job_id] = {**jobs[job_id], "state": "rejected"}
        try:
            vol.commit()
        except Exception:
            pass
    except Exception as ex:
        fail(job_id, "pipeline", str(ex))
        try:
            vol.commit()
        except Exception:
            pass

def _retry(fn, n=3, delay=4):
    for i in range(n):
        try:
            return fn()
        except Exception as ex:
            if i == n - 1:
                raise RuntimeError(str(ex))
            time.sleep(delay * (i + 1))


def _pull(rec, dest):
    try:
        vol.reload()
    except Exception:
        pass
    if isinstance(rec, dict):
        name = rec.get("filename", "")
        sub = rec.get("subfolder", "")
    else:
        name, sub = rec, ""
    src = os.path.join(OUT, "raw", sub, name)
    if not os.path.exists(src):
        src = os.path.join(OUT, sub, name)
    shutil.copyfile(src, dest)
    return dest


def _fetch(rec):
    try:
        vol.reload()
    except Exception:
        pass
    if isinstance(rec, dict):
        name = rec.get("filename", "")
        sub = rec.get("subfolder", "")
    else:
        name, sub = rec, ""
    src = os.path.join(OUT, "raw", sub, name)
    if not os.path.exists(src):
        src = os.path.join(OUT, sub, name)
    with open(src, "rb") as f:
        return f.read()
