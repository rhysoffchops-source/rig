import os
import re
import base64
import json
import uuid
import shutil
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from rig.catalog import generate_catalog_thumbnails
from rig.pipeline import run_job
from rig.app import jobs

router = APIRouter(tags=["Characters"])

ROOT = Path("/vol/characters")
if not Path("/vol").exists():
    ROOT = Path(__file__).resolve().parent / "characters" / "data"

ROOT.mkdir(parents=True, exist_ok=True)

STYLES = {
    "ultra_realistic", "cinematic_realism", "realistic", "photorealistic",
    "anime", "manga", "2d_animation", "3d", "illustration", "comic",
    "stylised", "painterly", "concept_art", "cel_shaded", "semi_realistic"
}

class CharacterCreate(BaseModel):
    name: str
    style: str = "realistic"
    category: str = "General"
    description: str = ""
    age: str = "adult"
    gender: str = ""
    appearance: str = ""
    personality: str = ""
    backstory: str = ""
    trigger_token: str = ""
    model: str = "chroma"
    tags: list[str] = Field(default_factory=list)

class ScenarioCreate(BaseModel):
    title: str
    description: str
    setting: str = ""
    outfit: str = ""
    pose: str = ""
    expression: str = ""
    camera: str = ""
    lighting: str = ""
    negative_prompt: str = ""
    video_motion: str = ""
    aspect_ratio: str = "9:16"

class LoraConfig(BaseModel):
    base_model: str = "sdxl"
    resolution: int = 1024
    network_dim: int = 32
    network_alpha: int = 16
    learning_rate: float = 0.0001
    epochs: int = 10
    batch_size: int = 1
    optimizer: str = "AdamW8bit"
    scheduler: str = "cosine"
    caption_extension: str = ".txt"

def safe_id(value):
    return re.sub(r"[^a-zA-Z0-9_-]", "", value)

def character_dir(character_id):
    cid = safe_id(character_id)
    if not cid:
        raise HTTPException(400, "Invalid character ID")
    return ROOT / cid

def read_character(character_id):
    reload_character_storage()
    folder = character_dir(character_id)
    file = folder / "character.json"
    if not file.exists():
        raise HTTPException(404, "Character not found")
    return json.loads(file.read_text())

def reload_character_storage():
    if Path("/vol").is_dir():
        from rig.app import vol
        try:
            vol.reload()
        except Exception:
            pass


def commit_character_storage():
    if Path("/vol").is_dir():
        from rig.app import vol
        try:
            vol.commit()
        except Exception:
            pass


def write_character(data):
    folder = character_dir(data["id"])
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "character.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    temporary.replace(target)
    commit_character_storage()
    return data

def prompt_for(data, scenario=None):
    parts = [
        data.get("trigger_token", ""),
        data.get("appearance", ""),
        data.get("description", ""),
        data.get("personality", ""),
    ]
    if scenario:
        parts.extend([
            scenario.get("description", ""),
            scenario.get("setting", ""),
            scenario.get("outfit", ""),
            scenario.get("pose", ""),
            scenario.get("expression", ""),
            scenario.get("camera", ""),
            scenario.get("lighting", ""),
        ])
    return ", ".join(p.strip() for p in parts if p and p.strip())

@router.get("/")
def list_characters():
    reload_character_storage()
    results = []
    for file in ROOT.glob("*/character.json"):
        try:
            results.append(json.loads(file.read_text()))
        except (OSError, json.JSONDecodeError):
            continue
    return {"characters": results, "count": len(results)}

