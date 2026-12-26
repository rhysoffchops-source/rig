import os, time, shutil, hashlib, modal
from rig.app import app, vol, image, VOL, MOD, OUT

@app.function(image=image, volumes={VOL: vol}, schedule=modal.Cron("0 4 * * *"))
def prune():
    keep = time.time() - 14 * 86400
    for root in (OUT, f"{VOL}/reject"):
        for d in os.listdir(root):
            p = os.path.join(root, d)
            if os.path.isdir(p) and os.path.getmtime(p) < keep:
                shutil.rmtree(p, ignore_errors=True)
    try:
        vol.commit()
    except Exception:
        pass
    return "pruned"

@app.function(image=image, volumes={VOL: vol}, schedule=modal.Cron("0 5 * * 1"))
def audit():
    bad = []
    for line in open("/root/rig/models.txt"):
        if line.startswith("#") or not line.strip():
            continue
        sha, name = line.split()
        p = os.path.join(MOD, name)
        if not os.path.exists(p):
                                                                                                                                                                                     bad
