import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from backend.config import settings
from backend.services.supabase_store import insert_feedback

_feedback_lock = Lock()


def save_feedback(payload: dict, store: Path):
    if settings.storage_backend == "supabase":
        return insert_feedback(payload)
    store.parent.mkdir(parents=True, exist_ok=True)
    record = {**payload, "timestamp": datetime.now(timezone.utc).isoformat()}
    with _feedback_lock, store.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