@router.post("/")
def create_character(payload: CharacterCreate):
    style = payload.style.lower().strip()
    if style not in STYLES:
        raise HTTPException(400, f"Unsupported style: {style}")

    cid = uuid.uuid4().hex[:12]
    token = payload.trigger_token.strip() or "char_" + cid

    data = {
        "id": cid,
        "name": payload.name,
        "style": style,
        "category": payload.category.strip() or "General",
        "description": payload.description,
        "age": payload.age,
        "gender": payload.gender,
        "appearance": payload.appearance,
        "personality": payload.personality,
        "backstory": payload.backstory,
        "trigger_token": token,
        "model": payload.model,
        "tags": payload.tags,
        "scenarios": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    folder = character_dir(cid)
    (folder / "dataset").mkdir(parents=True)
    (folder / "exports").mkdir()
    return write_character(data)

class CatalogSeed(BaseModel):
    category: Optional[str] = None
    indices: list[int] = Field(default_factory=lambda: [0, 1, 2])


class AlbumCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""


def library_root():
    path = ROOT / "_library" / "albums"
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_album(album_id):
    reload_character_storage()
    album_id = safe_id(album_id)
    if not album_id:
        raise HTTPException(400, "Invalid album ID")
    folder = library_root() / album_id
    metadata = folder / "album.json"
    if not metadata.is_file():
        raise HTTPException(404, "Album not found")
    return folder, json.loads(metadata.read_text(encoding="utf-8"))


def write_album(folder, album):
    target = folder / "album.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(album, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(target)


@router.get("/library/albums")
def list_library_albums():
    reload_character_storage()
    root = library_root()
    albums = []
    for metadata in root.glob("*/album.json"):
        try:
            album = json.loads(metadata.read_text(encoding="utf-8"))
            album["item_count"] = len(album.get("items", []))
            albums.append(album)
        except (OSError, json.JSONDecodeError):
            continue
    if not albums:
        album_id = "my-library"
        folder = root / album_id
        folder.mkdir(parents=True, exist_ok=True)
        album = {
            "id": album_id,
            "name": "My Library",
            "description": "Your saved generations and creative collections.",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "items": []
        }
        write_album(folder, album)
        from rig.app import vol
        try:
            vol.commit()
        except Exception:
            pass
        albums.append({**album, "item_count": 0})
    albums.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    return {"albums": albums, "count": len(albums)}


@router.post("/library/albums")
def create_library_album(payload: AlbumCreate):
    root = library_root()
    album_id = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")[:48]
    album_id = (album_id or "album") + "-" + uuid.uuid4().hex[:8]
    folder = root / album_id
    folder.mkdir(parents=True, exist_ok=False)
    now = datetime.now(timezone.utc).isoformat()
    album = {
        "id": album_id,
        "name": payload.name.strip(),
        "description": payload.description.strip(),
        "created_at": now,
        "updated_at": now,
        "items": []
    }
    write_album(folder, album)
    from rig.app import vol
    try:
        vol.commit()
    except Exception:
        pass
    return {**album, "item_count": 0}


@router.get("/library/albums/{album_id}")
def get_library_album(album_id: str):
    folder, album = read_album(album_id)
    album["items"] = [
        {**item, "url": f"/library/albums/{album_id}/items/{item['filename']}"}
        for item in album.get("items", [])
    ]
    album["item_count"] = len(album["items"])
    return album


@router.post("/library/albums/{album_id}/items")
def save_job_to_album(album_id: str, payload: dict):
    folder, album = read_album(album_id)
    character_id = str(payload.get("character_id", ""))
    job_id = safe_id(str(payload.get("job_id", "")))
    if not character_id or not job_id:
        raise HTTPException(400, "character_id and job_id are required")
    character = read_character(character_id)
    from rig.app import jobs, OUT, vol
    record = jobs.get(job_id)
    if not record or record.get("character_id") != character_id:
        raise HTTPException(404, "Generation job not found for this character")
    if record.get("state") != "done":
        raise HTTPException(409, "Only completed generation jobs can be saved")
    output_root = Path(OUT, job_id).resolve()
    saved = []
    existing = {str(item.get("source_job", "")) + ":" + str(item.get("source_index", "")) for item in album.get("items", [])}
    for index, artifact in enumerate(record.get("artifacts", [])):
        source = Path(artifact).resolve()
        if output_root not in source.parents or not source.is_file():
            continue
        dedupe = job_id + ":" + str(index)
        if dedupe in existing:
            continue
        suffix = source.suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"}:
            continue
        filename = job_id + "-" + str(index + 1) + suffix
        destination = folder / filename
        shutil.copy2(source, destination)
        item = {
            "id": uuid.uuid4().hex[:12],
            "filename": filename,
            "name": source.name,
            "media_type": "video" if suffix in {".mp4", ".webm"} else "image",
            "character_id": character_id,
            "character_name": character.get("name", ""),
            "source_job": job_id,
            "source_index": index,
            "base": record.get("base", ""),
            "kind": record.get("kind", ""),
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "bytes": destination.stat().st_size
        }
        album.setdefault("items", []).append(item)
        saved.append(item)
    album["updated_at"] = datetime.now(timezone.utc).isoformat()
    write_album(folder, album)
    try:
        vol.commit()
    except Exception:
        pass
    return {"album_id": album_id, "saved": saved, "saved_count": len(saved),
            "item_count": len(album.get("items", []))}


@router.get("/library/albums/{album_id}/items/{filename}")
def get_library_album_item(album_id: str, filename: str):
    folder, album = read_album(album_id)
    safe_name = Path(filename).name
    if safe_name != filename or not any(item.get("filename") == safe_name for item in album.get("items", [])):
        raise HTTPException(404, "Album item not found")
    target = (folder / safe_name).resolve()
    if folder.resolve() not in target.parents or not target.is_file():
        raise HTTPException(404, "Album item is unavailable")
    suffix = target.suffix.lower()
    media_type = {
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".mp4": "video/mp4", ".webm": "video/webm"
    }.get(suffix, "application/octet-stream")
    # Inline disposition is required for browsers to render album images as thumbnails.
    return FileResponse(target, media_type=media_type)


CATALOG_FILE = Path(__file__).resolve().parent / "definitions" / "catalog.json"
THUMBNAIL_ROOT = ROOT / "_library" / "scenario-thumbnails"


def read_catalog():
    if not CATALOG_FILE.is_file():
        raise HTTPException(500, "Character catalogue definitions are missing")
    return json.loads(CATALOG_FILE.read_text(encoding="utf-8"))


@router.get("/catalog/definitions")
def catalog_definitions():
    return read_catalog()


@router.get("/catalog/status")
def catalog_status():
    reload_character_storage()
    catalog = read_catalog()
    expected = [f"catalog-{category['id']}-{index + 1:02d}"
                for category in catalog["categories"] for index in range(3)]
    existing = sum(1 for cid in expected if (character_dir(cid) / "character.json").is_file())
    thumbnails = sum(1 for category in catalog["categories"]
                     for scenario in category["scenarios"]
                     if (THUMBNAIL_ROOT / (scenario["id"] + ".png")).is_file())
    return {"categories": len(catalog["categories"]), "scenario_definitions": catalog["scenario_count"],
            "character_definitions": catalog["character_count"], "persistent_characters": existing,
            "scenario_thumbnails": thumbnails}


@router.post("/catalog/seed")
def seed_catalog(payload: CatalogSeed):
    reload_character_storage()
    catalog = read_catalog()
    if any(index not in (0, 1, 2) for index in payload.indices):
        raise HTTPException(400, "indices must contain only 0, 1 or 2")
    selected = [category for category in catalog["categories"]
                if payload.category is None or category["name"].casefold() == payload.category.casefold()]
    if payload.category and not selected:
        raise HTTPException(404, "Catalogue category not found")
    created = []
    skipped = []
    now = datetime.now(timezone.utc).isoformat()
    for category in selected:
        for index in payload.indices:
            profile = category["characters"][index]
            character_id = f"catalog-{category['id']}-{index + 1:02d}"
            folder = character_dir(character_id)
            target = folder / "character.json"
            if target.is_file():
                skipped.append(character_id)
                continue
            folder.joinpath("dataset").mkdir(parents=True, exist_ok=True)
            folder.joinpath("exports").mkdir(exist_ok=True)
            data = {
                "id": character_id, "name": profile["name"], "style": profile["style"],
                "category": category["name"], "description": profile["description"],
                "age": profile["age"], "gender": profile["gender"],
                "appearance": profile["appearance"], "personality": profile["personality"],
                "backstory": profile["backstory"],
                "trigger_token": "rig_" + category["id"] + "_" + str(index + 1),
                "model": "chroma", "tags": profile["tags"], "scenarios": [],
                "catalog_key": profile["key"], "build": profile["build"],
                "hair": profile["hair"], "styling": profile["styling"],
                "persona": profile["persona"], "created_at": now, "updated_at": now
            }
            for definition in category["scenarios"]:
                scenario = dict(definition)
                scenario["created_at"] = now
                scenario["positive_prompt"] = prompt_for(data, scenario)
                data["scenarios"].append(scenario)
            temporary = target.with_suffix(".json.tmp")
            temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            temporary.replace(target)
            created.append(character_id)
    if created and Path("/vol").is_dir():
        commit_character_storage()
    return {"created": created, "created_count": len(created), "skipped": skipped,
            "skipped_count": len(skipped), "scenario_instances": len(created) * 3,
            "category_count": len(selected)}


@router.post("/catalog/thumbnails/generate")
def start_catalog_thumbnails():
    job_id = "thumb-" + uuid.uuid4().hex[:12]
    jobs[job_id] = {"state": "queued", "kind": "catalog_thumbnails", "completed": 0, "total": 108}
    generate_catalog_thumbnails.spawn(job_id)
    return {"job": job_id, "state": "queued", "total": 108}


@router.get("/catalog/thumbnails/status/{job_id}")
def catalog_thumbnail_status(job_id: str):
    record = jobs.get(safe_id(job_id))
    if not record or record.get("kind") != "catalog_thumbnails":
        raise HTTPException(404, "Thumbnail generation job not found")
    return record


@router.get("/catalog/thumbnails/{filename}")
def catalog_thumbnail(filename: str):
    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.endswith(".png"):
        raise HTTPException(400, "Invalid thumbnail filename")
    reload_character_storage()
    target = (THUMBNAIL_ROOT / safe_name).resolve()
    if THUMBNAIL_ROOT.resolve() not in target.parents or not target.is_file():
        raise HTTPException(404, "Scenario thumbnail has not been generated")
    return FileResponse(target, media_type="image/png")


@router.get("/{character_id}")
def get_character(character_id: str):
    return read_character(character_id)

@router.put("/{character_id}")
def update_character(character_id: str, payload: CharacterCreate):
    data = read_character(character_id)
    updated = payload.model_dump()
    updated["id"] = character_id
    updated["scenarios"] = data.get("scenarios", [])
    updated["identity_image"] = data.get("identity_image")
    updated["category"] = payload.category.strip() or data.get("category", "General")
    updated["created_at"] = data.get("created_at")
    updated["updated_at"] = datetime.now(timezone.utc).isoformat()
    return write_character(updated)

@router.delete("/{character_id}")
def delete_character(character_id: str):
    folder = character_dir(character_id)
    if not folder.exists():
        raise HTTPException(404, "Character not found")
    shutil.rmtree(folder)
    commit_character_storage()
    return {"deleted": character_id}

@router.post("/{character_id}/scenarios")
def create_scenario(character_id: str, payload: ScenarioCreate):
    data = read_character(character_id)
    scenario = payload.model_dump()
    scenario["id"] = uuid.uuid4().hex[:12]
    scenario["created_at"] = datetime.now(timezone.utc).isoformat()
    scenario["positive_prompt"] = prompt_for(data, scenario)
    data.setdefault("scenarios", []).append(scenario)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    write_character(data)
    return scenario

@router.get("/{character_id}/scenarios")
def list_scenarios(character_id: str):
    data = read_character(character_id)
    return {"scenarios": data.get("scenarios", [])}

@router.get("/{character_id}/scenarios/{scenario_id}")
def get_scenario(character_id: str, scenario_id: str):
    data = read_character(character_id)
    for scenario in data.get("scenarios", []):
        if scenario["id"] == scenario_id:
            return scenario
    raise HTTPException(404, "Scenario not found")

@router.delete("/{character_id}/scenarios/{scenario_id}")
def delete_scenario(character_id: str, scenario_id: str):
    data = read_character(character_id)
    before = len(data.get("scenarios", []))
    data["scenarios"] = [
        s for s in data.get("scenarios", [])
        if s.get("id") != scenario_id
    ]
    if len(data["scenarios"]) == before:
        raise HTTPException(404, "Scenario not found")
    write_character(data)
    return {"deleted": scenario_id}

@router.post("/{character_id}/dataset")
async def upload_dataset(
    character_id: str,
    files: list[UploadFile] = File(...)
):
    data = read_character(character_id)
    token = data["trigger_token"]
    folder = character_dir(character_id) / "dataset" / ("10_" + token)
    folder.mkdir(parents=True, exist_ok=True)
    accepted = []
    rejected = []

    for upload in files:
        name = Path(upload.filename or "").name
        if not name or name.startswith("."):
            rejected.append(name)
            continue
        suffix = Path(name).suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
            rejected.append(name)
            continue
        destination = folder / name
        if destination.exists():
            destination = folder / (destination.stem + "_" + uuid.uuid4().hex[:6] + suffix)
        content = await upload.read()
        if not content:
            rejected.append(name)
            continue
        destination.write_bytes(content)
        caption = destination.with_suffix(".txt")
        caption.write_text(token, encoding="utf-8")
        accepted.append(destination.name)

    if accepted:
        commit_character_storage()

    return {
        "character_id": character_id,
        "accepted": accepted,
        "rejected": rejected,
        "uploaded": len(accepted)
    }

@router.get("/{character_id}/dataset")
def dataset_manifest(character_id: str):
    read_character(character_id)
    folder = character_dir(character_id) / "dataset"
    files = []
    for path in folder.rglob("*"):
        if path.is_file():
            files.append({
                "name": str(path.relative_to(folder)),
                "size": path.stat().st_size,
                "type": path.suffix.lower()
            })
    images = [f for f in files if f["type"] in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}]
    captions = [f for f in files if f["type"] == ".txt"]
    return {
        "files": files,
        "image_count": len(images),
        "caption_count": len(captions),
        "ready_for_training": bool(images) and len(images) == len(captions)
    }

