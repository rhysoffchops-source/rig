import subprocess

def restore(img, out):
    subprocess.run(["python", "inference_codeformer.py", "-w", "0.7",
                    "--input_path", img, "--output_path", out],
                   cwd="/opt/CodeFormer", check=True)
    return out
