import os, time, subprocess, modal, httpx
from rig.app import app, vol

VIMG = (modal.Image.from_registry("vllm/vllm-openai:latest", add_python="3.11")
        .entrypoint([])
        .pip_install("httpx"))

MODEL = "Qwen/Qwen3-VL-8B-Instruct"
LOG = "/tmp/vllm.log"

def _python():
    for c in ("/usr/bin/python3", "/usr/local/bin/python3", "python3"):
        try:
            if subprocess.run([c, "-c", "import vllm"], capture_output=True).returncode == 0:
                return c
        except Exception:
            pass
    raise RuntimeError("no interpreter with vllm installed")

@app.cls(image=VIMG, gpu="L40S", timeout=1800, scaledown_window=900,
         volumes={"/hf": vol}, max_containers=1)
class Planner:

    @modal.enter()
    def boot(self):
        os.makedirs("/hf/hf", exist_ok=True)
        os.environ["HF_HOME"] = "/hf/hf"
        args = [MODEL, "--served-model-name", "planner", "--port", "8000",
                "--max-model-len", "16384", "--gpu-memory-utilization", "0.9"]
        if os.path.exists("/usr/local/bin/vllm"):
            cmd = ["/usr/local/bin/vllm", "serve"] + args
        else:
            cmd = [_python(), "-m", "vllm.entrypoints.openai.api_server"] + args
        self.log = open(LOG, "wb")
        self.p = subprocess.Popen(cmd, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(600):
            if self.p.poll() is not None:
                tail = open(LOG, "rb").read()[-3000:].decode("utf8", "ignore")
                raise RuntimeError("vllm exited " + str(self.p.returncode) + "\n" + tail)
            try:
                if httpx.get("http://127.0.0.1:8000/health", timeout=2).status_code == 200:
                    try:
                        vol.commit()
                    except Exception:
                        pass
                    return
            except Exception:
                pass
            time.sleep(2)
        raise RuntimeError("vllm timeout\n" + open(LOG, "rb").read()[-3000:].decode("utf8", "ignore"))

    @modal.exit()
    def halt(self):
        self.p.terminate()

    @modal.method()
    def plan(self, messages):
        r = httpx.post("http://127.0.0.1:8000/v1/chat/completions", timeout=180,
                       json={"model": "planner", "messages": messages,
                             "temperature": 0.3, "max_tokens": 700})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
