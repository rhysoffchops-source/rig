from pathlib import Path
import re

studio = Path("studio.py")
s = studio.read_text()

video_html = """
<div class="section" id="video-generator">
 <div class="sectionhead"><h2>Image to video</h2></div>
 <div class="small">Wan 2.2 image-to-video. Upload a starting frame and describe the motion.</div>
 <label>Starting frame</label>
 <input id="video-frame" type="file" accept="image/*">
 <label>Motion prompt</label>
 <textarea id="video-prompt" placeholder="Describe subject movement, camera movement, atmosphere and changes throughout the clip."></textarea>
 <div class="row"><button id="make-video">Generate video</button></div>
 <div id="video-status" class="small"></div>
 <div id="video-result"></div>
</div>
"""

page_match = re.search(r'PAGE = """(.*?)"""\n\ndef build\(\):', s, re.S)
if not page_match:
    raise SystemExit("ERROR: Could not locate PAGE in studio.py")

page = page_match.group(1)

if 'id="video-generator"' not in page:
    if "<script>" not in page:
        raise SystemExit("ERROR: PAGE script marker missing")
    page = page.replace("<script>", video_html + "\n<script>", 1)

video_js = r"""
const videoEl=id=>document.getElementById(id);
async function makeVideo(){
 const frame=videoEl("video-frame").files[0];
 const prompt=videoEl("video-prompt").value.trim();
 if(!frame){videoEl("video-status").textContent="Choose a starting image.";return}
 if(!prompt){videoEl("video-status").textContent="Enter a motion prompt.";return}
 const button=videoEl("make-video");
 button.disabled=true;
 videoEl("video-status").textContent="Preparing Wan 2.2 generation...";
 videoEl("video-result").innerHTML="";
 try{
  const start_image=typeof file64==="function"
   ?await file64(frame):await b64(frame);
  const response=await fetch("/video",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({prompt,start_image})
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
videoEl("make-video").addEventListener("click",makeVideo);
"""

if "async function makeVideo()" not in page:
    if "</script>" not in page:
        raise SystemExit("ERROR: PAGE closing script marker missing")
    page = page.replace("</script>", video_js + "\n</script>", 1)

s = s[:page_match.start(1)] + page + s[page_match.end(1):]

# Display videos as playable controls in the generation gallery.
old = '''   const img=document.createElement("img");
   img.src=item.url;
   img.alt=item.prompt||"Generation";
   img.loading="lazy";
   let pressTimer=null;'''
new = '''   const img=document.createElement(item.kind==="video"?"video":"img");
   img.src=item.url;
   img.alt=item.prompt||"Generation";
   img.loading="lazy";
   if(item.kind==="video"){img.controls=true;img.playsInline=true}
   let pressTimer=null;'''
if old in s:
    s = s.replace(old, new, 1)

old_events = '''   img.addEventListener("pointerdown",start);
   img.addEventListener("pointerup",stop);
   img.addEventListener("pointerleave",stop);
   img.addEventListener("pointercancel",stop);
   img.addEventListener("click",()=>{
    if(longPressed)return;
    selectGeneration(item);
   });'''
new_events = '''   if(item.kind!=="video"){
    img.addEventListener("pointerdown",start);
    img.addEventListener("pointerup",stop);
    img.addEventListener("pointerleave",stop);
    img.addEventListener("pointercancel",stop);
    img.addEventListener("click",()=>{
     if(longPressed)return;
     selectGeneration(item);
    });
   }'''
s = s.replace(old_events, new_events, 1)

endpoint = r'''
    @w.post("/video")
    async def generate_video(payload: dict):
        import base64, json, urllib.parse, urllib.request
        from pathlib import Path
        from fastapi.responses import JSONResponse
        from rig import comfy

        prompt = (payload.get("prompt") or "").strip()
        encoded = payload.get("start_image") or ""
        if not prompt:
            return JSONResponse({"error": "A motion prompt is required"}, status_code=400)
        if not encoded:
            return JSONResponse({"error": "A starting image is required"}, status_code=400)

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

            from PIL import Image, ImageOps
            import io
            raw = base64.b64decode(encoded.split(",")[-1], validate=True)
            with Image.open(io.BytesIO(raw)) as source:
                frame = ImageOps.exif_transpose(source).convert("RGB")
                frame.save("/tmp/rig-video-start.png", format="PNG")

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

            media = comfy.run_media(workflow, timeout=2400)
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

            record_id = save_generation(
                prompt=prompt,
                filename=safe_name,
                refs=[{"role": "start_frame"}],
                settings={
                    "workflow": "wan2.2_ti2v_5B",
                    "width": 1280,
                    "height": 704,
                    "frames": 121,
                    "fps": 24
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

'''

if '@w.post("/video")' not in s:
    marker = "    return w\n"
    if marker not in s:
        raise SystemExit("ERROR: build() return marker missing")
    s = s.replace(marker, endpoint + marker, 1)

studio.write_text(s)

comfy_path = Path("rig/comfy.py")
c = comfy_path.read_text()

if "def run_media(" not in c:
    c += r'''

def run_media(wf, timeout=2400):
    """Run a ComfyUI workflow and return image/video output descriptors."""
    pid = _post("/prompt", {"prompt": wf})["prompt_id"]
    end = time.time() + timeout
    while time.time() < end:
        history = _get("/history/" + pid)
        if pid in history:
            entry = history[pid]
            if entry.get("status", {}).get("status_str") == "error":
                raise RuntimeError(json.dumps(entry.get("status"))[:1200])
            media = []
            for node_output in entry.get("outputs", {}).values():
                for key in ("images", "gifs", "videos"):
                    for item in node_output.get(key, []):
                        descriptor = dict(item)
                        descriptor["media_type"] = (
                            "video" if key in ("gifs", "videos") else "image"
                        )
                        media.append(descriptor)
            return media
        time.sleep(2)
    raise TimeoutError("ComfyUI video workflow timed out")
'''
comfy_path.write_text(c)

print("Wan 2.2 video UI and endpoint installed.")
print("studio.py:", studio.stat().st_size, "bytes")
print("rig/comfy.py:", comfy_path.stat().st_size, "bytes")
