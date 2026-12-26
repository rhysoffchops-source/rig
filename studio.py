import os, random, shutil, subprocess, modal
from rig.app import app, vol, image, VOL, MOD, jobs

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

NEG = "malformed anatomy, duplicated body parts, extra limbs, fused fingers, malformed hands, distorted facial features, inconsistent character identity, unwanted text, logos, watermarks, severe blur, low resolution, compression artifacts"

PAGE = """<!doctype html>
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RIG Studio | Professional Adult Content Creation</title>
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
textarea,input,select{font:inherit}
select{width:100%;background:var(--p);border:1px solid var(--ln);color:var(--tx);padding:12px}
textarea{width:100%;min-height:105px;background:var(--p);border:1px solid var(--ln);color:var(--tx);padding:13px;outline:0}
button{border:0;cursor:pointer;font:600 10px ui-monospace,monospace;letter-spacing:.16em;text-transform:uppercase;padding:13px 16px;color:#150f02;background:linear-gradient(180deg,var(--gl),#B8860B)}
button.secondary{background:#211d15;color:var(--gl);border:1px solid #4a3d22}
button:disabled{opacity:.4;cursor:wait}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.ref{background:var(--p);border:1px solid var(--ln);padding:11px}
.ref .pick{border:1px dashed #51452c;padding:13px;text-align:center;color:var(--gl);font-size:11px;cursor:pointer}
.ref input[type=file]{display:block}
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
.image-studio{margin:18px 0 0;padding:20px;border:1px solid #554525;border-radius:16px;background:linear-gradient(145deg,rgba(200,162,74,.10),rgba(16,16,16,.96) 38%);box-shadow:0 18px 48px rgba(0,0,0,.24)}
.image-studio>.studio-title{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 14px;padding-bottom:12px;border-bottom:1px solid #4b3b20}
.image-studio .studio-title h2{margin:0;font:italic 25px "Playfair Display",Georgia,serif;color:var(--gl)}
.studio-tag{font:9px ui-monospace,monospace;letter-spacing:.18em;color:#d9bd7a;border:1px solid #66522c;border-radius:30px;padding:7px 10px;white-space:nowrap}
.video-studio{margin-top:30px;padding:20px;border:1px solid #28536a;border-radius:16px;background:linear-gradient(145deg,rgba(36,105,137,.16),rgba(10,15,20,.98) 42%);box-shadow:0 18px 48px rgba(0,0,0,.24)}
.video-studio .sectionhead h2{color:#8ed8f5}
.video-studio .studio-tag{color:#a5e5fb;border-color:#376b82}
.file-control{display:block!important;width:100%;min-height:44px;padding:9px;background:#090909;border:1px solid #51452c;border-radius:5px;color:var(--tx);font-size:11px;cursor:pointer}
.file-control::file-selector-button{margin-right:10px;padding:9px 12px;border:1px solid #8e7137;border-radius:3px;background:#2b2416;color:#f0c462;font:600 10px ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;cursor:pointer}
.file-help{margin-top:6px;color:var(--mu);font-size:10px}
.studio-purpose{max-width:760px;margin:12px 0 0;color:#c9bda7;font-size:12px;line-height:1.75;border-left:2px solid var(--g);padding:5px 0 5px 12px}.quick-links{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}
.quick-links a{display:inline-flex;align-items:center;padding:8px 11px;border:1px solid #554525;border-radius:30px;background:#17140f;color:var(--gl);font-size:10px;text-decoration:none}
.quick-links a:hover{background:#292113}
@media(max-width:520px){.image-studio,.video-studio{padding:14px}.image-studio>.studio-title h2{font-size:22px}}
.prompt-tools{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:8px 0 7px;padding:10px 12px;border:1px solid #554525;border-radius:8px;background:rgba(200,162,74,.07)}
.prompt-toggle{display:flex;align-items:center;gap:9px;margin:0;color:var(--gl);font-size:10px;letter-spacing:.12em;cursor:pointer}
.prompt-toggle input{width:17px;height:17px;margin:0;accent-color:var(--g)}
.prompt-state{font-size:9px;color:var(--mu);letter-spacing:.1em}
.enhanced-prompt{width:100%;min-height:84px;margin-top:8px;padding:10px;border:1px solid #383124;border-radius:6px;background:#0a0907;color:#c9c0ad;font:11px/1.55 ui-monospace,monospace}
.enhanced-prompt[hidden]{display:none}
.video-studio .prompt-tools{border-color:#28536a;background:rgba(36,105,137,.09)}
.video-studio .prompt-toggle{color:#a5e5fb}
.video-studio .enhanced-prompt{border-color:#254253}
@media(min-width:650px){.gallery{grid-template-columns:repeat(4,minmax(0,1fr))}.grid{grid-template-columns:repeat(4,minmax(0,1fr))}}
</style>

<div class="k">RIG STUDIO · PROFESSIONAL ADULT CONTENT CREATION</div>
<h1>Professional adult content<br><em>creation studio</em></h1>
<p class="studio-purpose">A dedicated character, scenario, image and video production workspace. Build fictional adult identities, direct the exact scene you want, and create consistent stills and motion.</p>
<div class="quick-links"><a href="#gallery">Open generation library ↓</a><a href="/atelier#saved-library">Open saved character albums ↗</a><a href="/atelier">Open character studio ↗</a></div>
<div class="rule"></div>

<section class="image-studio" id="image-generator">
 <div class="studio-title"><h2>Adult image production</h2><span class="studio-tag">CHARACTER · SCENARIO · STILL</span></div>
<label for="prompt">Adult scene / character production brief</label>
<textarea id="prompt" placeholder="Describe the adult characters, appearance, body details, wardrobe or nudity, scenario, pose, interaction, expression, setting, camera and desired visual style..."></textarea>
<div class="prompt-tools"><label class="prompt-toggle"><input id="auto-enhance" type="checkbox" checked><span>Adult-production prompt direction</span></label><span id="enhance-state" class="prompt-state">RIG PRODUCTION DIRECTION ON</span></div>
<div id="enhanced-prompt-wrap"><label for="enhanced-prompt" style="margin-top:7px">RIG production prompt · live model preview</label><textarea id="enhanced-prompt" class="enhanced-prompt" readonly aria-live="polite"></textarea></div>
<div class="ref" style="margin:14px 0"><label for="source-image">Image-to-image · Source image</label><input class="file-control" id="source-image" type="file" accept="image/png,image/jpeg,image/webp,image/*"><div class="file-help">Choose the image you want to transform. Your selected image appears below.</div><div id="source-image-preview" class="ref-previews"></div><label>Transformation strength <span id="source-denoise-value">0.55</span></label><input id="source-denoise" type="range" min="0.05" max="1" step="0.05" value="0.55" style="width:100%;accent-color:var(--g)"><div class="small">Lower values preserve more of the source image. Higher values allow larger prompt-driven changes. Combine this source image with face, pose, clothing and scene references below.</div></div>
<label>Additional image references · face, pose, clothing and scene</label>
<div class="grid">
 <div class="ref">
  <label>Face / identity</label>
  <input class="file-control" id="face" type="file" accept="image/*" multiple aria-label="Choose face or identity reference images">
  <div id="preview-face" class="ref-previews"></div>
  <label>Strength <span id="v-face">0.95</span></label>
  <input id="strength-face" type="range" min="0" max="1" step=".05" value=".95">
 </div>
 <div class="ref">
  <label>Pose</label>
  <input class="file-control" id="pose" type="file" accept="image/*" multiple aria-label="Choose pose reference images">
  <div id="preview-pose" class="ref-previews"></div>
  <label>Strength <span id="v-pose">0.70</span></label>
  <input id="strength-pose" type="range" min="0" max="1" step=".05" value=".70">
 </div>
 <div class="ref">
  <label>Clothing</label>
  <input class="file-control" id="clothing" type="file" accept="image/*" multiple aria-label="Choose clothing reference images">
  <div id="preview-clothing" class="ref-previews"></div>
  <label>Strength <span id="v-clothing">0.70</span></label>
  <input id="strength-clothing" type="range" min="0" max="1" step=".05" value=".70">
 </div>
 <div class="ref">
  <label>Scene / background</label>
  <input class="file-control" id="scene" type="file" accept="image/*" multiple aria-label="Choose scene or background reference images">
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

</section>

<div class="section video-studio" id="video-generator">
 <div class="sectionhead"><div><h2>Adult video production</h2><div class="small">Scenario-directed image-to-video and video-to-video production</div></div><span class="studio-tag">CHARACTER · ACTION · MOTION</span></div>
 <div class="small">Direct the requested adult scene, preserve character identity, and transform existing footage or animate a still image.</div>
 <label>Generation mode</label>
 <select id="video-mode">
  <option value="v2v">Video to video · Wan 2.1 VACE 14B</option>
  <option value="i2v">Image to video · Wan 2.2</option>
 </select>
 <div id="v2v-fields">
  <label>Source video · up to 20 seconds / 100 MB</label>
  <div class="ref"><label for="source-video">Source video</label><input class="file-control" id="source-video" type="file" accept="video/mp4,video/webm,video/quicktime,video/*"><div id="source-video-preview" class="small">The complete source clip is used as motion and structure conditioning, not just sampled screenshots.</div></div>
  <label>Reference images · up to two</label>
  <div class="ref"><label for="v2v-reference-images">Style / identity references</label><input class="file-control" id="v2v-reference-images" type="file" accept="image/*" multiple><div id="v2v-reference-preview" class="grid"></div><div class="small">Both references are combined into one labelled conditioning board for Wan VACE. With no references, source-only video conditioning is used.</div></div>
  <label>Video conditioning strength <span id="video-strength-value">0.90</span></label>
  <input id="video-strength" type="range" min="0.1" max="1" step="0.05" value="0.9" style="width:100%;accent-color:var(--g)">
  <div class="small">Higher values preserve more of the source video's structure and motion. Lower values allow stronger prompt-driven changes.</div>
 </div>
 <div id="i2v-fields" hidden>
  <label>Starting frame image</label>
  <div class="ref"><label for="video-frame">Starting frame image</label><input class="file-control" id="video-frame" type="file" accept="image/*"></div>
  <label>Additional image references</label>
  <div class="ref"><label for="video-references">Additional reference images</label><input class="file-control" id="video-references" type="file" accept="image/*" multiple></div>
  <div class="small">Wan 2.2 generates a new clip from the starting frame and optional visual references.</div>
  <div id="video-reference-preview" class="grid"></div>
 </div>
 <label for="video-prompt">Adult video scene / transformation brief</label>
 <textarea id="video-prompt" placeholder="Describe the adult characters, exact scenario and action, appearance, wardrobe or nudity, expressions, movement, interaction, setting, camera direction and visual style..."></textarea>
 <div class="prompt-tools"><label class="prompt-toggle"><input id="video-auto-enhance" type="checkbox" checked><span>Adult video-production direction</span></label><span id="video-enhance-state" class="prompt-state">RIG VIDEO DIRECTION ON</span></div>
 <div id="video-enhanced-wrap"><label for="video-enhanced-prompt" style="margin-top:7px">RIG video-production prompt · live model preview</label><textarea id="video-enhanced-prompt" class="enhanced-prompt" readonly aria-live="polite"></textarea></div>
 <div class="row"><button id="make-video">Transform video</button></div>
 <div id="video-status" class="small"></div>
 <div id="video-result"></div>
</div>

<script>
const el=id=>document.getElementById(id);
const roles=["face","pose","clothing","scene"];
let selectedParent=null;
let library=[];

el("source-image").addEventListener("change",()=>{const file=el("source-image").files[0],preview=el("source-image-preview");preview.replaceChildren();if(!file)return;if(file.size>20*1024*1024){el("source-image").value="";setStatus("Source image exceeds the 20 MB upload limit.");return;}const img=document.createElement("img");img.src=URL.createObjectURL(file);img.alt=file.name;preview.append(img);const label=document.createElement("div");label.className="file-count";label.textContent="SOURCE IMAGE · "+file.name;preview.append(label)});
el("source-denoise").addEventListener("input",()=>el("source-denoise-value").textContent=el("source-denoise").value);
function clearRefs(){
 roles.forEach(role=>{el(role).value="";el("preview-"+role).replaceChildren()});
 el("source-image").value="";el("source-image-preview").replaceChildren();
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
// RIG SCOPE LOCK: these builders enhance adult-content production briefs. They must
// never turn the product into a generic photography enhancer or silently sanitise the brief.
function enhanceImagePrompt(raw){
 const source=raw.trim();
 if(!source)return "";
 const stylized=/(anime|manga|illustrat|cartoon|comic|cel.?shad|2d art|3d character|rendered|toon)/i.test(source);
 const portrait=/(close.?up|head.?shot|portrait|head and shoulders|beauty shot)/i.test(source);
 const fullBody=/(full.?body|head.?to.?toe|wide shot|long shot|standing shot)/i.test(source);
 const framing=portrait?"FRAMING: deliberate portrait or close-up composition, face and requested expression clearly readable, intentional crop and controlled background separation.":fullBody?"FRAMING: retain the complete adult subject from head to toe, keep requested pose and body proportions readable, avoid cutting off limbs, and include the requested environment.":"FRAMING: choose a deliberate composition that clearly shows the requested adult characters, scenario, pose and relevant environment; preserve the requested camera distance and perspective if specified.";
 const style=stylized?"VISUAL STYLE: faithfully retain the exact requested anime, manga, illustration, cartoon, comic, cel-shaded or 3D-rendered art direction. Preserve its linework, rendering method, palette, stylisation and character proportions. Do not convert it to photography.":"VISUAL STYLE: follow the user's requested realism level and reference aesthetic. Where photorealism is requested, use convincing skin and material detail, physically coherent lighting, controlled highlights and shadows, lens-appropriate depth of field and clean subject focus. Do not impose photorealism when another style is requested.";
 const production="RIG ADULT-CONTENT PRODUCTION DIRECTION: treat the supplied text as the controlling creative brief for a fictional adult cast. Preserve the requested adult subject design, appearance and body characteristics; wardrobe, lingerie, costume or nudity as specified; scenario, pose, physical interaction, expression, mood, setting and degree of intimacy exactly as described. Translate the brief into clear visual instructions for the generation model without removing, toning down, or replacing requested adult elements. Maintain recognisable character identity and coherent anatomy across all subjects."+String.fromCharCode(10);
 const craft="PRODUCTION CRAFT: intentional art direction, readable subject separation, coherent staging, believable materials and skin texture appropriate to the selected style, controlled lighting, precise focus, consistent perspective and polished commercial finish. Do not invent extra characters, props, wardrobe, actions, relationships or locations. Avoid malformed anatomy, duplicated features, fused fingers, unwanted text, logos and watermarks.";
 return production+source+String.fromCharCode(10)+String.fromCharCode(10)+style+String.fromCharCode(10)+framing+String.fromCharCode(10)+craft;
}
function enhanceVideoPrompt(raw){
 const source=raw.trim();
 if(!source)return "";
 const stylized=/(anime|manga|illustrat|cartoon|comic|cel.?shad|2d animation|3d character|rendered)/i.test(source);
 const style=stylized?"Preserve the requested animated or illustrated visual language, including linework, shape design, palette and motion style; do not convert it to live-action footage.":"Preserve the requested realism level and visual treatment. Use coherent lighting, material response, focus and motion blur appropriate to the chosen style.";
 const direction="RIG ADULT VIDEO-PRODUCTION DIRECTION: the supplied text is the controlling brief for a fictional adult cast. Preserve each adult character's identity, facial features, body design, styling, wardrobe or nudity as specified, scenario, intimacy, expression and requested interaction throughout the clip. Animate the exact described action and intensity; do not sanitise, replace, or add sexual or non-sexual actions. Maintain consistent character appearance and relationships from first frame to last."+String.fromCharCode(10);
 const motion="MOTION AND PERFORMANCE: use continuous, physically coherent movement that follows the described pose, action and timing; preserve body mechanics, contact, spatial relationships and scene geography. Keep expressions and gestures aligned with the requested performance. Apply camera movement, framing, pacing and motion blur only in ways that support the brief."+String.fromCharCode(10);
 const continuity="TEMPORAL CONTINUITY: stable identity, anatomy, wardrobe, props, lighting, background and camera geometry across frames; no flicker, morphing, identity drift, jitter, duplicated limbs, disappearing details, unintended cuts, transitions or scene changes. Do not invent new subjects, actions, props or locations.";
 return direction+source+String.fromCharCode(10)+String.fromCharCode(10)+style+String.fromCharCode(10)+motion+continuity;
}
function refreshEnhancedPrompts(){
 const imageOn=el("auto-enhance").checked;
 const videoOn=el("video-auto-enhance").checked;
 const imageText=el("prompt").value.trim();
 const videoText=el("video-prompt").value.trim();
 el("enhanced-prompt").value=imageOn?enhanceImagePrompt(imageText):imageText;
 el("video-enhanced-prompt").value=videoOn?enhanceVideoPrompt(videoText):videoText;
 el("enhance-state").textContent=imageOn?"RIG PRODUCTION DIRECTION ON":"ORIGINAL PROMPT ONLY";
 el("video-enhance-state").textContent=videoOn?"RIG VIDEO DIRECTION ON":"ORIGINAL PROMPT ONLY";
 el("enhanced-prompt-wrap").hidden=!imageText;
 el("video-enhanced-wrap").hidden=!videoText;
}
["prompt","video-prompt","auto-enhance","video-auto-enhance"].forEach(id=>el(id).addEventListener("input",refreshEnhancedPrompts));
function imagePromptForModel(){const raw=el("prompt").value.trim();return el("auto-enhance").checked?enhanceImagePrompt(raw):raw}
function videoPromptForModel(){const raw=el("video-prompt").value.trim();return el("video-auto-enhance").checked?enhanceVideoPrompt(raw):raw}
refreshEnhancedPrompts();

async function generate(){
 const prompt=imagePromptForModel();
 if(!prompt){setStatus("Enter a prompt first.");return}
 const button=el("generate");
 button.disabled=true;
 setStatus("Generating...");
 el("result").innerHTML="";
 try{
  const refs=await referencesPayload();
  if(refs.refs.length>12)throw new Error("Choose up to 12 additional reference images across all four categories.");
  const source=el("source-image").files[0];
  if(source&&source.size>20*1024*1024)throw new Error("Source image exceeds the 20 MB upload limit.");
  const body={prompt,...refs,source_image:source?await file64(source):null,source_image_name:source?source.name:null,denoise:Number(el("source-denoise").value)};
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
 refreshEnhancedPrompts();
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
   (index+1)+". "+new Date(row.created_at).toLocaleString()+String.fromCharCode(10)+row.prompt
  ).join(String.fromCharCode(10)+String.fromCharCode(10))||"No version history.";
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
function setVideoMode(){
 const mode=videoEl("video-mode").value;
 videoEl("v2v-fields").hidden=mode!=="v2v";
 videoEl("i2v-fields").hidden=mode!=="i2v";
 videoEl("make-video").textContent=mode==="v2v"?"Transform source video":"Generate from image";
 videoEl("video-status").textContent=mode==="v2v"?"Wan VACE will process the source video's full frame sequence in motion-preserving segments.":"Wan 2.2 image-to-video is ready.";
}
async function makeVideo(){
 const mode=videoEl("video-mode").value;
 const rawPrompt=videoEl("video-prompt").value.trim();
 const prompt=videoPromptForModel();
 const startFrame=videoEl("video-frame").files[0]||null;
 const imageRefs=Array.from(videoEl("video-references").files);
 const sourceVideo=videoEl("source-video").files[0]||null;
 const v2vReferences=Array.from(videoEl("v2v-reference-images").files);
 if(!prompt){videoEl("video-status").textContent="Enter a transformation prompt.";return}
 if(mode==="v2v"&&!sourceVideo){videoEl("video-status").textContent="Choose a source video to transform.";return}
 if(mode==="i2v"&&!startFrame){videoEl("video-status").textContent="Choose a starting frame image.";return}
 if(sourceVideo&&sourceVideo.size>100*1024*1024){videoEl("video-status").textContent="Source video exceeds the 100 MB upload limit.";return}
 if(v2vReferences.length>2){videoEl("video-status").textContent="Choose up to two VACE reference images.";return}
 if(v2vReferences.some(file=>file.size>20*1024*1024)){videoEl("video-status").textContent="Each VACE reference image must be 20 MB or smaller.";return}
 if(imageRefs.length+(startFrame?1:0)>12){videoEl("video-status").textContent="Choose up to 12 image inputs including the starting frame.";return}
 const button=videoEl("make-video");
 button.disabled=true;
 videoEl("video-status").textContent=mode==="v2v"?"Uploading the source clip and preparing Wan VACE 14B video-to-video...":"Uploading image references and preparing Wan 2.2...";
 videoEl("video-result").replaceChildren();
 try{
  let body={mode,prompt};
  if(mode==="v2v"){
   body.source_video=await file64(sourceVideo);
   body.source_video_name=sourceVideo.name;
   body.style_images=await Promise.all(v2vReferences.map(file64));
   body.style_image_names=v2vReferences.map(file=>file.name);
   body.strength=Number(videoEl("video-strength").value);
  }else{
   body.start_image=await file64(startFrame);
   body.start_frame_name=startFrame.name;
   body.start_references=[];
   for(const file of imageRefs)body.start_references.push(await file64(file));
   body.start_reference_names=imageRefs.map(file=>file.name);
  }
  const response=await fetch("/video",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify(body)
  });
  let data=await response.json();
  if(!response.ok||data.error)throw new Error(data.error||"Video generation failed");
  if(mode==="v2v"){
   if(!data.job)throw new Error("VACE did not return a pollable job ID");
   const jobId=data.job;
   for(;;){
    const statusResponse=await fetch("/video/jobs/"+encodeURIComponent(jobId));
    const status=await statusResponse.json();
    if(!statusResponse.ok)throw new Error(status.error||"Could not read VACE job status");
    const latest=(status.stages||[]).slice(-1)[0];
    videoEl("video-status").textContent="VACE job "+jobId+" · "+status.state+" · "+(status.stage||"queued")+(latest&&latest.detail?" · "+JSON.stringify(latest.detail):"");
    if(status.state==="failed")throw new Error(status.error||"VACE job failed");
    if(status.state==="done"){data=status.result;break;}
    await new Promise(resolve=>setTimeout(resolve,2500));
   }
  }
  const video=document.createElement("video");
  video.src=data.url+"?t="+Date.now();
  video.controls=true;
  video.playsInline=true;
  video.autoplay=true;
  video.style.width="100%";
  videoEl("video-result").append(video);
  videoEl("video-status").textContent=mode==="v2v"?"Wan VACE complete · "+data.width+"×"+data.height+" · "+data.frames+" frames · "+data.bytes+" bytes · "+data.references_conditioned+" references conditioned.":"Wan 2.2 image-to-video complete. Result saved to library.";
  await loadLibrary();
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
}
videoEl("video-mode").addEventListener("change",setVideoMode);
videoEl("video-frame").addEventListener("change",renderVideoInputs);
videoEl("video-references").addEventListener("change",renderVideoInputs);
videoEl("source-video").addEventListener("change",()=>{
 const file=videoEl("source-video").files[0];
 videoEl("source-video-preview").textContent=file?"SOURCE VIDEO · "+file.name+" · "+(file.size/1048576).toFixed(1)+" MB":"No source video selected.";
});
videoEl("v2v-reference-images").addEventListener("change",()=>{
 const preview=videoEl("v2v-reference-preview");preview.replaceChildren();
 const files=Array.from(videoEl("v2v-reference-images").files);
 files.forEach((file,index)=>{const card=document.createElement("div");card.className="ref";const img=document.createElement("img");img.src=URL.createObjectURL(file);img.alt=file.name;img.style.width="100%";img.style.height="100px";img.style.objectFit="cover";const caption=document.createElement("div");caption.className="small";caption.textContent="VACE REFERENCE "+(index+1)+" · "+file.name;card.append(img,caption);preview.append(card)});
});
videoEl("video-strength").addEventListener("input",()=>videoEl("video-strength-value").textContent=Number(videoEl("video-strength").value).toFixed(2));
videoEl("make-video").addEventListener("click",makeVideo);
setVideoMode();

</script>
"""

