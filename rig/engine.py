import os, shutil, subprocess, modal
from rig.app import app, vol, image, GPU, VOL, OUT, REJ, REF, MOD, stage
from rig import comfy, wf, cfg

@app.cls(image=image, gpu=GPU["still"], volumes={VOL: vol},
         enable_memory_snapshot=False,
         timeout=3600, scaledown_window=300, max_containers=4)
class Engine:

    @modal.enter()
    def boot(self):
        for d in (OUT, REJ, REF, MOD):
            os.makedirs(d, exist_ok=True)
        for sub in ("checkpoints", "diffusion_models", "text_encoders", "vae"):
            d = "/opt/comfy/models/" + sub
            if os.path.islink(d):
                continue
            if os.path.isdir(d):
                shutil.rmtree(d, ignore_errors=True)
            os.symlink(MOD, d)
        self.proc = subprocess.Popen(
            ["python", "main.py", "--listen", "127.0.0.1", "--port", "8188",
             "--disable-auto-launch", "--output-directory", OUT + "/raw"],
            cwd="/opt/comfy")
        comfy.ready()

    @modal.exit()
    def halt(self):
        self.proc.terminate()

    def _ckpt(self, base):
        b = cfg.base(base)
        if not os.path.exists(os.path.join(MOD, b["ckpt"])):
            raise FileNotFoundError("missing " + b["ckpt"] + " in volume")
        return b

    @modal.method()
    def still(self, job_id, base, prompt, neg, seed, w, h, reference_images=None):
        # Engine containers are reused; refresh to see references uploaded by the API.
        try:
            vol.reload()
        except Exception:
            pass
        b = self._ckpt(base)
        g = wf.load("chroma" if base == "chroma" else "sdxl_txt2img")
        if base != "chroma":
            wf.sub(g, 1, ckpt_name=b["ckpt"])
        wf.sub(g, 2, text=b["prefix"] + prompt)
        wf.sub(g, 3, text=neg)
        wf.sub(g, 4, width=w, height=h)
        wf.sub(g, 5, seed=seed, cfg=b["cfg"])
        reference_images = reference_images or []
        if reference_images:
            from PIL import Image, ImageOps, ImageDraw
            images = []
            for path in reference_images[:12]:
                with Image.open(path) as source:
                    images.append(ImageOps.exif_transpose(source).convert("RGB"))
            columns = 1 if len(images) <= 2 else 2
            rows = (len(images) + columns - 1) // columns
            board = Image.new("RGB", (832, 1216), (24, 24, 24))
            draw = ImageDraw.Draw(board)
            tile_w, tile_h = 832 // columns, 1216 // rows
            for index, source in enumerate(images):
                fitted = ImageOps.contain(source, (tile_w - 20, tile_h - 52))
                x = (index % columns) * tile_w + (tile_w - fitted.width) // 2
                y = (index // columns) * tile_h + 42 + (tile_h - 52 - fitted.height) // 2
                board.paste(fitted, (x, y))
                draw.text(((index % columns) * tile_w + 14, (index // columns) * tile_h + 14),
                          f"REFERENCE {index + 1}", fill=(245, 220, 160))
            board_path = "/tmp/rig-reference-board.png"
            board.save(board_path, format="PNG")
            uploaded = comfy.upload(board_path, "rig-reference-board.png")
            g["100"] = {"class_type": "LoadImage", "inputs": {"image": uploaded}}
            g["101"] = {"class_type": "ImageScale", "inputs": {"image": ["100", 0],
                "upscale_method": "lanczos", "width": 832, "height": 1216, "crop": "disabled"}}
            vae_reference = None
            for node_id, node in g.items():
                node_type = node.get("class_type")
                if node_type == "CheckpointLoaderSimple":
                    vae_reference = [node_id, 2]
                    break
                if node_type == "VAELoader":
                    vae_reference = [node_id, 0]
            if vae_reference is None:
                raise RuntimeError("The selected workflow has no VAE output for reference conditioning")
            g["102"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["101", 0], "vae": vae_reference}}
            g["5"]["inputs"]["latent_image"] = ["102", 0]
            g["5"]["inputs"]["denoise"] = 0.28
        files = comfy.run(g)
        stage(job_id, "still", {"files": files, "seed": seed})
        return files

    @modal.method()
    def detail(self, job_id, base, img, seed):
        base = "lustify"
        b = self._ckpt(base)
        open("/tmp/in.png", "wb").write(img)
        name = comfy.upload("/tmp/in.png", "in.png")
        g = wf.load("genital_detail")
        wf.sub(g, 1, image=name)
        wf.sub(g, 2, ckpt_name=b["ckpt"])
        wf.sub(g, 3, text=b["prefix"] + g["3"]["inputs"]["text"])
        wf.sub(g, 8, seed=seed, cfg=b["cfg"])
        wf.sub(g, 14, seed=seed + 1, cfg=max(3.0, b["cfg"] - 0.5))
        files = comfy.run(g)
        stage(job_id, "detail", {"files": files})
        return files

    @modal.method()
    def upscale(self, job_id, img, model="4x-UltraSharp.pth"):
        open("/tmp/up.png", "wb").write(img)
        name = comfy.upload("/tmp/up.png", "up.png")
        g = wf.load("upscale")
        wf.sub(g, 1, image=name)
        wf.sub(g, 2, model_name=model)
        files = comfy.run(g, timeout=900)
        stage(job_id, "upscale", {"files": files})
        return files

    @modal.method()
    def video_segment(self, job_id, base, img, prompt, seed,
                      length=121, w=1280, h=704):
        open("/tmp/frame.png", "wb").write(img)
        name = comfy.upload("/tmp/frame.png", "frame.png")
        g = wf.load("wan_i2v")
        wf.sub(g, 1, image=name)
        wf.sub(g, 5, text=prompt[:1500])
        wf.sub(g, 7, length=length, width=w, height=h)
        wf.sub(g, 8, seed=seed)
        media = comfy.run_media(g, timeout=3000)
        files = [item for item in media if item.get("media_type") == "video"]
        if not files:
            raise RuntimeError("Wan 2.2 workflow completed without a video output")
        stage(job_id, "video_segment", {"files": files, "length": length})
        return files

    @modal.method()
    def swap(self, job_id, face, img, weight=0.92):
        from rig.face import swap
        if not img:
            raise ValueError("swap: empty image bytes")
        with open("/tmp/sw_in.png", "wb") as f:
            f.write(img)
        swap.still512(face, "/tmp/sw_in.png", "/tmp/sw_out.png", weight=weight, boost=2.0, enhance=False)
        stage(job_id, "swap", {"face": os.path.basename(face), "weight": weight})
        return open("/tmp/sw_out.png", "rb").read()

    @modal.method()
    def swap_video(self, job_id, face, mp4, fps=16, weight=0.92):
        from rig.face import swap
        open("/tmp/swv_in.mp4", "wb").write(mp4)
        swap.video(face, "/tmp/swv_in.mp4", "/tmp/swv_out.mp4", fps=fps, weight=weight)
        stage(job_id, "swap_video", {"fps": fps})
        return open("/tmp/swv_out.mp4", "rb").read()
