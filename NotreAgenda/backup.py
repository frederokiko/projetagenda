import json
from datetime import datetime

def export_backup(db, path):
    payload = {"app": "Notre Agenda", "version": 1,
               "exported_at": datetime.now().isoformat(),
               "data": db.all_tables()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

def import_backup(db, path):
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if payload.get("app") != "Notre Agenda" or "data" not in payload:
        raise ValueError("Ce fichier n'est pas une sauvegarde Notre Agenda valide.")
    db.restore_tables(payload["data"])
