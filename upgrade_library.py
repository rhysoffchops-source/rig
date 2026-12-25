from pathlib import Path

p = Path("studio.py")
s = p.read_text()

old = 'OUTDIR = "/tmp/out"'
new = '''OUTDIR = "/vol/library/files"
DB_PATH = "/vol/library/library.db"

def library_db():
    import sqlite3
    os.makedirs(OUTDIR, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS generations (
            id TEXT PRIMARY KEY,
            parent_id TEXT,
            created_at TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'image',
            prompt TEXT NOT NULL,
            settings TEXT NOT NULL,
            references_json TEXT NOT NULL,
            filename TEXT NOT NULL,
            deleted INTEGER NOT NULL DEFAULT 0
        )
    """)
    db.commit()
    return db

def save_generation(prompt, filename, refs=None, parent_id=None,
                    settings=None, kind="image"):
    import uuid, json, datetime
    record_id = str(uuid.uuid4())
    db = library_db()
    db.execute("""
        INSERT INTO generations
        (id,parent_id,created_at,kind,prompt,settings,references_json,filename)
        VALUES (?,?,?,?,?,?,?,?)
    """, (
        record_id, parent_id,
        datetime.datetime.now(datetime.timezone.utc).isoformat(),
        kind, prompt, json.dumps(settings or {}),
        json.dumps(refs or []), filename
    ))
    db.commit()
    db.close()
    vol.commit()
    return record_id
'''
if s.count(old) != 1:
    raise SystemExit("Expected one OUTDIR declaration; source unchanged.")
s = s.replace(old, new)

marker = '''    @w.get("/health")
    def health():
        return JSONResponse({"status": "ok"})
'''
addition = marker + '''
    @w.get("/library")
    def library(limit: int = 100, offset: int = 0):
        import json
        db = library_db()
        rows = db.execute("""
            SELECT * FROM generations WHERE deleted=0
            ORDER BY created_at DESC LIMIT ? OFFSET ?
        """, (max(1, min(limit, 200)), max(0, offset))).fetchall()
        db.close()
        return JSONResponse([{
            "id": r["id"], "parent_id": r["parent_id"],
            "created_at": r["created_at"], "kind": r["kind"],
            "prompt": r["prompt"], "settings": json.loads(r["settings"]),
            "references": json.loads(r["references_json"]),
            "url": "/img/" + r["filename"]
        } for r in rows])

    @w.get("/library/{record_id}")
    def generation_detail(record_id: str):
        import json
        db = library_db()
        row = db.execute(
            "SELECT * FROM generations WHERE id=? AND deleted=0",
            (record_id,)
        ).fetchone()
        db.close()
        if not row:
            return JSONResponse({"error": "Generation not found"}, status_code=404)
        return JSONResponse({
            "id": row["id"], "parent_id": row["parent_id"],
            "created_at": row["created_at"], "kind": row["kind"],
            "prompt": row["prompt"], "settings": json.loads(row["settings"]),
            "references": json.loads(row["references_json"]),
            "url": "/img/" + row["filename"]
        })

    @w.get("/library/{record_id}/history")
    def generation_history(record_id: str):
        import json
        db = library_db()
        rows = db.execute("""
            WITH RECURSIVE lineage(id,parent_id,created_at,kind,prompt,settings,
                                   references_json,filename,deleted) AS (
                SELECT id,parent_id,created_at,kind,prompt,settings,
                       references_json,filename,deleted
                FROM generations WHERE id=?
                UNION ALL
                SELECT g.id,g.parent_id,g.created_at,g.kind,g.prompt,g.settings,
                       g.references_json,g.filename,g.deleted
                FROM generations g JOIN lineage l ON g.id=l.parent_id
            )
            SELECT * FROM lineage WHERE deleted=0 ORDER BY created_at ASC
        """, (record_id,)).fetchall()
        db.close()
        return JSONResponse([{
            "id": r["id"], "parent_id": r["parent_id"],
            "created_at": r["created_at"], "kind": r["kind"],
            "prompt": r["prompt"], "settings": json.loads(r["settings"]),
            "references": json.loads(r["references_json"]),
            "url": "/img/" + r["filename"]
        } for r in rows])

    @w.delete("/library/{record_id}")
    def delete_generation(record_id: str):
        db = library_db()
        cur = db.execute(
            "UPDATE generations SET deleted=1 WHERE id=? AND deleted=0",
            (record_id,)
        )
        db.commit()
        db.close()
        vol.commit()
        if not cur.rowcount:
            return JSONResponse({"error": "Generation not found"}, status_code=404)
        return JSONResponse({"deleted": record_id})
'''
if s.count(marker) != 1:
    raise SystemExit("Expected health endpoint marker; source unchanged.")
s = s.replace(marker, addition)

old_save = '''        out = os.path.join(OUTDIR, os.path.basename(image["filename"]))
        with open(out, "wb") as f:
            f.write(image_data)
'''
new_save = '''        safe_name = os.path.basename(image["filename"])
        out = os.path.join(OUTDIR, safe_name)
        with open(out, "wb") as f:
            f.write(image_data)
        vol.commit()
'''
if s.count(old_save) != 1:
    raise SystemExit("Expected image-save block; source unchanged.")
s = s.replace(old_save, new_save)

old_return = '''        return {"url": "/img/" + files[0]["filename"]}
'''
new_return = '''        record_id = save_generation(
            prompt=payload.get("prompt", ""),
            filename=safe_name,
            refs=payload.get("reference_metadata", []),
            parent_id=payload.get("parent_id"),
            settings={"seed": seed, "steps": 28, "cfg": 4.0,
                      "denoise": dn, "width": 832, "height": 1216},
            kind="image"
        )
        return {"id": record_id, "url": "/img/" + safe_name}
'''
if s.count(old_return) != 1:
    raise SystemExit("Expected generation return; source unchanged.")
s = s.replace(old_return, new_return)

old_img = '''    @w.get("/img/{name}")
    def img(name: str):
        return FileResponse(os.path.join(OUTDIR, name))
'''
new_img = '''    @w.get("/img/{name}")
    def img(name: str):
        from pathlib import Path
        safe = Path(name).name
        target = os.path.join(OUTDIR, safe)
        if not os.path.isfile(target):
            return JSONResponse({"error": "File not found"}, status_code=404)
        return FileResponse(target)
'''
if s.count(old_img) != 1:
    raise SystemExit("Expected image route; source unchanged.")
s = s.replace(old_img, new_img)

p.write_text(s)
print("Persistent library backend installed.")
print("Updated bytes:", len(s.encode()))
