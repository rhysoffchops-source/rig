import json, time, urllib.request
BASE = "http://127.0.0.1:8188"

def _post(path, payload):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def _get(path):
    with urllib.request.urlopen(BASE + path, timeout=60) as r:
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
    req = urllib.request.Request(BASE + "/upload/image", data=b,
        headers={"Content-Type": "multipart/form-data; boundary=x"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["name"]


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
