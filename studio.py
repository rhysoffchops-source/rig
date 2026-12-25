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

PAGE = """<!doctype html>
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Playbun Studio</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;1,600&family=Inter:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{--g:#C8A24A;--gl:#F0C462;--bg:#080807;--p:#101010;--ln:#26231d;--tx:#F3EDE2;--mu:#8A8478}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0 auto;background:var(--bg);color:var(--tx);font:14px/1.5 Inter,system-ui,sans-serif;padding:22px 16px 50px;max-width:900px}
.k{font-size:10px;letter-spacing:.34em;text-transform:uppercase;color:var(--g)}
h1{font-family:"Playfair Display",Georgia,serif;font-size:42px;line-height:1;margin:8px 0}
h1 em{color:var(--g)}
.rule{height:1px;background:linear-gradient(90deg,var(--g),transparent);margin:16px 0}
label{display:block;font-size:10px;letter-spacing:.2em;text-transform:uppercase;color:var(--mu);margin:15px 0 6px}
textarea,input{font:inherit}
textarea{width:100%;min-height:105px;background:var(--p);border:1px solid var(--ln);color:var(--tx);padding:13px;outline:0}
button{border:0;cursor:pointer;font:600 10px ui-monospace,monospace;letter-spacing:.16em;text-transform:uppercase;padding:13px 16px;color:#150f02;background:linear-gradient(180deg,var(--gl),#B8860B)}
button.secondary{background:#211d15;color:var(--gl);border:1px solid #4a3d22}
button:disabled{opacity:.4;cursor:wait}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.ref{background:var(--p);border:1px solid var(--ln);padding:11px}
.ref .pick{border:1px dashed #51452c;padding:13px;text-align:center;color:var(--gl);font-size:11px;cursor:pointer}
.ref input[type=file]{display:none}
.ref-previews{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;margin-top:8px}.ref-previews img{width:100%;height:88px;object-fit:cover;border:1px solid var(--ln)}.ref-previews .file-count{grid-column:1/-1;color:var(--mu);font-size:10px}
.ref input[type=range]{width:100%;accent-color:var(--g)}
.row{display:flex;gap:8px;flex-wrap:wrap;margin:15px 0}
#st{font-size:11px;letter-spacing:.12em;color:var(--mu);min-height:20px;margin:12px 0}
#result img{width:100%;display:block;margin-top:12px;border:1px solid var(--ln)}
.section{margin-top:35px}
.sectionhead{display:flex;justify-content:space-between;align-items:center;gap:10px}
.sectionhead h2{font:italic 24px "Playfair Display",Georgia,serif;color:var(--g);margin:0}
.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;margin-top:12px}
.card{background:var(--p);border:1px solid var(--ln);min-width:0}
.card img{width:100%;aspect-ratio:3/4;object-fit:cover;display:block;touch-action:pan-y}
.card video{width:100%;aspect-ratio:3/4;object-fit:cover}
.meta{padding:8px;font-size:10px;color:var(--mu);overflow-wrap:anywhere}
.meta button{width:100%;margin-top:7px;padding:10px 5px;letter-spacing:.08em}
.small{font-size:10px;color:var(--mu)}
#history{font-size:11px;color:var(--mu);white-space:pre-wrap}
a{color:var(--gl)}
@media(min-width:650px){.gallery{grid-template-columns:repeat(4,minmax(0,1fr))}.grid{grid-template-columns:repeat(4,minmax(0,1fr))}}
</style>

<div class="k">Playbun · private studio</div>
<h1>Tell it<br><em>what you want</em></h1>
<p class="small" style="margin:10px 0 0"><a href="/atelier">Open RIG ATELIER · Characters &amp; Albums ↗</a></p>
<div class="rule"></div>

<label>Prompt</label>
<textarea id="prompt" placeholder="Describe the image you want to create"></textarea>

<label>Reference images</label>
<div class="grid">
 <div class="ref">
  <label>Face / identity</label>
  <div class="pick" onclick="pick('face')">Choose face image</div>
  <input id="face" type="file" accept="image/*" multiple>
  <div id="preview-face" class="ref-previews"></div>
  <label>Strength <span id="v-face">0.95</span></label>
  <input id="strength-face" type="range" min="0" max="1" step=".05" value=".95">
 </div>
 <div class="ref">
  <label>Pose</label>
  <div class="pick" onclick="pick('pose')">Choose pose image</div>
  <input id="pose" type="file" accept="image/*" multiple>
  <div id="preview-pose" class="ref-previews"></div>
  <label>Strength <span id="v-pose">0.70</span></label>
  <input id="strength-pose" type="range" min="0" max="1" step=".05" value=".70">
 </div>
 <div class="ref">
  <label>Clothing</label>
  <div class="pick" onclick="pick('clothing')">Choose clothing image</div>
  <input id="clothing" type="file" accept="image/*" multiple>
  <div id="preview-clothing" class="ref-previews"></div>
  <label>Strength <span id="v-clothing">0.70</span></label>
  <input id="strength-clothing" type="range" min="0" max="1" step=".05" value=".70">
 </div>
 <div class="ref">
  <label>Scene / background</label>
  <div class="pick" onclick="pick('scene')">Choose scene image</div>
  <input id="scene" type="file" accept="image/*" multiple>
  <div id="preview-scene" class="ref-previews"></div>
  <label>Strength <span id="v-scene">0.70</span></label>
  <input id="strength-scene" type="range" min="0" max="1" step=".05" value=".70">
 </div>
</div>

<div class="row">
 <button id="generate">Generate image</button>
 <button class="secondary" onclick="clearRefs()">Clear references</button>
</div>
<div id="st"></div>
<div id="result"></div>

<div class="section">
 <div class="sectionhead">
  <h2>Generation library</h2>
  <button class="secondary" onclick="loadLibrary()">Refresh</button>
 </div>
 <div class="small">Long-press a thumbnail to remove it. Select an image to reuse its prompt or create an edited version.</div>
 <div id="gallery" class="gallery"></div>
</div>

<div class="section">
 <div class="sectionhead"><h2>Version history</h2></div>
 <div id="history">Select a generation to view its edit lineage.</div>
</div>


<div class="section" id="video-generator">
 <div class="sectionhead"><h2>Image to video</h2></div>
 <div class="small">Wan 2.2 image-to-video. Upload a starting frame and describe the motion.</div>
 <label>Source video (optional)</label>
 <div class="ref"><label class="pick" for="source-video">Choose source video</label><input id="source-video" type="file" accept="video/*"><div id="source-video-preview" class="small">No source video selected. Wan 2.2 uses extracted frames as visual guidance, not true video-to-video editing.</div></div>
 <label>Starting frame image</label>
 <div class="ref"><label class="pick" for="video-frame">Choose starting frame</label><input id="video-frame" type="file" accept="image/*"></div>
 <label>Additional image references</label>
 <div class="ref"><label class="pick" for="video-references">Choose reference images</label><input id="video-references" type="file" accept="image/*" multiple></div>
 <div class="small">The selected starting frame takes priority. Otherwise, the first extracted video frame is used. Additional images and extracted frames guide the generated clip.</div>
 <div id="video-reference-preview" class="grid"></div>
 <label>Motion prompt</label>
 <textarea id="video-prompt" placeholder="Describe subject movement, camera movement, atmosphere and changes throughout the clip."></textarea>
 <div class="row"><button id="make-video">Generate video</button></div>
 <div id="video-status" class="small"></div>
 <div id="video-result"></div>
</div>

<script>
const el=id=>document.getElementById(id);
const roles=["face","pose","clothing","scene"];
let selectedParent=null;
let library=[];

function pick(role){el(role).click()}
function clearRefs(){
 roles.forEach(role=>{
  el(role).value="";
  el("preview-"+role).replaceChildren();
 });
}
roles.forEach(role=>{
 el(role).addEventListener("change",()=>{
  const files=Array.from(el(role).files);
  const preview=el("preview-"+role);
  preview.replaceChildren();
  files.forEach(file=>{const img=document.createElement("img");img.src=URL.createObjectURL(file);img.alt=file.name;preview.append(img)});
  if(files.length){const count=document.createElement("div");count.className="file-count";count.textContent=files.length+" reference file"+(files.length===1?"":"s")+" selected";preview.append(count)}
 });
 const slider=el("strength-"+role);
 slider.addEventListener("input",()=>el("v-"+role).textContent=slider.value);
});

function file64(file){
 return new Promise((resolve,reject)=>{
  const reader=new FileReader();
  reader.onload=()=>resolve(reader.result.split(",")[1]);
  reader.onerror=reject;
  reader.readAsDataURL(file);
 });
}
async function referencesPayload(){
 const refs=[];
 const metadata=[];
 for(const role of roles){
  const files=Array.from(el(role).files);
  for(const file of files){
   refs.push(await file64(file));
   metadata.push({role,filename:file.name,strength:Number(el("strength-"+role).value)});
  }
 }
 return {refs,reference_metadata:metadata};
}
function setStatus(message){el("st").textContent=message}
function safeText(value){
 const node=document.createElement("span");
 node.textContent=value||"";
 return node.innerHTML;
}
async function generate(){
 const prompt=el("prompt").value.trim();
 if(!prompt){setStatus("Enter a prompt first.");return}
 const button=el("generate");
 button.disabled=true;
 setStatus("Generating...");
 el("result").innerHTML="";
 try{
  const refs=await referencesPayload();
  if(refs.refs.length>12)throw new Error("Choose up to 12 reference images across all four categories.");
  const body={prompt,...refs};
  if(selectedParent)body.parent_id=selectedParent;
  const response=await fetch("/gen",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify(body)
  });
  const data=await response.json();
  if(!response.ok||data.error)throw new Error(data.error||"Generation failed");
  el("result").innerHTML='<img src="'+data.url+'?t='+Date.now()+'" alt="Generated image">';
  setStatus("Saved to library.");
  selectedParent=data.id||null;
  await loadLibrary();
  if(data.id)await loadHistory(data.id);
 }catch(error){setStatus("Generation failed: "+error.message)}
 finally{button.disabled=false}
}
el("generate").addEventListener("click",generate);

async function loadLibrary(){
 const gallery=el("gallery");
 gallery.textContent="Loading library...";
 try{
  const response=await fetch("/library?limit=200");
  if(!response.ok)throw new Error("Library request failed");
  library=await response.json();
  gallery.innerHTML="";
  if(!library.length){gallery.textContent="No generations saved yet.";return}
  for(const item of library){
   const card=document.createElement("div");
   card.className="card";
   const img=document.createElement(item.kind==="video"?"video":"img");
   img.src=item.url;
   img.alt=item.prompt||"Generation";
   img.loading="lazy";
   if(item.kind==="video"){img.controls=true;img.playsInline=true}
   let pressTimer=null;
   let longPressed=false;
   const start=()=>{
    longPressed=false;
    pressTimer=setTimeout(()=>{
     longPressed=true;
     removeGeneration(item.id);
    },650);
   };
   const stop=()=>{if(pressTimer)clearTimeout(pressTimer)};
   if(item.kind!=="video"){
    img.addEventListener("pointerdown",start);
    img.addEventListener("pointerup",stop);
    img.addEventListener("pointerleave",stop);
    img.addEventListener("pointercancel",stop);
    img.addEventListener("click",()=>{
     if(longPressed)return;
     selectGeneration(item);
    });
   }
   const meta=document.createElement("div");
   meta.className="meta";
   const date=document.createElement("div");
   date.textContent=new Date(item.created_at).toLocaleString();
   const prompt=document.createElement("div");
   prompt.textContent=(item.prompt||"").slice(0,110);
   const edit=document.createElement("button");
   edit.className="secondary";
   edit.textContent="Reuse / edit prompt";
   edit.onclick=()=>selectGeneration(item);
   meta.append(date,prompt,edit);
   card.append(img,meta);
   gallery.append(card);
  }
 }catch(error){gallery.textContent="Library unavailable: "+error.message}
}
async function selectGeneration(item){
 selectedParent=item.id;
 el("prompt").value=item.prompt||"";
 el("result").innerHTML='<img src="'+item.url+'" alt="Selected generation">';
 await loadHistory(item.id);
 window.scrollTo({top:0,behavior:"smooth"});
 setStatus("Prompt loaded. Generate to create a child version.");
}
async function loadHistory(id){
 try{
  const response=await fetch("/library/"+encodeURIComponent(id)+"/history");
  const rows=await response.json();
  el("history").textContent=rows.map((row,index)=>
   (index+1)+". "+new Date(row.created_at).toLocaleString()+"\n"+row.prompt
  ).join("\n\n")||"No version history.";
 }catch(error){el("history").textContent="History unavailable: "+error.message}
}
async function removeGeneration(id){
 if(!confirm("Remove this generation from your library?"))return;
 try{
  const response=await fetch("/library/"+encodeURIComponent(id),{method:"DELETE"});
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"Delete failed");
  if(selectedParent===id)selectedParent=null;
  await loadLibrary();
  el("history").textContent="Generation removed.";
 }catch(error){alert("Could not remove generation: "+error.message)}
}
loadLibrary();

const videoEl=id=>document.getElementById(id);
async function makeVideo(){
 const startFrame=videoEl("video-frame").files[0]||null;
 const imageRefs=Array.from(videoEl("video-references").files);
 const sourceVideo=videoEl("source-video").files[0]||null;
 const prompt=videoEl("video-prompt").value.trim();
 if(!startFrame&&!sourceVideo){videoEl("video-status").textContent="Choose a starting frame image or source video.";return}
 if(imageRefs.length+(startFrame?1:0)>12){videoEl("video-status").textContent="Choose up to 12 image inputs including the starting frame.";return}
 if(!prompt){videoEl("video-status").textContent="Enter a motion prompt.";return}
 const button=videoEl("make-video");
 button.disabled=true;
 videoEl("video-status").textContent="Uploading inputs and preparing Wan 2.2...";
 videoEl("video-result").innerHTML="";
 try{
  const start_image=startFrame?await file64(startFrame):"";
  const start_references=[];
  for(const file of imageRefs)start_references.push(await file64(file));
  const source_video=sourceVideo?await file64(sourceVideo):"";
  const response=await fetch("/video",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({prompt,start_image,start_frame_name:startFrame?startFrame.name:"",start_references,start_reference_names:imageRefs.map(file=>file.name),source_video,source_video_name:sourceVideo?sourceVideo.name:""})
  });
  const data=await response.json();
  if(!response.ok||data.error)throw new Error(data.error||"Video generation failed");
  const video=document.createElement("video");
  video.src=data.url+"?t="+Date.now();
  video.controls=true;
  video.playsInline=true;
  video.autoplay=true;
  video.style.width="100%";
  videoEl("video-result").append(video);
  videoEl("video-status").textContent="Video saved to library.";
  if(typeof loadLibrary==="function")await loadLibrary();
 }catch(error){
  videoEl("video-status").textContent="Video generation failed: "+error.message;
 }finally{button.disabled=false}
}
function renderVideoInputs(){
 const preview=videoEl("video-reference-preview");
 preview.replaceChildren();
 const start=videoEl("video-frame").files[0];
 const refs=Array.from(videoEl("video-references").files);
 [...(start?[{file:start,label:"START FRAME"}]:[]),...refs.map((file,index)=>({file,label:"IMAGE REFERENCE "+(index+1)}))].forEach(item=>{
  const card=document.createElement("div");card.className="ref";
  const img=document.createElement("img");img.src=URL.createObjectURL(item.file);img.alt=item.file.name;
  img.style.width="100%";img.style.height="110px";img.style.objectFit="cover";
  const caption=document.createElement("div");caption.className="small";caption.textContent=item.label+" · "+item.file.name;
  card.append(img,caption);preview.append(card);
 });
 videoEl("video-status").textContent=(start?1:0)+refs.length+" image input(s) selected";
}
videoEl("video-frame").addEventListener("change",renderVideoInputs);
videoEl("video-references").addEventListener("change",renderVideoInputs);
videoEl("source-video").addEventListener("change",()=>{
 const file=videoEl("source-video").files[0];
 videoEl("source-video-preview").textContent=file?"SOURCE VIDEO · "+file.name+" · "+(file.size/1048576).toFixed(1)+" MB":"No source video selected.";
});
videoEl("make-video").addEventListener("click",makeVideo);

</script>
"""

