import os, re, subprocess


def last_frame(clip, dest):
    subprocess.run(["ffmpeg", "-y", "-sseof", "-0.15", "-i", clip,
                    "-vframes", "1", "-q:v", "2", dest],
                   check=True, capture_output=True)
    return dest


def _gray(src, dest):
    subprocess.run(["ffmpeg", "-y", "-i", src, "-vframes", "1",
                    "-vf", "scale=256:256,format=gray", dest],
                   check=True, capture_output=True)
    return dest


def similarity(a, b):
    ga, gb = _gray(a, "/tmp/_ga.png"), _gray(b, "/tmp/_gb.png")
    r = subprocess.run(["ffmpeg", "-y", "-i", ga, "-i", gb,
                        "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"average:([0-9.]+|inf)", r.stderr)
    if not m:
        return 0.0
    if m.group(1) == "inf":
        return 1.0
    return max(0.0, min(1.0, (float(m.group(1)) - 20.0) / 20.0))


def join(clips, dest):
    lst = "/tmp/_join.txt"
    with open(lst, "w") as f:
        for c in clips:
            f.write("file '%s'\n" % os.path.abspath(c))
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", dest],
                   check=True, capture_output=True)
    return dest