def build():
    import base64
    import urllib.request
    from fastapi import FastAPI, BackgroundTasks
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
        if len(payload.get("refs") or []) >= 2:
            return _compose(payload)
        refs = payload.get("refs") or []
        reference_metadata = payload.get("reference_metadata") or []
        if len(reference_metadata) != len(refs):
            reference_metadata = [{"role": "reference", "strength": 0.7} for _ in refs]
        if len(refs) > 12:
            return JSONResponse({"error": "Maximum 12 reference images"}, status_code=400)
        source_image = payload.get("source_image")
        if source_image and not isinstance(source_image, str):
            return JSONResponse({"error": "Invalid source image payload"}, status_code=400)
        if source_image:
            import io
            from PIL import Image, ImageOps
            try:
                source_raw = base64.b64decode(source_image.split(",")[-1], validate=True)
                with Image.open(io.BytesIO(source_raw)) as source:
                    source_rgb = ImageOps.exif_transpose(source).convert("RGB")
                dn = max(0.05, min(1.0, float(payload.get("denoise", 0.55))))
                prompt += "\n\nIMAGE-TO-IMAGE SOURCE: Preserve the key subject identity, composition and visual details of the supplied source image while applying the requested transformation."
                if not refs:
                    source_path = "/tmp/image-to-image-source.png"
                    source_rgb.save(source_path, format="PNG")
                    source_upload = comfy.upload(source_path, "image-to-image-source.png")
                    g["10"] = {"class_type": "LoadImage", "inputs": {"image": source_upload}}
                    g["12"] = {"class_type": "ImageScale", "inputs": {"image": ["10", 0], "upscale_method": "lanczos", "width": 832, "height": 1216, "crop": "center"}}
                    g["11"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["12", 0], "vae": ["9", 0]}}
                    lat = ["11", 0]
                else:
                    lat = None
            except Exception as exc:
                return JSONResponse({"error": "Could not read source image: " + str(exc)[:180]}, status_code=400)
        else:
            lat, dn = None, 1.0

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

            if source_image:
                images.insert(0, source_rgb)
                reference_metadata.insert(0, {"role": "source_image", "strength": 1.0, "filename": payload.get("source_image_name") or "source-image"})
                prompt += "\n\nADDITIONAL VISUAL REFERENCES: Use every role-labelled image on the reference board as visual guidance while retaining the source image as the base subject and composition."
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
            lat, dn = ["11", 0], (dn if source_image else 0.28)
        if lat is None:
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
        request = urllib.request.Request("http://127.0.0.1:8188/api/view?" + query)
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
                      "image_to_image": bool(source_image),
                      "source_image_name": payload.get("source_image_name"),
                      "reference_roles": reference_metadata},
            kind="image"
        )
        return {"id": record_id, "url": "/img/" + safe_name}


    def update_video_job(job_id, state=None, stage=None, detail=None, result=None, error=None):
        import datetime
        record = dict(jobs.get(job_id) or {"job": job_id, "kind": "v2v", "stages": []})
        if state:
            record["state"] = state
        if stage:
            record["stage"] = stage
            record.setdefault("stages", []).append({
                "stage": stage,
                "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "detail": detail or {}
            })
        if result is not None:
            record["result"] = result
        if error:
            record["error"] = error[:1200]
        jobs[job_id] = record
        return record

    def process_vace_job(job_id, payload):
        import base64, io, json, tempfile, uuid
        from pathlib import Path
        from PIL import Image, ImageOps, ImageDraw
        from rig import comfy, vace

        work_dir = tempfile.mkdtemp(prefix="rig-vace-request-")
        result = None
        try:
            source_bytes = base64.b64decode((payload.get("source_video") or "").split(",")[-1], validate=True)
            if not source_bytes or len(source_bytes) > 100 * 1024 * 1024:
                raise ValueError("Source video is empty or exceeds the 100 MB upload limit")
            update_video_job(job_id, state="running", stage="source_received", detail={
                "filename": payload.get("source_video_name") or "source-video",
                "bytes": len(source_bytes)
            })
            source_path = os.path.join(work_dir, "source-video.mp4")
            with open(source_path, "wb") as handle:
                handle.write(source_bytes)
            update_video_job(job_id, stage="source_saved", detail={
                "path": "source-video.mp4", "bytes": len(source_bytes),
                "next_step": "Decode source frames and upload each motion-preserving segment to ComfyUI LoadVideo.file"
            })

            reference_payloads = list(payload.get("style_images") or [])
            reference_names = list(payload.get("style_image_names") or [])
            if not reference_payloads and payload.get("style_image"):
                reference_payloads = [payload["style_image"]]
                reference_names = [payload.get("style_image_name") or "style-reference"]
            if len(reference_payloads) > 2:
                raise ValueError("Wan VACE accepts up to two style reference images")
            if len(reference_names) != len(reference_payloads):
                reference_names = ["reference-" + str(index + 1) for index in range(len(reference_payloads))]

            style_path = None
            if reference_payloads:
                reference_images = []
                for index, encoded in enumerate(reference_payloads):
                    raw = base64.b64decode(encoded.split(",")[-1], validate=True)
                    if not raw or len(raw) > 20 * 1024 * 1024:
                        raise ValueError("Reference image " + str(index + 1) + " is empty or exceeds 20 MB")
                    with Image.open(io.BytesIO(raw)) as source:
                        reference_images.append(ImageOps.exif_transpose(source).convert("RGB"))
                if len(reference_images) == 1:
                    style_path = os.path.join(work_dir, "style-reference.png")
                    reference_images[0].save(style_path, format="PNG")
                else:
                    board = Image.new("RGB", (832, 1216), (22, 20, 22))
                    draw = ImageDraw.Draw(board)
                    tile_width, tile_height = 416, 1216
                    for index, source in enumerate(reference_images):
                        fitted = ImageOps.contain(source, (tile_width - 24, tile_height - 64))
                        x = index * tile_width + (tile_width - fitted.width) // 2
                        y = 48 + (tile_height - 64 - fitted.height) // 2
                        board.paste(fitted, (x, y))
                        draw.text((index * tile_width + 14, 14), "REFERENCE " + str(index + 1), fill=(245, 220, 160))
                    style_path = os.path.join(work_dir, "style-reference-board.png")
                    board.save(style_path, format="PNG")
                update_video_job(job_id, stage="references_prepared", detail={
                    "count": len(reference_payloads), "filenames": reference_names,
                    "conditioning_image": "style-reference-board.png" if len(reference_payloads) == 2 else "style-reference.png",
                    "graph_input": "WanVaceToVideo.reference_image"
                })
            else:
                update_video_job(job_id, stage="source_only_mode", detail={
                    "references": 0, "reason": "No reference images supplied"
                })

            if not comfy.ready(timeout=180):
                raise RuntimeError("ComfyUI is not ready")
            nodes = comfy._get("/object_info")
            required_nodes = (
                "UNETLoader", "CLIPLoader", "VAELoader", "LoadVideo",
                "GetVideoComponents", "CLIPTextEncode", "WanVaceToVideo",
                "ModelSamplingSD3", "KSampler", "TrimVideoLatent",
                "VAEDecode", "CreateVideo", "SaveVideo"
            )
            absent = [name for name in required_nodes if name not in nodes]
            if absent:
                raise RuntimeError("Wan VACE nodes missing: " + ", ".join(absent))
            wan_inputs = nodes["WanVaceToVideo"].get("input", {})
            reference_supported = (
                "reference_image" in wan_inputs.get("required", {})
                or "reference_image" in wan_inputs.get("optional", {})
            )
            if style_path and not reference_supported:
                update_video_job(job_id, stage="references_unsupported", detail={
                    "count": len(reference_payloads),
                    "reason": "Installed WanVaceToVideo node has no reference_image input; continuing source-only"
                })
                style_path = None
            required_models = (vace.DIFFUSION_MODEL, vace.TEXT_ENCODER, vace.VAE_MODEL)
            missing = [name for name in required_models if not os.path.isfile(os.path.join(MOD, name))]
            if missing:
                raise RuntimeError("Wan VACE model files missing from /vol/models: " + ", ".join(missing))

            update_video_job(job_id, stage="vace_ready", detail={
                "workflow": "wan2.1_vace_14B_video_to_video",
                "source_video_input": "LoadVideo.file -> GetVideoComponents.video -> WanVaceToVideo.control_video",
                "reference_supported": reference_supported,
                "reference_count_conditioned": len(reference_payloads) if style_path else 0,
                "reference_input": "WanVaceToVideo.reference_image" if style_path else None,
                "models": list(required_models)
            })

            def progress(stage_name, detail):
                update_video_job(job_id, stage=stage_name, detail=detail)

            result = vace.generate_video(
                source_path=source_path,
                prompt=(payload.get("prompt") or "").strip(),
                comfy=comfy,
                reference_path=style_path,
                strength=payload.get("strength", 0.9),
                progress_callback=progress,
                reference_images_supported=reference_supported
            )
            safe_name = result["filename"]
            destination = os.path.join(OUTDIR, safe_name)
            shutil.copy2(result["path"], destination)
            vol.commit()
            settings = {
                key: value for key, value in result.items()
                if key not in {"path", "work_dir", "filename"}
            }
            refs = [{
                "role": "source_video",
                "filename": payload.get("source_video_name") or "source-video"
            }]
            refs.extend({"role": "style_reference", "filename": name} for name in reference_names if style_path)
            record_id = save_generation(
                prompt=payload["prompt"], filename=safe_name,
                refs=refs, settings=settings, kind="video"
            )
            result_payload = {
                "id": record_id,
                "url": "/img/" + safe_name,
                "kind": "video",
                "workflow": result["workflow"],
                "duration": result["duration"],
                "chunks": result["chunks"],
                "frames": result["frames"],
                "width": result["width"],
                "height": result["height"],
                "audio_preserved": result["audio_preserved"],
                "bytes": os.path.getsize(destination),
                "references_conditioned": len(reference_names) if style_path else 0
            }
            update_video_job(job_id, state="done", stage="output_saved", detail={
                "filename": safe_name, "bytes": result_payload["bytes"],
                "width": result_payload["width"], "height": result_payload["height"]
            }, result=result_payload)
        except Exception as error:
            update_video_job(job_id, state="failed", stage="failed", error=str(error))
        finally:
            if result and result.get("work_dir"):
                shutil.rmtree(result["work_dir"], ignore_errors=True)
            shutil.rmtree(work_dir, ignore_errors=True)

    @w.post("/video")
    async def generate_video(payload: dict, background_tasks: BackgroundTasks):
        import base64, json, tempfile, uuid, urllib.parse, urllib.request
        from pathlib import Path
        from fastapi.responses import JSONResponse
        from rig import comfy

        mode = (payload.get("mode") or ("v2v" if payload.get("source_video") else "i2v")).lower()
        prompt = (payload.get("prompt") or "").strip()
        if not prompt:
            return JSONResponse({"error": "A transformation prompt is required"}, status_code=400)

        if mode == "v2v":
            source_encoded = payload.get("source_video") or ""
            if not source_encoded:
                return JSONResponse({"error": "Choose a source video to transform"}, status_code=400)
            try:
                source_bytes = base64.b64decode(source_encoded.split(",")[-1], validate=True)
            except Exception:
                return JSONResponse({"error": "Source video is not valid base64"}, status_code=400)
            if not source_bytes:
                return JSONResponse({"error": "Source video is empty"}, status_code=400)
            if len(source_bytes) > 100 * 1024 * 1024:
                return JSONResponse({"error": "Source video exceeds the 100 MB upload limit"}, status_code=413)
            references = list(payload.get("style_images") or [])
            names = list(payload.get("style_image_names") or [])
            if not references and payload.get("style_image"):
                references = [payload["style_image"]]
                names = [payload.get("style_image_name") or "style-reference"]
            if len(references) > 2:
                return JSONResponse({"error": "Wan VACE accepts up to two reference images"}, status_code=400)
            for index, encoded in enumerate(references):
                try:
                    raw = base64.b64decode(encoded.split(",")[-1], validate=True)
                except Exception:
                    return JSONResponse({"error": "Reference image " + str(index + 1) + " is not valid base64"}, status_code=400)
                if not raw or len(raw) > 20 * 1024 * 1024:
                    return JSONResponse({"error": "Reference image " + str(index + 1) + " is empty or exceeds 20 MB"}, status_code=413)
            if len(names) != len(references):
                names = ["reference-" + str(index + 1) for index in range(len(references))]
            job_id = "vace-" + uuid.uuid4().hex[:12]
            jobs[job_id] = {
                "job": job_id, "state": "queued", "kind": "v2v", "stage": "queued",
                "stages": [{"stage": "queued", "detail": {
                    "source_video": payload.get("source_video_name") or "source-video",
                    "source_bytes": len(source_bytes), "reference_images": names
                }}]
            }
            background_tasks.add_task(process_vace_job, job_id, {
                "source_video": source_encoded,
                "source_video_name": payload.get("source_video_name") or "source-video",
                "style_images": references,
                "style_image_names": names,
                "prompt": prompt,
                "strength": payload.get("strength", 0.9)
            })
            return JSONResponse({"job": job_id, "state": "queued", "status_url": "/video/jobs/" + job_id}, status_code=202)

        if mode != "i2v":
            return JSONResponse({"error": "mode must be v2v or i2v"}, status_code=400)
        if not comfy.ready(timeout=180):
            return JSONResponse({"error": "ComfyUI is not ready"}, status_code=503)
        try:
            nodes = comfy._get("/object_info")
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
            needed = ("LoadImage", "UNETLoader", "CLIPLoader", "VAELoader", "WanImageToVideo", "KSampler", "VAEDecode", "VHS_VideoCombine")
            absent = [name for name in needed if name not in nodes]
            if absent:
                return JSONResponse({"error": "Required ComfyUI image-to-video nodes missing: " + ", ".join(absent)}, status_code=503)

            encoded = payload.get("start_image") or ""
            extra_references = payload.get("start_references") or []
            if not encoded:
                return JSONResponse({"error": "Choose a starting frame image"}, status_code=400)
            if len(extra_references) + 1 > 12:
                return JSONResponse({"error": "Maximum 12 image inputs including the starting frame"}, status_code=400)
            from PIL import Image, ImageOps, ImageDraw
            import io
            frames = []
            for item in [encoded, *extra_references]:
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
            uploaded = comfy.upload("/tmp/rig-video-start.png", "rig-video-start-" + uuid.uuid4().hex + ".png")
            workflow_path = Path(__file__).resolve().parent / "rig" / "workflows" / "wan_i2v.json"
            with workflow_path.open("r", encoding="utf-8") as handle:
                workflow = json.load(handle)
            workflow["1"]["inputs"]["image"] = uploaded
            workflow["5"]["inputs"]["text"] = prompt
            workflow["6"]["inputs"]["text"] = "static, warped, morphing, flicker, jitter, low quality"
            workflow["8"]["inputs"]["seed"] = random.randint(1, 2**31 - 1)
            media = comfy.run_media(workflow, timeout=3000)
            videos = [item for item in media if item.get("media_type") == "video"]
            if not videos:
                return JSONResponse({"error": "Wan 2.2 workflow returned no video output"}, status_code=500)
            output = videos[0]
            query = urllib.parse.urlencode({
                "filename": output["filename"],
                "subfolder": output.get("subfolder", ""),
                "type": output.get("type", "output")
            })
            request = urllib.request.Request("http://127.0.0.1:8188/api/view?" + query)
            with urllib.request.urlopen(request, timeout=180) as response:
                video_data = response.read()
            safe_name = "rig-i2v-" + uuid.uuid4().hex + ".mp4"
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
                refs=[{"role": "start_frame", "filename": payload.get("start_frame_name", "")}] + [
                    {"role": "image_reference", "filename": name}
                    for name in (payload.get("start_reference_names") or [])
                ],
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
            return JSONResponse({"id": record_id, "url": "/img/" + safe_name, "kind": "video", "bytes": len(video_data)})
        except Exception as error:
            if "work_dir" in locals():
                shutil.rmtree(work_dir, ignore_errors=True)
            return JSONResponse({"error": "Video generation error: " + str(error)[:700]}, status_code=500)

    @w.get("/video/jobs/{job_id}")
    def video_job_status(job_id: str):
        record = jobs.get(job_id)
        if not record or record.get("kind") != "v2v":
            return JSONResponse({"error": "Video job not found"}, status_code=404)
        return record



