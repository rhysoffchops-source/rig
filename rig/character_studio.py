#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get(
    "RIG_CHARACTER_DATA",
    "/vol/characters" if Path("/vol").is_dir()
    else str(ROOT / "characters" / "data")
))
DATA.mkdir(parents=True, exist_ok=True)

STYLES = {
    "realistic": "photorealistic photography, natural skin texture, realistic anatomy, lifelike eyes, detailed natural lighting",
    "anime": "high quality anime illustration, consistent character design, expressive eyes, clean linework, detailed anime shading",
    "3d": "high quality 3D character render, detailed materials, realistic lighting, polished character design",
    "illustration": "detailed digital illustration, professional character artwork, refined composition",
    "comic": "professional comic book illustration, detailed ink work, expressive composition",
    "stylised": "stylised character artwork, coherent visual design, detailed rendering"
}

NEGATIVE = (
    "low quality, blurry, malformed anatomy, malformed hands, "
    "extra fingers, missing fingers, extra limbs, fused limbs, "
    "duplicate body parts, distorted face, inconsistent identity, "
    "watermark, signature, text artifacts"
)

def now():
    return datetime.now(timezone.utc).isoformat()

def slug(value):
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-").lower()
    return value or "character"

def character_dir(cid):
    return DATA / cid

def read_character(cid):
    path = character_dir(cid) / "character.json"
    if not path.is_file():
        raise ValueError("Character not found: " + cid)
    return json.loads(path.read_text(encoding="utf-8"))

def write_character(c):
    path = character_dir(c["id"])
    path.mkdir(parents=True, exist_ok=True)
    target = path / "character.json"
    temp = target.with_suffix(".json.tmp")
    temp.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(target)

