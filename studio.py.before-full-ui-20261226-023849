import os, random, shutil, subprocess, modal
from rig.app import app, vol, image, VOL, MOD

OUTDIR = "/vol/library/files"
DB_PATH = "/vol/library/library.db"

def library_db():
    import sqlite3
    os.makedirs(OUTDIR, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS generations (
            id TEXT PRIMARY KEY,
            parent_id TEXT,
            created_at TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'image',
            prompt TEXT NOT NULL,
            settings TEXT NOT NULL,
            references_json TEXT NOT NULL,
            filename TEXT NOT NULL,
            deleted INTEGER NOT NULL DEFAULT 0
        )
    """)
    db.commit()
    return db

def save_generation(prompt, filename, refs=None, parent_id=None,
                    settings=None, kind="image"):
    import uuid, json, datetime
    record_id = str(uuid.uuid4())
    db = library_db()
    db.execute("""
        INSERT INTO generations
        (id,parent_id,created_at,kind,prompt,settings,references_json,filename)
        VALUES (?,?,?,?,?,?,?,?)
    """, (
        record_id, parent_id,
        datetime.datetime.now(datetime.timezone.utc).isoformat(),
        kind, prompt, json.dumps(settings or {}),
        json.dumps(refs or []), filename
    ))
    db.commit()
    db.close()
    vol.commit()
    return record_id

NEG = "anime, manga, illustration, cartoon, cel shading, comic art, stylized art, 3d render, CGI, game graphics, doll-like face, plastic skin, artificial skin, exaggerated features, extra limbs, warped hands, text, watermark, blurry, low resolution, oversmoothed skin, painterly texture"

PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>Playbun Studio</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;1,600&family=Inter:wght@400;500&display=swap" rel=stylesheet>
<style>
:root{--g:#C8A24A;--gl:#F0C462;--bg:#080807;--p:#101010;--ln:#26231d;--tx:#F3EDE2;--mu:#8A8478}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0 auto;background:var(--bg);color:var(--tx);font:15px/1.5 Inter,system-ui,sans-serif;padding:22px 18px 40px;max-width:560px}
.k{font-size:10px;letter-spacing:.34em;text-transform:uppercase;color:var(--g)}
h1{font-family:"Playfair Display",Georgia,serif;font-size:44px;line-height:.95;margin:8px 0 2px;letter-spacing:-.02em}
h1 em{font-style:italic;color:var(--g)}
.rule{height:1px;background:linear-gradient(90deg,var(--g),transparent);margin:14px 0 20px}
label{display:block;font-size:10px;letter-spacing:.26em;text-transform:uppercase;color:var(--mu);margin:18px 0 7px}
textarea{width:100%;background:var(--p);border:1px solid var(--ln);color:var(--tx);font:15px/1.5 inherit;padding:14px;outline:0;min-height:96px}
.slot{border:1px dashed var(--ln);padding:12px;font-size:12px;color:var(--mu);text-align:center}
.thumbs{display:flex;gap:8px;flex-wrap:wrap;margin-top:9px}
.thumbs img{width:56px;height:56px;object-fit:cover;border:1px solid var(--ln)}
.row{display:flex;gap:9px;margin-top:18px}
button{border:0;cursor:pointer;font:600 11px/1 ui-monospace,monospace;letter-spacing:.28em;text-transform:uppercase;padding:16px 22px;color:#150f02;background:linear-gradient(180deg,var(--gl),#B8860B)}
button:disabled{opacity:.4}
#st{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--mu);margin-top:14px;min-height:16px}
#out img{width:100%;display:block;border:1px solid var(--ln);margin-top:18px}
a{color:var(--gl);font-size:12px}
</style>
<div class=k>Playbun · private studio</div>
<h1>Tell it<br><em>what you want</em></h1>
<div class=rule></div>
<label>Instruction</label>
<textarea id=p placeholder="nude woman on her back, knees up, thighs wide apart, thick cock entering her, overhead POV, warm lamp light"></textarea>
<label>Her face</label>
<div class=slot id=fs>tap to add face</div>
<input type=file id=fi accept=image/* hidden>
<label>References</label>
<div class=slot id=rs>tap to add reference images</div>
<input type=file id=ri accept=image/* multiple hidden>
<div class=thumbs id=th></div>
<div class=row><button id=go>render</button></div>
<div id=st></div><div id=out></div>
<script>
const g=i=>document.getElementById(i);
let face=null,refs=[];
g('fs').onclick=()=>g('fi').click();
g('rs').onclick=()=>g('ri').click();
g('fi').onchange=()=>{face=g('fi').files[0]||null;g('fs').textContent=face?face.name:'tap to add face'};
g('ri').onchange=()=>{const incoming=Array.from(g('ri').files);const room=4-refs.length;if(incoming.length>room)g('st').textContent='Maximum 4 references';refs.push(...incoming.slice(0,room));g('ri').value='';draw()};
function draw(){g('th').innerHTML='';refs.forEach((f,i)=>{const m=document.createElement('img');m.src=URL.createObjectURL(f);m.onclick=()=>{refs.splice(i,1);draw()};g('th').append(m)})}
const b64=f=>new Promise(r=>{const fr=new FileReader();fr.onload=()=>r(fr.result.split(',')[1]);fr.readAsDataURL(f)});
g('go').onclick=async()=>{const t=g('p').value.trim();if(!t)return;
g('go').disabled=true;g('st').textContent='rendering…';g('out').innerHTML='';
const body={prompt:t};
if(face)body.face=await b64(face);
if(refs.length)body.refs=await Promise.all(refs.map(b64));
try{const r=await fetch('/gen',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const j=await r.json();
if(j.error){g('st').textContent=j.error}else{
g('out').innerHTML='<img src="'+j.url+'?t='+Date.now()+'">';
g('st').innerHTML='done · <a href="'+j.url+'" download>save</a>'}}
catch(e){g('st').textContent='failed'}
g('go').disabled=false};
</script>"""

def build():
    import base64
    import urllib.request
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
    w = FastAPI()

    @w.get("/", response_class=HTMLResponse)
    def index():
        return HTMLResponse(content=PAGE, status_code=200)

    @w.get("/health")
    def health():
        return JSONResponse({"status": "ok"})

    @w.get("/library")
    def library(limit: int = 100, offset: int = 0):
        import json
        db = library_db()
        rows = db.execute("""
            SELECT * FROM generations WHERE deleted=0
            ORDER BY created_at DESC LIMIT ? OFFSET ?
        """, (max(1, min(limit, 200)), max(0, offset))).fetchall()
        db.close()
        return JSONResponse([{
            "id": r["id"], "parent_id": r["parent_id"],
            "created_at": r["created_at"], "kind": r["kind"],
            "prompt": r["prompt"], "settings": json.loads(r["settings"]),
            "references": json.loads(r["references_json"]),
            "url": "/img/" + r["filename"]
        } for r in rows])

    @w.get("/library/{record_id}")
    def generation_detail(record_id: str):
        import json
        db = library_db()
        row = db.execute(
            "SELECT * FROM generations WHERE id=? AND deleted=0",
            (record_id,)
        ).fetchone()
        db.close()
        if not row:
            return JSONResponse({"error": "Generation not found"}, status_code=404)
        return JSONResponse({
            "id": row["id"], "parent_id": row["parent_id"],
            "created_at": row["created_at"], "kind": row["kind"],
            "prompt": row["prompt"], "settings": json.loads(row["settings"]),
            "references": json.loads(row["references_json"]),
            "url": "/img/" + row["filename"]
        })

    @w.get("/library/{record_id}/history")
    def generation_history(record_id: str):
        import json
        db = library_db()
        rows = db.execute("""
            WITH RECURSIVE lineage(id,parent_id,created_at,kind,prompt,settings,
                                   references_json,filename,deleted) AS (
                SELECT id,parent_id,created_at,kind,prompt,settings,
                       references_json,filename,deleted
                FROM generations WHERE id=?
                UNION ALL
                SELECT g.id,g.parent_id,g.created_at,g.kind,g.prompt,g.settings,
                       g.references_json,g.filename,g.deleted
                FROM generations g JOIN lineage l ON g.id=l.parent_id
            )
            SELECT * FROM lineage WHERE deleted=0 ORDER BY created_at ASC
        """, (record_id,)).fetchall()
        db.close()
        return JSONResponse([{
            "id": r["id"], "parent_id": r["parent_id"],
            "created_at": r["created_at"], "kind": r["kind"],
            "prompt": r["prompt"], "settings": json.loads(r["settings"]),
            "references": json.loads(r["references_json"]),
            "url": "/img/" + r["filename"]
        } for r in rows])

    @w.delete("/library/{record_id}")
    def delete_generation(record_id: str):
        db = library_db()
        cur = db.execute(
            "UPDATE generations SET deleted=1 WHERE id=? AND deleted=0",
            (record_id,)
        )
        db.commit()
        db.close()
        vol.commit()
        if not cur.rowcount:
            return JSONResponse({"error": "Generation not found"}, status_code=404)
        return JSONResponse({"deleted": record_id})

    @w.get("/img/{name}")
    def img(name: str):
        from pathlib import Path
        safe = Path(name).name
        target = os.path.join(OUTDIR, safe)
        if not os.path.isfile(target):
            return JSONResponse({"error": "File not found"}, status_code=404)
        return FileResponse(target)

    @w.post("/gen")
    async def gen(payload: dict):
        from rig import comfy
        prompt = (payload.get("prompt") or "").strip()
        prompt = (
            "Photorealistic real-world photography, lifelike photographic image, "
            "natural human proportions and anatomy, realistic skin texture and pores, "
            "authentic lighting, physically accurate shadows, natural colours, "
            "real camera optics, fine photographic detail. "
            "The result must look like an actual photograph, not artwork or animation. "
            + prompt
        )
        if not prompt:
            return JSONResponse({"error": "no instruction"}, status_code=400)
        comfy.ready()
        seed = random.randint(1, 10**9)
        g = {
            "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": "t5xxl_fp16.safetensors", "type": "chroma"}},
            "2": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 0]}},
            "3": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["1", 0]}},
            "8": {"class_type": "UNETLoader", "inputs": {"unet_name": "Chroma1-HD-fp8mixed.safetensors", "weight_dtype": "default"}},
            "9": {"class_type": "VAELoader", "inputs": {"vae_name": "vae/ae.safetensors"}},
        }
        refs = payload.get("refs") or []
        if len(refs) > 4:
            return JSONResponse({"error": "Maximum 4 reference images"}, status_code=400)
        if refs:
            import io
            from PIL import Image, ImageOps

            images = []
            for encoded in refs:
                raw = base64.b64decode(encoded.split(",")[-1], validate=True)
                with Image.open(io.BytesIO(raw)) as source:
                    images.append(ImageOps.exif_transpose(source).convert("RGB"))

            count = len(images)
            columns = 1 if count <= 2 else 2
            rows = (count + columns - 1) // columns
            board = Image.new("RGB", (832, 1216), (24, 24, 24))
            tile_w, tile_h = 832 // columns, 1216 // rows

            for index, source in enumerate(images):
                fitted = ImageOps.contain(source, (tile_w - 20, tile_h - 20))
                x = (index % columns) * tile_w + (tile_w - fitted.width) // 2
                y = (index // columns) * tile_h + (tile_h - fitted.height) // 2
                board.paste(fitted, (x, y))

            board_path = "/tmp/reference-board.png"
            board.save(board_path, format="PNG")
            uploaded = comfy.upload(board_path, "reference-board.png")
            g["10"] = {"class_type": "LoadImage", "inputs": {"image": uploaded}}
            g["12"] = {"class_type": "ImageScale", "inputs": {"image": ["10", 0], "upscale_method": "lanczos", "width": 832, "height": 1216, "crop": "disabled"}}
            g["11"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["12", 0], "vae": ["9", 0]}}
            lat, dn = ["11", 0], 0.28
        else:
            g["4"] = {"class_type": "EmptySD3LatentImage", "inputs": {"width": 832, "height": 1216, "batch_size": 1}}
            lat, dn = ["4", 0], 1.0
        g["5"] = {"class_type": "KSampler", "inputs": {"model": ["8", 0], "positive": ["2", 0], "negative": ["3", 0], "latent_image": lat, "seed": seed, "steps": 28, "cfg": 4.0, "sampler_name": "euler", "scheduler": "simple", "denoise": dn}}
        g["6"] = {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["9", 0]}}
        g["7"] = {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": "s"}}
        try:
            files = comfy.run(g, timeout=420)
        except Exception as e:
            return JSONResponse({"error": str(e)[:220]}, status_code=500)
        if not files:
            return JSONResponse({"error": "no output"}, status_code=500)
        import urllib.parse
        image = files[0]
        query = urllib.parse.urlencode({
            "filename": image["filename"],
            "subfolder": image.get("subfolder", ""),
            "type": image.get("type", "output")
        })
        request = urllib.request.Request("http://127.0.0.1:8188/view?" + query)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                image_data = response.read()
        except Exception as e:
            return JSONResponse({"error": "Image retrieval failed: " + str(e)[:160]}, status_code=500)

        safe_name = os.path.basename(image["filename"])
        out = os.path.join(OUTDIR, safe_name)
        with open(out, "wb") as f:
            f.write(image_data)
        vol.commit()

        if payload.get("face"):
            try:
                from rig.face import swap
                os.environ.setdefault("INSIGHT_ROOT", "/vol/models/insightface")
                open("/tmp/face.png", "wb").write(base64.b64decode(payload["face"].split(",")[-1]))
                swap.still512("/tmp/face.png", out, "/tmp/sw.png", weight=0.95, boost=2.0, enhance=False)
                shutil.copy("/tmp/sw.png", out)
            except Exception:
                pass
        record_id = save_generation(
            prompt=payload.get("prompt", ""),
            filename=safe_name,
            refs=payload.get("reference_metadata", []),
            parent_id=payload.get("parent_id"),
            settings={"seed": seed, "steps": 28, "cfg": 4.0,
                      "denoise": dn, "width": 832, "height": 1216},
            kind="image"
        )
        return {"id": record_id, "url": "/img/" + safe_name}

    return w

@app.function(image=image, volumes={VOL: vol}, gpu="A10G", timeout=7200,
              scaledown_window=60, min_containers=0, max_containers=1)
@modal.web_server(8000, startup_timeout=900)
def studio():
    import uvicorn
    os.makedirs(OUTDIR, exist_ok=True)
    for sub in ("checkpoints", "diffusion_models", "text_encoders", "vae"):
        d = "/opt/comfy/models/" + sub
        if os.path.islink(d):
            continue
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.symlink(MOD, d)
    subprocess.Popen(["python", "main.py", "--listen", "127.0.0.1", "--port", "8188",
                      "--disable-auto-launch", "--output-directory", OUTDIR], cwd="/opt/comfy")
    print("UVICORN STARTING", flush=True)
    subprocess.Popen(
        ["python", "-c", "import uvicorn, studio; uvicorn.run(studio.build(), host='0.0.0.0', port=8000)"],
        cwd=os.path.dirname(os.path.abspath(__file__)))