@router.get("/{character_id}/lora-config")
def get_lora_config(character_id: str):
    data = read_character(character_id)
    config = {
        "base_model": data.get("model", "sdxl"),
        "resolution": 1024 if data.get("model", "sdxl") == "sdxl" else 768,
        "network_dim": 32,
        "network_alpha": 16,
        "learning_rate": 0.0001,
        "epochs": 10,
        "batch_size": 1,
        "optimizer": "AdamW8bit",
        "scheduler": "cosine",
        "caption_extension": ".txt"
    }
    return config

@router.put("/{character_id}/lora-config")
def update_lora_config(character_id: str, payload: LoraConfig):
    read_character(character_id)
    if payload.resolution not in {512, 768, 1024, 1280}:
        raise HTTPException(400, "Resolution must be 512, 768, 1024 or 1280")
    if payload.network_dim < 1 or payload.network_dim > 256:
        raise HTTPException(400, "network_dim must be between 1 and 256")
    if payload.epochs < 1 or payload.epochs > 500:
        raise HTTPException(400, "epochs must be between 1 and 500")
    folder = character_dir(character_id)
    config = payload.model_dump()
    target = folder / "lora_config.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(config, indent=2), encoding="utf-8")
    temporary.replace(target)
    commit_character_storage()
    return config

