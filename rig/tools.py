import os, uuid
from rig.app import OUT, VOL
from rig.engine import Engine
from rig.face import swap, quality

def _take(files, jid):
    rec = files[0]
    sub = rec.get("subfolder", "") if isinstance(rec, dict) else ""
    name = rec.get("filename", rec) if isinstance(rec, dict) else rec
    for p in (os.path.join(OUT, "raw", sub, name), os.path.join(OUT, sub, name)):
        if os.path.exists(p):
            return open(p, "rb").read()
    raise FileNotFoundError(name)

def _w(raw, tag):
    p = "/tmp/" + tag + "_" + uuid.uuid4().hex[:6] + ".png"
    open(p, "wb").write(raw)
    return p

def generate(jid, base, prompt, neg, seed, w, h, steps=34, cfg=4.8):
    e = Engine()
    return _take(e.still.remote(jid, base, prompt, neg, seed, w, h), jid)

def detail(jid, base, raw, seed):
    e = Engine()
    return _take(e.detail.remote(jid, base, raw, seed), jid)

def edit(jid, raw, instruction, seed=0):
    e = Engine()
    return _take(e.edit.remote(jid, raw, instruction, seed), jid)

def upscale(jid, raw):
    e = Engine()
    return _take(e.upscale.remote(jid, raw), jid)

def faceswap(jid, face, raw, weight=0.92):
    src, tgt = _w(face, "f"), _w(raw, "t")
    out = "/tmp/out_" + uuid.uuid4().hex[:6] + ".png"
    swap.still(src, tgt, out, weight=weight)
    return open(out, "rb").read(), quality.similarity(src, out)

def restore(jid, raw):
    from rig.face import fit
    src = _w(raw, "r")
    out = "/tmp/res_" + uuid.uuid4().hex[:6] + ".png"
    fit.restore(src, out)
    return open(out, "rb").read()
