import json
from datetime import datetime, timezone
from pathlib import Path


def save_feedback(payload: dict, store: Path):
    store.parent.mkdir(parents=True, exist_ok=True)
    payload["timestamp"] = datetime.now(timezone.utc).isoformat()
    with store.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