@router.get("/{character_id}/prompt")
def character_prompt(character_id: str, scenario_id: Optional[str] = None):
    data = read_character(character_id)
    scenario = None
    if scenario_id:
        scenario = next(
            (s for s in data.get("scenarios", []) if s["id"] == scenario_id),
            None
        )
        if scenario is None:
            raise HTTPException(404, "Scenario not found")
    return {
        "character_id": character_id,
        "positive_prompt": prompt_for(data, scenario),
        "negative_prompt": scenario.get("negative_prompt", "") if scenario else ""
    }

@router.get("/{character_id}/export")
def export_character(character_id: str):
    data = read_character(character_id)
    folder = character_dir(character_id)
    output = folder / "exports" / (safe_id(character_id) + ".zip")
    output.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in folder.rglob("*"):
            if path.is_file() and "exports" not in path.parts:
                archive.write(path, path.relative_to(folder))

    return FileResponse(
        output,
        media_type="application/zip",
        filename=f"{data['name'].replace('/', '_')}-character.zip"
    )



class CharacterGeneration(BaseModel):
    kind: str = "stills"
    base: str = "chroma"
    scenario_id: Optional[str] = None
    prompt: str = ""
    negative_prompt: str = ""
    aspect_ratio: str = "9:16"
    beats: Optional[int] = None
    seed: int = 1
    face_filename: Optional[str] = None
    swap_weight: float = 0.92
    reference_images: list[str] = Field(default_factory=list)
    reference_image_names: list[str] = Field(default_factory=list)


