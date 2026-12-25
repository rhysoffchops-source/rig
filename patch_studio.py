from pathlib import Path

p = Path("studio.py")
s = p.read_text()
before = s

changes = [
(
"""g('ri').onchange=()=>{for(const f of g('ri').files)refs.push(f);g('ri').value='';draw()};""",
"""g('ri').onchange=()=>{const incoming=Array.from(g('ri').files);const room=4-refs.length;if(incoming.length>room)g('st').textContent='Maximum 4 references';refs.push(...incoming.slice(0,room));g('ri').value='';draw()};"""
),
(
"""        refs = payload.get("refs") or []
        if refs:
            ref_paths = []
            for i, encoded in enumerate(refs):
                path = f"/tmp/ref{i}.png"
                with open(path, "wb") as f:
                    f.write(base64.b64decode(encoded.split(",")[-1]))
                ref_paths.append(comfy.upload(path, f"ref{i}.png"))

            n = ref_paths[0]
            g["10"] = {"class_type": "LoadImage", "inputs": {"image": n}}
            g["12"] = {"class_type": "ImageScale", "inputs": {"image": ["10", 0], "upscale_method": "lanczos", "width": 832, "height": 1216, "crop": "center"}}
            g["11"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["12", 0], "vae": ["9", 0]}}
            lat, dn = ["11", 0], 0.28""",
"""        refs = payload.get("refs") or []
        if len(refs) > 4:
            return JSONResponse({"error": "Maximum 4 reference images"}, status_code=400)
        if refs:
            import io
            from PIL import Image, ImageOps

            images = []
            for encoded in refs:
                raw = base64.b64decode(encoded.split(",")[-1], validate=True)
                with Image.open(io.BytesIO(raw)) as source:
                    images.append(ImageOps.exif_transpose(source).convert("RGB"))

            count = len(images)
            columns = 1 if count <= 2 else 2
            rows = (count + columns - 1) // columns
            board = Image.new("RGB", (832, 1216), (24, 24, 24))
            tile_w, tile_h = 832 // columns, 1216 // rows

            for index, source in enumerate(images):
                fitted = ImageOps.contain(source, (tile_w - 20, tile_h - 20))
                x = (index % columns) * tile_w + (tile_w - fitted.width) // 2
                y = (index // columns) * tile_h + (tile_h - fitted.height) // 2
                board.paste(fitted, (x, y))

            board_path = "/tmp/reference-board.png"
            board.save(board_path, format="PNG")
            uploaded = comfy.upload(board_path, "reference-board.png")
            g["10"] = {"class_type": "LoadImage", "inputs": {"image": uploaded}}
            g["12"] = {"class_type": "ImageScale", "inputs": {"image": ["10", 0], "upscale_method": "lanczos", "width": 832, "height": 1216, "crop": "disabled"}}
            g["11"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["12", 0], "vae": ["9", 0]}}
            lat, dn = ["11", 0], 0.28"""
),
(
"scaledown_window=600, min_containers=0, max_containers=1)",
"scaledown_window=60, min_containers=0, max_containers=1)"
)
]

for old, new in changes:
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"PATCH ABORTED: expected one match, found {count}: {old[:100]!r}")
    s = s.replace(old, new, 1)

compile(s, str(p), "exec")
p.write_text(s)

print("PATCH APPLIED")
print(f"Before: {len(before.encode())} bytes")
print(f"After:  {len(s.encode())} bytes")
