import modal
app = modal.App("rig-probe")
vol = modal.Volume.from_name("rig-vol")
IMG = modal.Image.debian_slim(python_version="3.11").pip_install("onnxruntime")

@app.function(image=IMG, volumes={"/vol": vol}, timeout=600)
def probe():
    import onnxruntime as ort
    s = ort.InferenceSession("/vol/models/simswap_unofficial_512.onnx",
                             providers=["CPUExecutionProvider"])
    for i in s.get_inputs():
        print("IN ", i.name, i.shape, i.type)
    for o in s.get_outputs():
        print("OUT", o.name, o.shape, o.type)

@app.local_entrypoint()
def main():
    probe.remote()