def build():
    import base64
    import urllib.request
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
    w = FastAPI()

    @w.get("/", response_class=HTMLResponse)
    def index():
        return HTMLResponse(content=PAGE, status_code=200)

    @w.get("/atelier", response_class=HTMLResponse)
    def atelier():
        from pathlib import Path
        import json
        dashboard = Path("/root/rig/character_dashboard.html").read_text(encoding="utf-8")
        api_url = "https://duriimcocajj--rig-api.us-east.modal.run"
        return HTMLResponse(content=dashboard.replace("__API_BASE__", json.dumps(api_url)), status_code=200)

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
        reference_metadata = payload.get("reference_metadata") or []
        if len(reference_metadata) != len(refs):
            reference_metadata = [{"role": "reference", "strength": 0.7} for _ in refs]
        if len(refs) > 12:
            return JSONResponse({"error": "Maximum 12 reference images"}, status_code=400)
        if refs:
            import io
            from PIL import Image, ImageOps, ImageDraw

            role_names = {
                "face": "FACE / IDENTITY",
                "pose": "POSE / BODY POSITION",
                "clothing": "CLOTHING / OUTFIT",
                "scene": "SCENE / BACKGROUND",
                "reference": "GENERAL VISUAL REFERENCE"
            }
            guidance_lines = []
            for index, metadata in enumerate(reference_metadata):
                role = str(metadata.get("role") or "reference").lower()
                strength = max(0.0, min(1.0, float(metadata.get("strength", 0.7))))
                role_label = role_names.get(role, role.upper())
                guidance_lines.append(
                    f"Reference image {index + 1} is specifically for {role_label}; "
                    f"follow it at guidance strength {strength:.2f}. "
                    "Do not confuse its role with the other reference images."
                )
            prompt += "\n\nREFERENCE IMAGE MAP:\n" + "\n".join(guidance_lines)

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

            draw = ImageDraw.Draw(board)
            for index, source in enumerate(images):
                fitted = ImageOps.contain(source, (tile_w - 20, tile_h - 52))
                x = (index % columns) * tile_w + (tile_w - fitted.width) // 2
                y = (index // columns) * tile_h + 42 + (tile_h - 52 - fitted.height) // 2
                board.paste(fitted, (x, y))
                metadata = reference_metadata[index]
                role = str(metadata.get("role") or "reference").lower()
                strength = max(0.0, min(1.0, float(metadata.get("strength", 0.7))))
                role_label = role_names.get(role, role.upper())
                draw.rectangle(
                    ((index % columns) * tile_w + 8, (index // columns) * tile_h + 7,
                     (index % columns + 1) * tile_w - 8, (index // columns) * tile_h + 34),
                    fill=(12, 12, 12)
                )
                draw.text(
                    ((index % columns) * tile_w + 15, (index // columns) * tile_h + 14),
                    f"{index + 1}. {role_label} · {strength:.2f}",
                    fill=(245, 220, 160)
                )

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
            refs=reference_metadata,
            parent_id=payload.get("parent_id"),
            settings={"seed": seed, "steps": 28, "cfg": 4.0,
                      "denoise": dn, "width": 832, "height": 1216,
                      "reference_roles": reference_metadata},
            kind="image"
        )
        return {"id": record_id, "url": "/img/" + safe_name}


    @w.post("/video")
    async def generate_video(payload: dict):
        import base64, json, urllib.parse, urllib.request
        from pathlib import Path
        from fastapi.responses import JSONResponse
        from rig import comfy

        prompt = (payload.get("prompt") or "").strip()
        encoded = payload.get("start_image") or ""
        extra_references = payload.get("start_references") or []
        source_video = payload.get("source_video") or ""
        if len(extra_references) + (1 if encoded else 0) > 12:
            return JSONResponse({"error": "Maximum 12 image inputs including the starting frame"}, status_code=400)
        if not prompt:
            return JSONResponse({"error": "A motion prompt is required"}, status_code=400)
        if not encoded and not source_video:
            return JSONResponse({"error": "Choose a starting image or source video"}, status_code=400)
        if source_video:
            import subprocess
            video_bytes = base64.b64decode(source_video.split(",")[-1], validate=True)
            if len(video_bytes) > 100 * 1024 * 1024:
                return JSONResponse({"error": "Source video exceeds the 100 MB upload limit"}, status_code=413)
            source_path = "/tmp/rig-source-video"
            with open(source_path, "wb") as source_handle:
                source_handle.write(video_bytes)
            extracted_dir = "/tmp/rig-source-frames"
            os.makedirs(extracted_dir, exist_ok=True)
            for stale in os.listdir(extracted_dir):
                os.remove(os.path.join(extracted_dir, stale))
            extraction = subprocess.run(
                ["ffmpeg", "-y", "-i", source_path, "-vf", "fps=1/2,scale=1280:-2",
                 "-frames:v", "8", os.path.join(extracted_dir, "frame-%02d.png")],
                capture_output=True, text=True, timeout=120
            )
            if extraction.returncode != 0:
                return JSONResponse({"error": "Could not extract frames from source video: " + extraction.stderr[-500:]}, status_code=400)
            extracted = sorted(
                os.path.join(extracted_dir, name) for name in os.listdir(extracted_dir)
                if name.lower().endswith(".png")
            )
            if not extracted:
                return JSONResponse({"error": "No usable frames found in source video"}, status_code=400)
            if not encoded:
                with open(extracted[0], "rb") as first_frame:
                    encoded = base64.b64encode(first_frame.read()).decode("ascii")
                extra_references = [
                    base64.b64encode(Path(path).read_bytes()).decode("ascii")
                    for path in extracted[1:]
                ] + extra_references
            else:
                extra_references = [
                    base64.b64encode(Path(path).read_bytes()).decode("ascii")
                    for path in extracted
                ] + extra_references
            extra_references = extra_references[:11]

        required_models = {
            "wan2.2_ti2v_5B_fp16.safetensors",
            "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
            "wan2.2_vae.safetensors"
        }
        found = set()
        for root, dirs, files in os.walk(MOD):
            found.update(required_models.intersection(files))
            if found == required_models:
                break
        missing = sorted(required_models - found)
        if missing:
            return JSONResponse({
                "error": "Wan 2.2 model files missing from /vol/models: " + ", ".join(missing)
            }, status_code=503)

        try:
            if not comfy.ready(timeout=180):
                return JSONResponse({"error": "ComfyUI is not ready"}, status_code=503)

            nodes = comfy._get("/object_info")
            needed = (
                "LoadImage", "UNETLoader", "CLIPLoader", "VAELoader",
                "WanImageToVideo", "KSampler", "VAEDecode", "VHS_VideoCombine"
            )
            absent = [name for name in needed if name not in nodes]
            if absent:
                return JSONResponse({
                    "error": "Required ComfyUI video nodes missing: " + ", ".join(absent)
                }, status_code=503)

            from PIL import Image, ImageOps, ImageDraw
            import io
            encoded_frames = [encoded, *extra_references[:11]]
            frames = []
            for item in encoded_frames:
                raw = base64.b64decode(item.split(",")[-1], validate=True)
                with Image.open(io.BytesIO(raw)) as source:
                    frames.append(ImageOps.exif_transpose(source).convert("RGB"))
            if len(frames) == 1:
                frames[0].save("/tmp/rig-video-start.png", format="PNG")
            else:
                columns = min(3, len(frames))
                rows = (len(frames) + columns - 1) // columns
                board = Image.new("RGB", (1280, 720), (20, 20, 20))
                draw = ImageDraw.Draw(board)
                tile_w, tile_h = 1280 // columns, 720 // rows
                for index, source in enumerate(frames):
                    fitted = ImageOps.contain(source, (tile_w - 20, tile_h - 42))
                    x = (index % columns) * tile_w + (tile_w - fitted.width) // 2
                    y = (index // columns) * tile_h + 30 + (tile_h - 42 - fitted.height) // 2
                    board.paste(fitted, (x, y))
                    draw.text(((index % columns) * tile_w + 10, (index // columns) * tile_h + 8),
                              "START FRAME" if index == 0 else "REFERENCE " + str(index),
                              fill=(235, 205, 145))
                board.save("/tmp/rig-video-start.png", format="PNG")

            uploaded = comfy.upload("/tmp/rig-video-start.png", "rig-video-start.png")

            workflow_path = (
                Path(__file__).resolve().parent / "rig" / "workflows" / "wan_i2v.json"
            )
            with workflow_path.open("r", encoding="utf-8") as handle:
                workflow = json.load(handle)

            workflow["1"]["inputs"]["image"] = uploaded
            workflow["5"]["inputs"]["text"] = prompt
            workflow["6"]["inputs"]["text"] = (
                "static, warped, morphing, flicker, jitter, low quality"
            )
            workflow["8"]["inputs"]["seed"] = random.randint(1, 2**31 - 1)

            media = comfy.run_media(workflow, timeout=300)
            videos = [item for item in media if item.get("media_type") == "video"]
            if not videos:
                return JSONResponse({
                    "error": "Workflow returned no video output"
                }, status_code=500)

            output = videos[0]
            query = urllib.parse.urlencode({
                "filename": output["filename"],
                "subfolder": output.get("subfolder", ""),
                "type": output.get("type", "output")
            })
            request = urllib.request.Request(
                "http://127.0.0.1:8188/view?" + query
            )
            with urllib.request.urlopen(request, timeout=180) as response:
                video_data = response.read()

            safe_name = Path(output["filename"]).name
            if not safe_name.lower().endswith((".mp4", ".webm", ".gif")):
                return JSONResponse({
                    "error": "Unsupported video output: " + safe_name
                }, status_code=500)

            destination = os.path.join(OUTDIR, safe_name)
            with open(destination, "wb") as handle:
                handle.write(video_data)
            vol.commit()

            video_node = workflow["7"]["inputs"]
            sampler_node = workflow["8"]["inputs"]
            combine_node = workflow["10"]["inputs"]
            record_id = save_generation(
                prompt=prompt,
                filename=safe_name,
                refs=([{"role": "start_frame", "filename": payload.get("start_frame_name", "")}] if payload.get("start_frame_name") else []) + [
                    {"role": "video_reference", "filename": name}
                    for name in (payload.get("start_reference_names") or [])
                ] + ([{"role": "source_video", "filename": payload.get("source_video_name", "")}] if source_video else []),
                settings={
                    "workflow": "wan2.2_ti2v_5B",
                    "width": 1920,
                    "height": 1080,
                    "latent_width": video_node["width"],
                    "latent_height": video_node["height"],
                    "frames": video_node["length"],
                    "fps": combine_node["frame_rate"],
                    "steps": sampler_node["steps"],
                    "cfg": sampler_node["cfg"],
                    "sampler": sampler_node["sampler_name"],
                    "decode": "tiled"
                },
                kind="video"
            )
            return JSONResponse({
                "id": record_id,
                "url": "/img/" + safe_name,
                "kind": "video",
                "bytes": len(video_data)
            })

        except Exception as error:
            return JSONResponse({
                "error": "Video generation error: " + str(error)[:400]
            }, status_code=500)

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

