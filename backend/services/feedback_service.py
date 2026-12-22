import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from backend.config import settings
from backend.services.supabase_store import FeedbackConflict, insert_feedback

_feedback_lock = Lock()


def _find_record(path: Path, field: str, value: str):
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as records:
        for line in records:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError as exc:
                raise OSError("Invalid local history") from exc
            if isinstance(record, dict) and record.get(field) == value:
                return record
    return None


def save_feedback(payload: dict, store: Path):
    if settings.storage_backend == "supabase":
        return insert_feedback(payload)
    store.parent.mkdir(parents=True, exist_ok=True)
    scan_id = payload["image_id"]
    # Local development uses one server process. Supabase enforces uniqueness in SQL.
    with _feedback_lock:
        scan = _find_record(settings.prediction_store, "prediction_id", scan_id)
        if not scan or _find_record(store, "image_id", scan_id):
            raise FeedbackConflict()
        record = {**payload, "crop": scan.get("crop_name"),
                  "predicted_class": scan.get("predicted_class"),
                  "timestamp": datetime.now(timezone.utc).isoformat()}
        with store.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
