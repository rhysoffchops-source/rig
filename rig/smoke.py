import modal
from rig.app import app
from rig.engine import Engine


@app.local_entrypoint()
def main():
    e = Engine()
    files = e.still.remote(
        "smoke", "lustify",
        "a woman seated on a striped chair, warm daylight, 35mm",
        "blurry, plastic, extra limbs", 1, 1024, 1024)
    print("FILES", files)
