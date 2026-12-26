import os, json, base64, uuid, time, queue, threading, modal
from typing import List
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rig.app import app, jobs, image, vol, VOL, GPU


web = FastAPI()

@web.get("/health")
def health():
    return {"ok": True}

@web.get("/build")
def build_info():
    return {"service": "rig-api", "build": "character-generation-20261226-01"}

from rig.character_api import router as character_router
# The API owns GET /health. Filter any stale/duplicate router registration
# before mounting so it cannot shadow the canonical health response.
character_router.routes[:] = [
    route for route in character_router.routes
    if getattr(route, "path", None) != "/health"
]
web.include_router(character_router)
web.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@web.middleware("http")
async def logreq(request, call_next):
    print("REQ", request.method, request.url.path,
          request.headers.get("content-length"),
          request.headers.get("user-agent", "")[:70])
    return await call_next(request)

API = "https://rhys505095--rig-api.us-east.modal.run"
RATIOS = {"1:1": (1024, 1024), "4:5": (896, 1152), "5:4": (1152, 896),
          "2:3": (832, 1216), "3:2": (1216, 832), "9:16": (768, 1344), "16:9": (1344, 768)}
SESS = f"{VOL}/sessions"

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0a0a0a">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>LOCAL MCP SERVER</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%230a0a0a'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%23ff8a00'/%3E%3C/svg%3E">
<style>
:root{--or:#ff8a00;--gd:#d8b46a;--ln:#232323;--mut:#6d6d6d}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{height:100%}
body{margin:0;background:#0a0a0a;color:#ededed;font:15px/1.55 -apple-system,system-ui,sans-serif;
background-image:radial-gradient(ellipse at 50% -10%,#1b1206 0%,#0a0a0a 58%);overflow:hidden}
body::after{content:"";position:fixed;inset:0;pointer-events:none;opacity:.05;z-index:1;
background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><filter id='n'><feTurbulence baseFrequency='0.85' numOctaves='3'/></filter><rect width='140' height='140' filter='url(%23n)'/></svg>")}
#app{display:grid;grid-template-columns:1fr;grid-template-rows:auto 1fr auto auto;height:100dvh;position:relative;z-index:2}
header{display:flex;align-items:center;gap:14px;padding:13px 16px;border-bottom:1px solid var(--ln);
background:#0b0b0bcc;backdrop-filter:blur(10px)}
#mark{display:flex;flex-direction:column;gap:3px;flex:1;min-width:0}
#mark b{font-size:13px;letter-spacing:.3em;font-weight:800;text-transform:uppercase;
background:linear-gradient(180deg,#fff,#8f8f8f);-webkit-background-clip:text;background-clip:text;color:transparent}
#mark i{font:8px/1 ui-monospace,monospace;letter-spacing:.4em;text-transform:uppercase;color:var(--or);font-style:normal}
#state{font:9px/1 ui-monospace,monospace;letter-spacing:.24em;text-transform:uppercase;color:var(--mut);
border:1px solid var(--ln);padding:7px 9px;white-space:nowrap}
#rail{display:flex;gap:6px;overflow-x:auto;padding:9px 16px;border-bottom:1px solid var(--ln);background:#080808}
#rail img{width:46px;height:46px;object-fit:cover;border:1px solid var(--ln);flex:0 0 auto}
#thread{overflow-y:auto;padding:22px 16px 8px;display:flex;flex-direction:column;gap:18px}
#empty{display:flex;flex-direction:column;align-items:center;gap:18px;margin:auto;text-align:center;padding:20px}
#empty h2{margin:0;font:600 13px/1.6 ui-monospace,monospace;letter-spacing:.3em;text-transform:uppercase;color:#8a8a8a}
#empty p{margin:0;max-width:340px;color:#5c5c5c;font-size:13px}
#chips{display:flex;gap:7px;flex-wrap:wrap;justify-content:center}
#chips button{background:#121212;border:1px solid var(--ln);color:#9a9a9a;font:10px/1 ui-monospace,monospace;
letter-spacing:.18em;text-transform:uppercase;padding:9px 11px;cursor:pointer}
.msg{max-width:min(94%,620px);display:flex;flex-direction:column;gap:8px}
.msg.me{align-self:flex-end;align-items:flex-end}
.msg .txt{padding:11px 14px;border:1px solid var(--ln);background:#121212;font-size:14px;white-space:pre-wrap}
.msg.me .txt{background:#1a1206;border-color:#3a2a10}
.msg img{max-width:100%;border:1px solid var(--gd);display:block;background:#111}
.meta{font:9px/1.7 ui-monospace,monospace;letter-spacing:.2em;text-transform:uppercase;color:var(--mut)}
.thumbs{display:flex;gap:6px;flex-wrap:wrap}
.thumbs img{width:60px;height:60px;object-fit:cover;border:1px solid var(--ln)}
form{display:flex;gap:8px;padding:12px 16px;padding-bottom:calc(12px + env(safe-area-inset-bottom));
border-top:1px solid var(--ln);background:#0b0b0b;align-items:flex-end;position:relative}
#files{display:flex;gap:6px;position:absolute;bottom:100%;left:16px;padding:9px;flex-wrap:wrap;
background:#0d0d0d;border:1px solid var(--ln);border-bottom:0}
#files:empty{display:none}
#files img{width:52px;height:52px;object-fit:cover;border:1px solid var(--gd);cursor:pointer}
textarea{flex:1;resize:none;height:48px;padding:14px;background:#111;color:#eee;
border:1px solid var(--ln);font:14px/1.45 inherit;outline:0}
textarea:focus{border-color:var(--or)}
button{border:0;cursor:pointer;font:600 11px/1 ui-monospace,monospace;letter-spacing:.3em;
text-transform:uppercase;padding:16px 20px;color:#120a00;background:linear-gradient(180deg,#ffa733,var(--or))}
button:disabled{opacity:.32;cursor:default}
button.ghost{background:#141414;color:#c4c4c4;border:1px solid var(--ln);padding:16px 15px;font-size:16px;letter-spacing:0}
#err{color:#d96b5a;font:10px/1.4 ui-monospace,monospace;letter-spacing:.15em;text-transform:uppercase;
padding:0 16px 8px;min-height:12px}
#drop{position:fixed;inset:0;background:#000000cc;border:2px dashed var(--or);z-index:9;
display:none;align-items:center;justify-content:center;font:12px/1 ui-monospace,monospace;
letter-spacing:.4em;text-transform:uppercase;color:var(--or)}
#drop.on{display:flex}
@media(min-width:900px){
 #app{grid-template-columns:212px 1fr;grid-template-rows:auto 1fr auto auto}
 header{grid-column:1/3}
 #rail{grid-row:2/5;grid-column:1;flex-direction:column;overflow-y:auto;overflow-x:hidden;
  border-right:1px solid var(--ln);border-bottom:0;padding:12px}
 #rail img{width:100%;height:auto;aspect-ratio:1}
 #thread,form,#err{grid-column:2}
}
</style></head><body>
<div id="drop">drop to attach</div>
<div id="app">
<header><div id="mark"><b>Local MCP</b><i>server v6</i></div><div id="state">idle</div></header>
<div id="rail"></div>
<div id="thread">
  <div id="empty">
    <h2>attach, then instruct</h2>
    <p>Two images and the word swap gets you a face swap. One image plus a sentence gets it edited. It grades its own output.</p>
    <div id="chips">
      <button>swap her face onto this</button>
      <button>remove the bra</button>
      <button>warmer light, 35mm</button>
      <button>sharper, upscale</button>
    </div>
  </div>
</div>
<div id="err"></div>
<form id="f">
  <div id="files"></div>
  <button type="button" class="ghost" id="add">+</button>
  <input type="file" id="fi" accept="image/*" multiple hidden>
  <textarea id="t" placeholder="say what you want"></textarea>
  <button id="go">send</button>
</form>
</div>
<script>
const A="";
const T=document.getElementById('thread'),F=document.getElementById('f'),FI=document.getElementById('fi'),
FL=document.getElementById('files'),AD=document.getElementById('add'),TA=document.getElementById('t'),
GO=document.getElementById('go'),ER=document.getElementById('err'),ST=document.getElementById('state'),
RAIL=document.getElementById('rail'),EMPTY=document.getElementById('empty'),DROP=document.getElementById('drop');
let picked=[],hist=[],sid=localStorage.getItem('sid');
if(!sid){sid=crypto.randomUUID().slice(0,8);localStorage.setItem('sid',sid);}
AD.onclick=()=>FI.click();
FI.onchange=()=>{add(FI.files);FI.value='';};
async function shrink(file){
 const bmp=await createImageBitmap(file);
 const m=Math.max(bmp.width,bmp.height),sc=Math.min(1,1600/m);
 const c=document.createElement('canvas');
 c.width=Math.round(bmp.width*sc);c.height=Math.round(bmp.height*sc);
 c.getContext('2d').drawImage(bmp,0,0,c.width,c.height);
 const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',0.9));
 return new File([blob],'img.jpg',{type:'image/jpeg'});
}
async function add(list){for(const x of list){if(x.type.startsWith('image/'))picked.push(await shrink(x));}draw();}
function draw(){FL.innerHTML='';picked.forEach((x,i)=>{const m=document.createElement('img');
 m.src=URL.createObjectURL(x);m.onclick=()=>{picked.splice(i,1);draw();};FL.appendChild(m);});
 GO.disabled=!picked.length&&!TA.value.trim();}
TA.oninput=draw;
document.querySelectorAll('#chips button').forEach(b=>b.onclick=()=>{TA.value=b.textContent;draw();TA.focus();});
window.addEventListener('dragover',e=>{e.preventDefault();DROP.classList.add('on');});
window.addEventListener('dragleave',e=>{if(!e.relatedTarget)DROP.classList.remove('on');});
window.addEventListener('drop',e=>{e.preventDefault();DROP.classList.remove('on');add(e.dataTransfer.files);});
window.addEventListener('paste',e=>{const f=[...e.clipboardData.files];if(f.length){add(f);e.preventDefault();}});
function bub(txt,cls){const d=document.createElement('div');d.className='msg '+cls;
 if(txt){const p=document.createElement('div');p.className='txt';p.textContent=txt;d.appendChild(p);}
 T.appendChild(d);T.scrollTop=T.scrollHeight;return d;}
async function rail(){
 try{const r=await fetch(A+'/sessions/'+sid);if(!r.ok)return;const j=await r.json();
  if(!j.files.length)return;RAIL.innerHTML='';
  for(const n of j.files.slice().reverse()){const im=document.createElement('img');
   im.src=A+'/sessions/'+sid+'/'+n;RAIL.appendChild(im);}
 }catch(e){}
}
rail();
F.onsubmit=async e=>{
 e.preventDefault();const txt=TA.value.trim();if(!picked.length&&!txt)return;
 if(EMPTY.parentNode)EMPTY.remove();
 const me=bub(txt,'me');
 if(picked.length){const tb=document.createElement('div');tb.className='thumbs';
  picked.forEach(x=>{const m=document.createElement('img');m.src=URL.createObjectURL(x);tb.appendChild(m);});
  me.appendChild(tb);}
 const swapMode=picked.length>=2;
 const fd=new FormData();fd.append('text',txt);fd.append('hist',JSON.stringify(hist.slice(-8)));fd.append('sid',sid);
 picked.forEach(x=>fd.append('images',x));
 const shot=picked.slice();picked=[];TA.value='';draw();ER.textContent='';ST.textContent='working';
 const out=bub('','');const mm=document.createElement('div');mm.className='meta';mm.textContent='working';out.appendChild(mm);
 try{
  if(swapMode){
   const sb=new FormData();sb.append('face',shot[0]);sb.append('target',shot[1]);
   const r=await fetch(A+'/swap',{method:'POST',body:sb});
   if(!r.ok)throw new Error('swap '+r.status);
   mm.textContent='swap';
   const im=document.createElement('img');im.src=URL.createObjectURL(await r.blob());out.appendChild(im);
   hist.push({role:'user',text:txt},{role:'assistant',text:'swapped'});
  }else{
   const r=await fetch(A+'/stream',{method:'POST',body:fd});
   if(!r.ok)throw new Error('stream '+r.status);
   const rd=r.body.getReader(),dec=new TextDecoder();let buf='';
   while(true){const {value,done}=await rd.read();if(done)break;
    buf+=dec.decode(value,{stream:true});
    const parts=buf.split('\\n\\n');buf=parts.pop();
    for(const part of parts){
     const ev=(part.match(/event: (.*)/)||[])[1],dm=(part.match(/data: (.*)/s)||[])[1];
     if(!ev||!dm)continue;const d=JSON.parse(dm);
     if(ev==='status')mm.textContent=d.step;
     if(ev==='branch'){const m=document.createElement('img');m.src=d.image;out.appendChild(m);}
     if(ev==='final'){
      const bits=[];
      if(d.ops&&d.ops.length)bits.push(d.ops.join(' / '));
      if(d.sim&&d.sim.length)bits.push('sim '+d.sim.join('/'));
      if(d.score&&d.score.length)bits.push('score '+d.score.join('/'));
      mm.textContent=bits.join('   ')||'done';
      if(d.image){const m=document.createElement('img');m.src=d.image;out.appendChild(m);}
      hist.push({role:'user',text:txt},{role:'assistant',text:d.reply||''});
     }}}
  }
  ST.textContent='idle';rail();
 }catch(x){ER.textContent=x.message;mm.textContent='failed';ST.textContent='error';}
 T.scrollTop=T.scrollHeight;
};
</script></body></html>"""

class Spec(BaseModel):
    kind: str = "stills"
    card: str = "/vol/ref/card.json"
    base: str = "lustify"
    beats: int = 6
    seed: int = 1
    w: int = 1024
    h: int = 1024
    aspect_ratio: str = "1:1"
    face: str | None = None
    swap_weight: float = 0.92

@app.function(image=image, gpu=GPU["swap"], volumes={VOL: vol}, timeout=900, scaledown_window=900)
def swap_once(face: bytes, target: bytes, weight: float) -> bytes:
    from rig.face import swap
    open("/tmp/a_face", "wb").write(face)
    open("/tmp/a_tgt", "wb").write(target)
    swap.still("/tmp/a_face", "/tmp/a_tgt", "/tmp/a_out.jpg", weight=weight)
    return open("/tmp/a_out.jpg", "rb").read()

@web.get("/", response_class=HTMLResponse)
@web.get("/chat", response_class=HTMLResponse)
def page():
    return HTMLResponse(PAGE, headers={"cache-control": "no-store, must-revalidate"})

def sse(ev, data):
    return "event: " + ev + "\ndata: " + json.dumps(data) + "\n\n"

@web.post("/stream")
async def stream(text: str = Form(""), hist: str = Form("[]"), sid: str = Form(""),
                 images: List[UploadFile] = File(default=[]), base: str = Form("lustify"),
                 seed: int = Form(1)):
    blobs = [await i.read() for i in images if i.filename]
    if not blobs:
        raise HTTPException(400, "attach an image")
    try:
        h = json.loads(hist)
    except Exception:
        h = []

    def gen():
        low = text.lower()
        if len(blobs) >= 2 and any(w in low for w in ("swap", "her face", "likeness", "put her on")):
            yield sse("status", {"step": "swapping"})
            try:
                out = swap_once.remote(blobs[0], blobs[1], 0.92)
                yield sse("final", {"reply": "swapped.", "ops": ["swap"], "sim": [], "score": [],
                                    "image": "data:image/jpeg;base64," + base64.b64encode(out).decode()})
            except Exception as ex:
                yield sse("final", {"reply": "swap failed: " + str(ex)[:200], "ops": [], "image": None})
            return
        yield sse("status", {"step": "planning"})
        q = queue.Queue()

        def work():
            try:
                from rig import agent
                for item in agent.run(text, blobs, h, base=base, seed=seed):
                    q.put(item)
            except Exception as ex:
                q.put({"event": "err", "data": {"message": str(ex)[:300]}})
            finally:
                q.put(None)

        threading.Thread(target=work, daemon=True).start()
        last = None
        t0 = time.time()
        while True:
            item = q.get()
            if item is None:
                break
            if item["event"] == "err":
                yield sse("final", {"reply": item["data"]["message"], "ops": [], "image": None})
                break
            if item["event"] == "final":
                last = item["data"]
                yield sse("final", last)
                break
            yield sse(item["event"], item["data"])
            if time.time() - t0 > 300:
                break
        if last is None:
            yield sse("final", {"reply": "planner too slow, nothing done.", "ops": [], "image": None})

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"cache-control": "no-cache", "x-accel-buffering": "no"})

@web.get("/sessions")
def sessions():
    if not os.path.isdir(SESS):
        return {"sessions": []}
    return {"sessions": sorted(os.listdir(SESS))[-30:]}

@web.get("/sessions/{sid}")
def session_files(sid: str):
    d = os.path.join(SESS, sid)
    if not os.path.isdir(d):
        raise HTTPException(404, "no session")
    return {"files": sorted(os.listdir(d))[-40:]}

@web.get("/sessions/{sid}/{name}")
def session_file(sid: str, name: str):
    p = os.path.join(SESS, sid, name)
    if not os.path.exists(p):
        raise HTTPException(404, "no file")
    return Response(open(p, "rb").read(), media_type="image/png")

@web.post("/swap")
async def do_swap(face: UploadFile = File(...), target: UploadFile = File(...),
                  weight: float = Form(0.92)):
    return Response(content=swap_once.remote(await face.read(), await target.read(),
                                             max(0.3, min(1.0, weight))), media_type="image/jpeg")

@web.post("/faces")
async def upload_face(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "f.jpg")[1].lower() or ".jpg"
    os.makedirs("/vol/ref", exist_ok=True)
    path = "/vol/ref/" + uuid.uuid4().hex[:10] + ext
    with open(path, "wb") as f:
        f.write(await file.read())
    try:
        vol.commit()
    except Exception:
        pass
    return {"face": path}

@web.post("/jobs")
def submit(spec: Spec):
    if spec.kind not in ("stills", "video"):
        raise HTTPException(400, "bad kind")
    if spec.face and not os.path.exists(spec.face):
        raise HTTPException(400, "face not found")
    if spec.aspect_ratio in RATIOS:
        spec.w, spec.h = RATIOS[spec.aspect_ratio]
    jid = uuid.uuid4().hex[:12]
    jobs[jid] = {"state": "queued", "stages": []}
    from rig.pipeline import run_job
    run_job.spawn(jid, spec.model_dump())
    return {"job": jid}

@web.get("/jobs/{jid}")
def status(jid: str):
    rec = jobs.get(jid)
    if not rec:
        raise HTTPException(404, "no job")
    return rec

@app.function(image=image, volumes={VOL: vol}, timeout=3600, scaledown_window=900)
@modal.asgi_app()
def api():
    _deployment_revision = "rig-api-volume-refresh-20261226-04"
    return web


# Register the Studio web server in the same Modal App deployment as the API.
# studio.py keeps its ComfyUI/Pillow/model imports inside request or startup paths.
import studio as _studio_entrypoint