@router.post("/{character_id}/identity")
async def upload_identity(character_id: str, file: UploadFile = File(...)):
    data = read_character(character_id)
    name = Path(file.filename or "identity.jpg").name
    suffix = Path(name).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(400, "Identity image must be PNG, JPEG or WebP")
    content = await file.read()
    if not content:
        raise HTTPException(400, "Identity image is empty")
    folder = character_dir(character_id)
    old = data.get("identity_image")
    if old:
        old_path = Path(old)
        if old_path.parent == folder and old_path.exists():
            old_path.unlink()
    target = folder / ("identity" + suffix)
    target.write_bytes(content)
    data["identity_image"] = str(target)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    write_character(data)
    return {"character_id": character_id, "identity_image": str(target),
            "bytes": len(content)}


SUPPORTED_GENERATION_BASES = {"chroma", "lustify"}


@router.get("/{character_id}/generation/models")
def generation_models(character_id: str):
    read_character(character_id)
    from rig.cfg import BASES
    return {
        "models": [
            {"id": name, "checkpoint": item["ckpt"], "cfg": item["cfg"],
             "prefix": item["prefix"]}
            for name, item in BASES.items()
            if name in SUPPORTED_GENERATION_BASES
        ],
        "kinds": ["stills", "video"],
        "aspect_ratios": ["1:1", "4:5", "5:4", "2:3", "3:2", "9:16", "16:9"]
    }


