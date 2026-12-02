import modal
from rig.app import app, OUT
from rig.engine import Engine


@app.local_entrypoint()
def main():
    e = Engine()
    st = e.still.remote("vs", "lustify",
                        "a woman seated on a striped chair, warm daylight, 35mm",
                        "blurry, plastic", 7, 1024, 1024)
    print("STILL", st)
    src = OUT + "/raw/" + st[0]["filename"]
    seg = e.video_segment.remote(
        "vs", "lustify", src,
        "she shifts her weight, hair drifts, warm daylight holds", 7)
    print("SEG", seg)