def all_characters():
    result = []
    for p in sorted(DATA.iterdir()):
        f = p / "character.json"
        if p.is_dir() and f.is_file():
            try:
                result.append(json.loads(f.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
    return result

def create_character(args):
    if args.age < 21:
        raise ValueError("Creator personas must be fictional adults aged 21 or older.")
    if args.style not in STYLES:
        raise ValueError("Unknown style. Choose: " + ", ".join(STYLES))
    cid = slug(args.name) + "-" + uuid.uuid4().hex[:8]
    c = {
        "id": cid,
        "name": args.name,
        "age": args.age,
        "style": args.style,
        "appearance": args.appearance,
        "personality": args.personality,
        "voice": args.voice,
        "backstory": args.backstory,
        "identity_anchors": args.anchors or args.appearance,
        "trigger_token": args.token or "char_" + slug(args.name).replace("-", "_"),
        "negative_prompt": args.negative or NEGATIVE,
        "visual_style": STYLES[args.style],
        "creator_profile": {
            "platforms": ["Fanvue", "OnlyFans"],
            "content_identity": args.content_identity,
            "brand_voice": args.brand_voice
        },
        "created_at": now(),
        "updated_at": now(),
        "scenarios": []
    }
    write_character(c)
    print(json.dumps({
        "created": True,
        "id": cid,
        "name": c["name"],
        "style": c["style"],
        "directory": str(character_dir(cid))
    }, indent=2))

def build_prompt(c, scenario):
    parts = [
        c["trigger_token"],
        c["name"],
        f"adult fictional character, age {c['age']}",
        c["visual_style"],
        c["identity_anchors"],
        c["appearance"],
        "Character personality: " + c["personality"],
        "Character voice: " + c["voice"],
        "Scene: " + scenario.get("description", ""),
        "Setting: " + scenario.get("setting", ""),
        "Wardrobe: " + scenario.get("wardrobe", ""),
        "Pose and action: " + scenario.get("pose", ""),
        "Camera: " + scenario.get("camera", ""),
        "Lighting: " + scenario.get("lighting", ""),
        "Mood: " + scenario.get("mood", ""),
        scenario.get("extra_prompt", "")
    ]
    return ", ".join(x.strip() for x in parts if x and x.strip())

def create_scenario(cid, args):
    c = read_character(cid)
    scenario = {
        "id": uuid.uuid4().hex[:12],
        "title": args.title,
        "description": args.description,
        "setting": args.setting,
        "wardrobe": args.wardrobe,
        "pose": args.pose,
        "camera": args.camera,
        "lighting": args.lighting,
        "mood": args.mood,
        "extra_prompt": args.extra_prompt,
        "negative_prompt": args.negative or c["negative_prompt"],
        "created_at": now()
    }
    scenario["prompt"] = build_prompt(c, scenario)
    c["scenarios"].append(scenario)
    c["updated_at"] = now()
    write_character(c)
    print(json.dumps(scenario, indent=2, ensure_ascii=False))

def prepare_dataset(cid, image_dir, output_dir, repeats, dim, alpha, steps, learning_rate):
    c = read_character(cid)
    source = Path(image_dir).expanduser().resolve()
    output = Path(output_dir).expanduser().resolve()

    if not source.is_dir():
        raise ValueError("Image source directory does not exist: " + str(source))
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory is not empty. Choose a new output directory.")

    images = [
        p for p in sorted(source.iterdir())
        if p.is_file() and p.suffix.lower() in {
            ".png", ".jpg", ".jpeg", ".webp", ".bmp"
        }
    ]
    if not images:
        raise ValueError("No supported images found in " + str(source))

    train_folder = output / "train" / f"{repeats}_{c['trigger_token']}"
    train_folder.mkdir(parents=True, exist_ok=True)

    copied = 0
    for index, image_path in enumerate(images, start=1):
        destination = train_folder / f"{index:05d}{image_path.suffix.lower()}"
        caption_path = destination.with_suffix(".txt")
        shutil.copy2(image_path, destination)
        caption = ", ".join([
            c["trigger_token"],
            c["name"],
            c["visual_style"],
            c["identity_anchors"],
            c["appearance"]
        ])
        caption_path.write_text(caption.strip() + "\n", encoding="utf-8")
        copied += 1

    config = f'''[model]
pretrained_model_name_or_path = "/vol/models/lustifySDXL.safetensors"

[dataset]
train_data_dir = "{(output / "train").as_posix()}"
resolution = "1024,1024"
caption_extension = ".txt"
batch_size = 1
enable_bucket = true
bucket_no_upscale = false

[training]
output_dir = "{(output / "lora").as_posix()}"
output_name = "{slug(c['name'])}_{c['style']}"
save_model_as = "safetensors"
max_train_steps = {steps}
learning_rate = {learning_rate}
text_encoder_lr = 5e-5
optimizer_type = "AdamW8bit"
gradient_checkpointing = true
mixed_precision = "fp16"
save_every_n_steps = 250
network_module = "networks.lora"
network_dim = {dim}
network_alpha = {alpha}
noise_offset = 0.03
'''

    output.mkdir(parents=True, exist_ok=True)
    (output / "lora.toml").write_text(config, encoding="utf-8")
    manifest = {
        "character_id": cid,
        "character_name": c["name"],
        "trigger_token": c["trigger_token"],
        "style": c["style"],
        "source_directory": str(source),
        "dataset_directory": str(train_folder),
        "images_copied": copied,
        "captions_created": copied,
        "created_at": now(),
        "training_config": "lora.toml",
        "training_steps": steps,
        "network_dim": dim,
        "network_alpha": alpha
    }
    (output / "dataset-manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))

def export_character(cid, destination):
    c = read_character(cid)
    target = Path(destination).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(
            character_dir(cid) / "character.json",
            "character.json"
        )
        for index, scenario in enumerate(c["scenarios"], start=1):
            archive.writestr(
                f"scenarios/{index:03d}-{slug(scenario['title'])}.json",
                json.dumps(scenario, indent=2, ensure_ascii=False)
            )
        archive.writestr(
            "README.txt",
            f"Character: {c['name']}\nID: {cid}\nStyle: {c['style']}\n"
        )
    print("Exported:", target)

def page():
    template = Path(__file__).with_name("character_dashboard.html").read_text(encoding="utf-8")
    api_url = os.environ.get(
        "RIG_API_URL",
        "https://duriimcocajj--rig-api.us-east.modal.run"
    ).rstrip("/")
    return template.replace("__API_BASE__", json.dumps(api_url))

class Handler(BaseHTTPRequestHandler):
    def send_json(self, obj, status=200):
        raw = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > 2_000_000:
            raise ValueError("Request body too large")
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            raw = page().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif path == "/api/characters":
            self.send_json(all_characters())
        elif path.startswith("/api/characters/"):
            cid = path.rsplit("/", 1)[-1]
            try:
                self.send_json(read_character(cid))
            except ValueError as e:
                self.send_json({"error": str(e)}, 404)
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            data = self.body()
            if path == "/api/characters":
                required = ("name", "age", "style", "appearance", "personality")
                for key in required:
                    if not str(data.get(key, "")).strip():
                        raise ValueError("Missing required field: " + key)
                args = argparse.Namespace(
                    name=data["name"], age=int(data["age"]),
                    style=data["style"], appearance=data["appearance"],
                    personality=data["personality"], voice=data.get("voice", ""),
                    backstory=data.get("backstory", ""),
                    anchors=data.get("anchors", ""),
                    token=data.get("token", ""),
                    negative="", content_identity=data.get("content_identity", ""),
                    brand_voice=data.get("brand_voice", "")
                )
                if args.age < 21:
                    raise ValueError("Creator personas must be fictional adults aged 21 or older.")
                if args.style not in STYLES:
                    raise ValueError("Unsupported style.")
                cid = slug(args.name) + "-" + uuid.uuid4().hex[:8]
                c = {
                    "id": cid, "name": args.name, "age": args.age,
                    "style": args.style, "appearance": args.appearance,
                    "personality": args.personality, "voice": args.voice,
                    "backstory": args.backstory,
                    "identity_anchors": args.anchors or args.appearance,
                    "trigger_token": args.token or "char_" + slug(args.name).replace("-", "_"),
                    "negative_prompt": NEGATIVE,
                    "visual_style": STYLES[args.style],
                    "creator_profile": {
                        "platforms": ["Fanvue", "OnlyFans"],
                        "content_identity": args.content_identity,
                        "brand_voice": args.brand_voice
                    },
                    "created_at": now(), "updated_at": now(), "scenarios": []
                }
                write_character(c)
                self.send_json(c, 201)
            elif path == "/api/scenarios":
                cid = data.get("character_id", "")
                c = read_character(cid)
                if not data.get("title") or not data.get("description"):
                    raise ValueError("Scenario title and description are required.")
                scenario = {
                    "id": uuid.uuid4().hex[:12],
                    "title": data["title"],
                    "description": data["description"],
                    "setting": data.get("setting", ""),
                    "wardrobe": data.get("wardrobe", ""),
                    "pose": data.get("pose", ""),
                    "camera": data.get("camera", ""),
                    "lighting": data.get("lighting", ""),
                    "mood": data.get("mood", ""),
                    "extra_prompt": data.get("extra_prompt", ""),
                    "negative_prompt": c["negative_prompt"],
                    "created_at": now()
                }
                scenario["prompt"] = build_prompt(c, scenario)
                c["scenarios"].append(scenario)
                c["updated_at"] = now()
                write_character(c)
                self.send_json(scenario, 201)
            else:
                self.send_json({"error": "Not found"}, 404)
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as e:
            self.send_json({"error": str(e)}, 400)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

def main():
    parser = argparse.ArgumentParser(description="RIG multi-character creator studio")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create")
    p.add_argument("--name", required=True)
    p.add_argument("--age", type=int, default=25)
    p.add_argument("--style", choices=STYLES, default="realistic")
    p.add_argument("--appearance", required=True)
    p.add_argument("--personality", required=True)
    p.add_argument("--voice", default="")
    p.add_argument("--backstory", default="")
    p.add_argument("--anchors", default="")
    p.add_argument("--token", default="")
    p.add_argument("--negative", default="")
    p.add_argument("--content-identity", default="")
    p.add_argument("--brand-voice", default="")

    p = sub.add_parser("list")
    p = sub.add_parser("show")
    p.add_argument("character_id")

    p = sub.add_parser("scenario")
    p.add_argument("--character", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--setting", default="")
    p.add_argument("--wardrobe", default="")
    p.add_argument("--pose", default="")
    p.add_argument("--camera", default="")
    p.add_argument("--lighting", default="")
    p.add_argument("--mood", default="")
    p.add_argument("--extra-prompt", default="")
    p.add_argument("--negative", default="")

    p = sub.add_parser("dataset")
    p.add_argument("--character", required=True)
    p.add_argument("--images", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--repeats", type=int, default=10)
    p.add_argument("--dim", type=int, default=32)
    p.add_argument("--alpha", type=int, default=16)
    p.add_argument("--steps", type=int, default=1500)
    p.add_argument("--learning-rate", type=float, default=0.0001)

    p = sub.add_parser("export")
    p.add_argument("--character", required=True)
    p.add_argument("--output", required=True)

    p = sub.add_parser("serve")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8010)

    args = parser.parse_args()
    if args.command == "create":
        create_character(args)
    elif args.command == "list":
        print(json.dumps([
            {"id": c["id"], "name": c["name"], "style": c["style"],
             "age": c["age"], "scenarios": len(c["scenarios"])}
            for c in all_characters()
        ], indent=2))
    elif args.command == "show":
        print(json.dumps(read_character(args.character_id), indent=2, ensure_ascii=False))
    elif args.command == "scenario":
        create_scenario(args.character, args)
    elif args.command == "dataset":
        if args.repeats < 1 or args.dim < 1 or args.alpha < 1 or args.steps < 1:
            raise ValueError("Dataset repeats, network dimensions, alpha and steps must be positive.")
        prepare_dataset(
            args.character, args.images, args.output, args.repeats,
            args.dim, args.alpha, args.steps, args.learning_rate
        )
    elif args.command == "export":
        export_character(args.character, args.output)
    elif args.command == "serve":
        print("RIG Character Studio")
        print("Data directory:", DATA)
        print(f"Listening on http://{args.host}:{args.port}")
        ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()

if __name__ == "__main__":
    main()
