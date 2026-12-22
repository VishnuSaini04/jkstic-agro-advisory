import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock


_log_lock = Lock()


def prediction_log_entry(result: dict) -> dict:
    """Allow only screening metadata into the local history."""
    fields = (
        "prediction_id", "status", "predicted_class", "readable_label",
        "confidence", "confidence_level", "uncertain", "count",
    )
    return {
        **{key: result[key] for key in fields},
        "matches": [
            {
                "raw_class": card["raw_class"],
                "confidence": card["confidence_score"],
                "is_healthy": card["is_healthy"],
            }
            for card in result["predictions"]
        ],
    }


def save_prediction_log(payload: dict, store: Path):
    store.parent.mkdir(parents=True, exist_ok=True)
    record = dict(payload)
    record["timestamp"] = datetime.now(timezone.utc).isoformat()
    with _log_lock, store.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
