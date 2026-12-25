from pathlib import Path
import re

p = Path("studio.py")
s = p.read_text()

page = r"""PAGE = """ + '"""' + r"""<!doctype html>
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
.ref img{width:100%;height:105px;object-fit:cover;margin-top:8px}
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
<div class="rule"></div>

<label>Prompt</label>
<textarea id="prompt" placeholder="Describe the image you want to create"></textarea>

<label>Reference images</label>
<div class="grid">
 <div class="ref">
  <label>Face / identity</label>
  <div class="pick" onclick="pick('face')">Choose face image</div>
  <input id="face" type="file" accept="image/*">
  <img id="preview-face" hidden>
  <label>Strength <span id="v-face">0.95</span></label>
  <input id="strength-face" type="range" min="0" max="1" step=".05" value=".95">
 </div>
 <div class="ref">
  <label>Pose</label>
  <div class="pick" onclick="pick('pose')">Choose pose image</div>
  <input id="pose" type="file" accept="image/*">
  <img id="preview-pose" hidden>
  <label>Strength <span id="v-pose">0.70</span></label>
  <input id="strength-pose" type="range" min="0" max="1" step=".05" value=".70">
 </div>
 <div class="ref">
  <label>Clothing</label>
  <div class="pick" onclick="pick('clothing')">Choose clothing image</div>
  <input id="clothing" type="file" accept="image/*">
  <img id="preview-clothing" hidden>
  <label>Strength <span id="v-clothing">0.70</span></label>
  <input id="strength-clothing" type="range" min="0" max="1" step=".05" value=".70">
 </div>
 <div class="ref">
  <label>Scene / background</label>
  <div class="pick" onclick="pick('scene')">Choose scene image</div>
  <input id="scene" type="file" accept="image/*">
  <img id="preview-scene" hidden>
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

<script>
const el=id=>document.getElementById(id);
const roles=["face","pose","clothing","scene"];
let selectedParent=null;
let library=[];

function pick(role){el(role).click()}
function clearRefs(){
 roles.forEach(role=>{
  el(role).value="";
  el("preview-"+role).hidden=true;
  el("preview-"+role).removeAttribute("src");
 });
}
roles.forEach(role=>{
 el(role).addEventListener("change",()=>{
  const file=el(role).files[0];
  const img=el("preview-"+role);
  if(!file){img.hidden=true;return}
  img.src=URL.createObjectURL(file);
  img.hidden=false;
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
  const file=el(role).files[0];
  if(!file)continue;
  refs.push(await file64(file));
  metadata.push({role,filename:file.name,strength:Number(el("strength-"+role).value)});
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
   const img=document.createElement("img");
   img.src=item.url;
   img.alt=item.prompt||"Generation";
   img.loading="lazy";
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
   img.addEventListener("pointerdown",start);
   img.addEventListener("pointerup",stop);
   img.addEventListener("pointerleave",stop);
   img.addEventListener("pointercancel",stop);
   img.addEventListener("click",()=>{
    if(longPressed)return;
    selectGeneration(item);
   });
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
</script>
""" + '"""'

pattern = r'PAGE = """.*?"""\n\ndef build\(\):'
updated, count = re.subn(pattern, page + "\n\ndef build():", s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("STOP: could not locate the existing PAGE block; studio.py unchanged")

updated = updated.replace(
    'refs = payload.get("refs") or []',
    'refs = payload.get("refs") or []\n'
    '        reference_metadata = payload.get("reference_metadata") or []\n'
    '        if len(reference_metadata) != len(refs):\n'
    '            reference_metadata = [{"role": "reference", "strength": 0.7} for _ in refs]'
)
updated = updated.replace(
    'refs=payload.get("reference_metadata", []),',
    'refs=reference_metadata,'
)
updated = updated.replace(
    'settings={"seed": seed, "steps": 28, "cfg": 4.0,\n'
    '                      "denoise": dn, "width": 832, "height": 1216},',
    'settings={"seed": seed, "steps": 28, "cfg": 4.0,\n'
    '                      "denoise": dn, "width": 832, "height": 1216,\n'
    '                      "reference_roles": reference_metadata},'
)
if updated == s:
    raise SystemExit("STOP: no changes produced")
p.write_text(updated)
print("Studio UI and reference metadata updated.")
print("Before:", len(s.encode()), "bytes")
print("After: ", len(updated.encode()), "bytes")
