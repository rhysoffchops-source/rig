import json
import os
import shutil
from pathlib import Path

from rig.app import app, image, vol, VOL, OUT, jobs

CATALOG_FILE = Path(__file__).resolve().parent / "definitions" / "catalog.json"
THUMB_ROOT = Path("/vol/characters/_library/scenario-thumbnails")


@app.function(image=image, volumes={VOL: vol}, timeout=14400, scaledown_window=60)
def generate_catalog_thumbnails(job_id: str):
    from rig.engine import Engine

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
                if destination.is_file() and destination.stat().st_size > 0:
                    skipped += 1
                    completed += 1
                    continue
                prompt = (
                    scenario["prompt"] + " Create a polished editorial contact-sheet thumbnail, "
                    "single adult fictional subject, clear readable silhouette, no text or watermark."
                )[:1800]
                files = engine.still.remote(
                    job_id, "lustify", prompt,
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
                    vol.reload()
                    source = next((path for path in candidates if path.is_file()), None)
                if source is None:
                    raise FileNotFoundError("Comfy output missing from rig-vol: " + name)
                shutil.copy2(source, destination)
                if destination.stat().st_size < 1024:
                    raise RuntimeError("Generated thumbnail is unexpectedly small: " + filename)
                vol.commit()
                completed += 1
                if completed % 3 == 0 or completed == total:
                    jobs[job_id] = {"state": "running", "kind": "catalog_thumbnails",
                                    "total": total, "completed": completed,
                                    "skipped": skipped, "current": filename}
        vol.commit()
        jobs[job_id] = {"state": "done", "kind": "catalog_thumbnails", "total": total,
                        "completed": completed, "skipped": skipped,
                        "generated": completed - skipped, "directory": str(THUMB_ROOT)}
        return jobs[job_id]
    except Exception as error:
        jobs[job_id] = {"state": "failed", "kind": "catalog_thumbnails", "total": total,
                        "completed": completed, "skipped": skipped, "error": str(error)[:1000]}
        vol.commit()
        raise
