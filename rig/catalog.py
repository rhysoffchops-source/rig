import json
import os
import shutil
from pathlib import Path

from rig.app import app, image, vol, VOL, OUT, jobs
from rig.engine import Engine

CATALOG_FILE = Path(__file__).resolve().parent / "definitions" / "catalog.json"
THUMB_ROOT = Path("/vol/characters/_library/scenario-thumbnails")


@app.function(image=image, volumes={VOL: vol}, timeout=14400, scaledown_window=60)
def generate_catalog_thumbnails(job_id: str):
    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    THUMB_ROOT.mkdir(parents=True, exist_ok=True)
    engine = Engine()
    total = sum(len(category["scenarios"]) for category in catalog["categories"])
    completed = 0
    skipped = 0
    jobs[job_id] = {"state": "running", "kind": "catalog_thumbnails", "total": total,
                    "completed": 0, "skipped": 0, "stages": []}
    try:
        for category in catalog["categories"]:
            for scenario in category["scenarios"]:
                filename = scenario["id"] + ".png"
                destination = THUMB_ROOT / filename
                if False:
                    skipped += 1
                    completed += 1
                    continue
                prompt = (
                    scene_prompt(category, scenario) +
                    "single adult fictional subject, clear readable silhouette, no text or watermark."
                )[:1800]
                files = engine.still.remote(
                    job_id, "chroma", prompt,
                    scenario.get("negative_prompt", "low quality, blur, text, watermark"),
                    840000 + int(category["id"]) * 100 + int(scenario["index"]), 512, 512
                )
                if not files:
                    raise RuntimeError("Comfy returned no thumbnail for " + scenario["id"])
                descriptor = files[0]
                name = descriptor.get("filename", "") if isinstance(descriptor, dict) else str(descriptor)
                subfolder = descriptor.get("subfolder", "") if isinstance(descriptor, dict) else ""
                candidates = [Path(OUT) / "raw" / subfolder / name, Path(OUT) / subfolder / name]
                source = next((path for path in candidates if path.is_file()), None)
                if source is None:
                    try:
                        vol.reload()
                    except Exception:
                        pass
                    source = next((path for path in candidates if path.is_file()), None)
                if source is None:
                    raise FileNotFoundError("Comfy output missing from rig-vol: " + name)
                shutil.copy2(source, destination)
                if destination.stat().st_size < 1024:
                    raise RuntimeError("Generated thumbnail is unexpectedly small: " + filename)
                _commit()
                completed += 1
                if completed % 3 == 0 or completed == total:
                    jobs[job_id] = {"state": "running", "kind": "catalog_thumbnails",
                                    "total": total, "completed": completed,
                                    "skipped": skipped, "current": filename}
        _commit()
        jobs[job_id] = {"state": "done", "kind": "catalog_thumbnails", "total": total,
                        "completed": completed, "skipped": skipped,
                        "generated": completed - skipped, "directory": str(THUMB_ROOT)}
        return jobs[job_id]
    except Exception as error:
        jobs[job_id] = {"state": "failed", "kind": "catalog_thumbnails", "total": total,
                        "completed": completed, "skipped": skipped, "error": str(error)[:1000]}
        _commit()
        raise

ACTS = json.loads((Path(__file__).resolve().parent / "definitions" / "acts.json").read_text(encoding="utf-8"))

DIRECTIONS = [
    "on her back, three-quarter overhead",
    "on all fours, hips toward camera",
    "kneeling upright, thighs apart",
    "back flat against a wall, one knee raised",
    "straddling, hips pressed down",
    "bent forward at the hips, taken from behind",
    "seated and leaning back on her hands, legs open",
    "on her side, top leg drawn up over the lower",
]

SUFFIX = "ultra realistic photo, 35mm, natural skin texture, visible pores, soft directional light, no text, no watermark"


def scene_prompt(category, scenario):
    act = ACTS.get(str(category.get("id")), "nude, explicit sex")
    index = int(scenario.get("index", 1) or 1)
    return f"{act}, {DIRECTIONS[(index - 1) % len(DIRECTIONS)]}, nude, {SUFFIX}"


def _commit(tries=6):
    import time as _t
    for _ in range(tries):
        try:
            try:
                vol.commit()
            except Exception:
                pass
            return True
        except Exception:
            _t.sleep(3)
    return False