QNODE_CANDIDATES = ("TextEncodeQwenImageEditPlus", "TextEncodeQwenImageEdit")


def _qwen_graph(prompt, img1, img2, seed, w=1024, h=1280):
    from rig import comfy
    nodes = comfy._get("/object_info")
    enc = next((n for n in QNODE_CANDIDATES if n in nodes), None)
    if not enc:
        raise RuntimeError("no qwen edit node; have: " +
                           ",".join(k for k in nodes if "Qwen" in k)[:300])
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_edit_2509_fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "vae/qwen_image_vae.safetensors"}},
        "4": {"class_type": "LoadImage", "inputs": {"image": img1}},
        "5": {"class_type": "LoadImage", "inputs": {"image": img2}},
        "6": {"class_type": "ImageScale", "inputs": {"image": ["4", 0], "upscale_method": "lanczos", "width": w, "height": h, "crop": "disabled"}},
        "7": {"class_type": "ImageScale", "inputs": {"image": ["5", 0], "upscale_method": "lanczos", "width": w, "height": h, "crop": "disabled"}},
        "9": {"class_type": enc, "inputs": {"clip": ["2", 0], "vae": ["3", 0], "prompt": prompt, "image1": ["6", 0], "image2": ["7", 0]}},
        "12": {"class_type": enc, "inputs": {"clip": ["2", 0], "vae": ["3", 0], "prompt": NEG, "image1": ["6", 0], "image2": ["7", 0]}},
        "10": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
    }
    if "ModelSamplingAuraFlow" in nodes:
        g["8"] = {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.1}}
        model = ["8", 0]
    else:
        model = ["1", 0]
    g["11"] = {"class_type": "KSampler", "inputs": {"model": model, "positive": ["9", 0], "negative": ["12", 0],
              "latent_image": ["10", 0], "seed": seed, "steps": 20, "cfg": 3.0,
              "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}}
    g["13"] = {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}}
    g["14"] = {"class_type": "SaveImage", "inputs": {"images": ["13", 0], "filename_prefix": "q"}}
    return g


def _compose(payload):
    import base64 as _b
    from rig import comfy
    refs = payload.get("refs") or []
    names = []
    for i, r in enumerate(refs[:2]):
        path = "/tmp/c%d.png" % i
        open(path, "wb").write(_b.b64decode(r.split(",")[-1]))
        names.append(comfy.upload(path, "c%d.png" % i))
    prompt = (payload.get("prompt") or "").strip()
    g = _qwen_graph(prompt, names[0], names[1], random.randint(1, 10**9))
    try:
        files = comfy.run(g, timeout=600)
    except Exception as e:
        return JSONResponse({"error": str(e)[:220]}, status_code=500)
    if not files:
        return JSONResponse({"error": "no output"}, status_code=500)
    return {"url": "/img/" + files[0]["filename"]}


    return w

@app.function(image=image, volumes={VOL: vol}, gpu="A100-80GB", timeout=7200,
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

