import json, os, time, urllib.request
BASE = "http://127.0.0.1:8188"
API = BASE + "/api"

def _post(path, payload):
    req = urllib.request.Request(API + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def _get(path):
    with urllib.request.urlopen(API + path, timeout=60) as r:
        return json.load(r)

def ready(timeout=180):
    end = time.time() + timeout
    while time.time() < end:
        try:
            _get("/system_stats")
            return True
        except Exception:
            time.sleep(2)
    return False

def run(wf, timeout=1800):
    pid = _post("/prompt", {"prompt": wf})["prompt_id"]
    end = time.time() + timeout
    while time.time() < end:
        h = _get("/history/" + pid)
        if pid in h:
            e = h[pid]
            if e.get("status", {}).get("status_str") == "error":
                raise RuntimeError(json.dumps(e.get("status"))[:800])
            out = []
            for n in e.get("outputs", {}).values():
                out.extend(n.get("images", []))
            return out
        time.sleep(2)
    raise TimeoutError("comfy timeout")

def upload(local, name):
    body = open(local, "rb").read()
    b = (b"--x\r\nContent-Disposition: form-data; name=\"image\"; filename=\""
         + name.encode() + b"\"\r\nContent-Type: image/png\r\n\r\n"
         + body + b"\r\n--x--\r\n")
    req = urllib.request.Request(API + "/upload/image", data=b,
        headers={"Content-Type": "multipart/form-data; boundary=x"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["name"]


def run_media(wf, timeout=2400, progress_callback=None):
    """Run a ComfyUI workflow and return image/video output descriptors."""
    pid = _post("/prompt", {"prompt": wf})["prompt_id"]
    if progress_callback:
        progress_callback("comfy_prompt_submitted", {"prompt_id": pid})
    end = time.time() + timeout
    while time.time() < end:
        history = _get("/history/" + pid)
        if pid in history:
            entry = history[pid]
            if entry.get("status", {}).get("status_str") == "error":
                raise RuntimeError(json.dumps(entry.get("status"))[:1200])
            media = []
            video_extensions = {".mp4", ".webm", ".mov", ".mkv", ".avi", ".gif"}
            for node_output in entry.get("outputs", {}).values():
                animated = node_output.get("animated", [])
                for index, item in enumerate(node_output.get("images", [])):
                    descriptor = dict(item)
                    suffix = os.path.splitext(descriptor.get("filename", ""))[1].lower()
                    is_video = (index < len(animated) and bool(animated[index])) or suffix in video_extensions
                    descriptor["media_type"] = "video" if is_video else "image"
                    media.append(descriptor)
                for key in ("gifs", "videos"):
                    for item in node_output.get(key, []):
                        descriptor = dict(item)
                        descriptor["media_type"] = "video"
                        media.append(descriptor)
            return media
        time.sleep(2)
    raise TimeoutError("ComfyUI video workflow timed out")


def upload_file(local, name=None, content_type=None):
    """Upload an image or video into ComfyUI's input directory."""
    import mimetypes, os, uuid
    filename = os.path.basename(name or local)
    mime = content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
    boundary = "rig" + uuid.uuid4().hex
    body = open(local, "rb").read()
    parts = [
        b"--" + boundary.encode() + b"\r\nContent-Disposition: form-data; name=\"image\"; filename=\""
        + filename.encode() + b"\"\r\nContent-Type: " + mime.encode() + b"\r\n\r\n"
        + body + b"\r\n",
        b"--" + boundary.encode() + b"\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput\r\n",
        b"--" + boundary.encode() + b"\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n",
        b"--" + boundary.encode() + b"--\r\n",
    ]
    req = urllib.request.Request(API + "/upload/image", data=b"".join(parts),
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    with urllib.request.urlopen(req, timeout=300) as response:
        result = json.load(response)
    if not result.get("name"):
        raise RuntimeError("ComfyUI upload did not return a filename")
    return result["name"]