@router.post("/{character_id}/generate")
def generate_character(character_id: str, payload: CharacterGeneration):
    data = read_character(character_id)
    if payload.kind not in {"stills", "video"}:
        raise HTTPException(400, "kind must be stills or video")
    if payload.kind == "video" and not data.get("identity_image"):
        raise HTTPException(400, "Upload a character identity image before generating video")
    if payload.aspect_ratio not in {
        "1:1", "4:5", "5:4", "2:3", "3:2", "9:16", "16:9"
    }:
        raise HTTPException(400, "Unsupported aspect ratio")
    age_match = re.search(r"\d+", str(data.get("age", "")))
    if age_match and int(age_match.group()) < 18:
        raise HTTPException(400, "Persistent creator characters must be adults")

    if payload.base not in SUPPORTED_GENERATION_BASES:
        raise HTTPException(
            400,
            "This checkpoint has no compatible workflow in the current character pipeline"
        )
    from rig.cfg import base as get_base
    try:
        model = get_base(payload.base)
    except ValueError as error:
        raise HTTPException(400, str(error))

    scenario = None
    if payload.scenario_id:
        scenario = next(
            (item for item in data.get("scenarios", [])
             if item.get("id") == payload.scenario_id),
            None
        )
        if scenario is None:
            raise HTTPException(404, "Scenario not found")

    folder = character_dir(character_id)
    style = data.get("style", "realistic")
    scenario_parts = []
    if scenario:
        scenario_parts = [
            scenario.get("description", ""),
            scenario.get("setting", ""),
            scenario.get("outfit", ""),
            scenario.get("pose", ""),
            scenario.get("expression", ""),
            scenario.get("camera", ""),
            scenario.get("lighting", ""),
            scenario.get("video_motion", "") if payload.kind == "video" else ""
        ]
    extra_prompt = payload.prompt.strip()
    if extra_prompt and not (scenario and extra_prompt == scenario.get("prompt")):
        scenario_parts.append(extra_prompt)
    build_parts = [
        style.replace("_", " ") + " visual style",
        "Category: " + data.get("category", "General"),
        data.get("appearance", ""),
        data.get("description", ""),
        data.get("gender", ""),
        "adult character"
    ] + scenario_parts
    build = ", ".join(part.strip() for part in build_parts if part and part.strip())

    personality_parts = [
        data.get("personality", ""),
        data.get("backstory", "")
    ]
    register = ", ".join(part.strip() for part in personality_parts if part and part.strip())
    tic_source = data.get("personality", "") or "natural expressive movement"
    tics = [part.strip() for part in re.split(r"[.!?;]+", tic_source) if part.strip()]
    if not tics:
        tics = ["natural expressive movement"]

    negative = "low quality, blurry, malformed anatomy, extra limbs, fused fingers, watermark, text"
    if scenario and scenario.get("negative_prompt"):
        negative += ", " + scenario["negative_prompt"]
    if payload.negative_prompt.strip():
        negative += ", " + payload.negative_prompt.strip()

    card = {
        "name": data["name"],
        "age": data.get("age", "adult"),
        "build": build,
        "voice": register,
        "tics": tics[:12],
        "kinks": [],
        "limits": [],
        "register": register or "consistent character identity and natural expression",
        "prefix": model["prefix"],
        "negative": negative
    }
    card_path = folder / "generation-card.json"
    card_path.write_text(json.dumps(card, indent=2, ensure_ascii=False))

    reference_paths = []
    if len(payload.reference_images) > 12:
        raise HTTPException(400, "Maximum 12 reference images")
    if len(payload.reference_image_names) not in {0, len(payload.reference_images)}:
        raise HTTPException(400, "Reference image names must match the uploaded image count")
    reference_dir = folder / "references"
    for index, encoded in enumerate(payload.reference_images):
        try:
            content = base64.b64decode(encoded.split(",")[-1], validate=True)
        except Exception:
            raise HTTPException(400, f"Reference image {index + 1} is not valid base64")
        if not content or len(content) > 20 * 1024 * 1024:
            raise HTTPException(413, f"Reference image {index + 1} is empty or exceeds 20 MB")
        original = Path(payload.reference_image_names[index] if payload.reference_image_names else f"reference-{index + 1}.png").name
        suffix = Path(original).suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(400, f"Unsupported reference image type: {suffix or 'unknown'}")
        reference_dir.mkdir(parents=True, exist_ok=True)
        destination = reference_dir / (f"reference-{index + 1}-" + uuid.uuid4().hex[:8] + suffix)
        destination.write_bytes(content)
        reference_paths.append(str(destination))
    if scenario:
        scenario_thumbnail = THUMBNAIL_ROOT / (scenario["id"] + ".png")
        if scenario_thumbnail.is_file():
            reference_paths.insert(0, str(scenario_thumbnail))
    if len(reference_paths) > 12:
        raise HTTPException(400, "Maximum 12 reference images including the selected scenario thumbnail")

    face = None
    if payload.face_filename:
        candidate = (folder / "dataset" / ("10_" + data["trigger_token"]) /
                     Path(payload.face_filename).name)
        if not candidate.is_file():
            raise HTTPException(404, "Requested face image is not in this character's dataset")
        face = str(candidate)
    elif (style in {"ultra_realistic", "cinematic_realism", "realistic", "photorealistic", "semi_realistic"}
          and data.get("identity_image")
          and Path(data["identity_image"]).is_file()):
        face = data["identity_image"]

    ratios = {
        "1:1": (1024, 1024), "4:5": (896, 1152), "5:4": (1152, 896),
        "2:3": (832, 1216), "3:2": (1216, 832),
        "9:16": (768, 1344), "16:9": (1344, 768)
    }
    width, height = ratios[payload.aspect_ratio]
    beats = payload.beats if payload.beats is not None else (3 if payload.kind == "video" else 1)
    if beats < 1 or beats > 12:
        raise HTTPException(400, "beats must be between 1 and 12")
    if payload.kind == "video":
        beats = min(beats, 3)

    spec = {
        "kind": payload.kind,
        "card": str(card_path),
        "base": payload.base,
        "beats": beats,
        "seed": payload.seed,
        "w": width,
        "h": height,
        "aspect_ratio": payload.aspect_ratio,
        "face": face,
        "reference_images": reference_paths,
        "swap_weight": max(0.3, min(1.0, payload.swap_weight)),
        "detail": style in {"ultra_realistic", "cinematic_realism", "realistic", "photorealistic", "semi_realistic"}
    }

    try:
        from rig.app import jobs, vol
        from rig.pipeline import run_job
        job_id = uuid.uuid4().hex[:12]
        jobs[job_id] = {
            "state": "queued",
            "stages": [],
            "kind": payload.kind,
            "character_id": character_id,
            "character_name": data["name"],
            "base": payload.base
        }
        try:
            vol.commit()
        except Exception:
            pass
        run_job.spawn(job_id, spec)
    except Exception as error:
        raise HTTPException(500, "Could not queue generation: " + str(error)[:300])

    return {
        "job": job_id,
        "state": "queued",
        "character_id": character_id,
        "character": data["name"],
        "kind": payload.kind,
        "base": payload.base,
        "beats": beats,
        "aspect_ratio": payload.aspect_ratio,
        "identity_applied": bool(face)
    }


@router.get("/{character_id}/jobs/{job_id}")
def character_job_status(character_id: str, job_id: str):
    read_character(character_id)
    from rig.app import jobs
    record = jobs.get(job_id)
    if not record or record.get("character_id") != character_id:
        raise HTTPException(404, "Character generation job not found")
    return {"job": job_id, **record}


@router.get("/{character_id}/jobs/{job_id}/artifacts/{index}")
def character_job_artifact(character_id: str, job_id: str, index: int):
    read_character(character_id)
    from rig.app import jobs, OUT
    record = jobs.get(job_id)
    if not record or record.get("character_id") != character_id:
        raise HTTPException(404, "Character generation job not found")
    artifacts = record.get("artifacts", [])
    if index < 0 or index >= len(artifacts):
        raise HTTPException(404, "Artifact not found")
    target = Path(artifacts[index]).resolve()
    output_root = Path(OUT, job_id).resolve()
    if output_root not in target.parents or not target.is_file():
        raise HTTPException(404, "Artifact file is unavailable")
    suffix = target.suffix.lower()
    media_type = {
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".mp4": "video/mp4", ".webm": "video/webm"
    }.get(suffix, "application/octet-stream")
    return FileResponse(target, media_type=media_type, filename=target.name)
