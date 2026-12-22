import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from backend.config import settings
from backend.services.supabase_store import insert_prediction


_log_lock = Lock()


def prediction_log_entry(result: dict) -> dict:
    """Keep only screening metadata, with no single diagnosis for ambiguous scans."""
    fields = (
        "prediction_id", "status", "predicted_class", "readable_label",
        "confidence", "confidence_level", "uncertain", "count",
    )
    cards = result["predictions"]
    single = cards[0] if not result["uncertain"] and len(cards) == 1 else None
    return {
        **{key: result[key] for key in fields},
        "crop_name": single["plant"] if single else None,
        "disease_name": single["disease"] if single and not single["is_healthy"] else None,
        "is_healthy": single["is_healthy"] if single else None,
        "matches": [
            {
                "raw_class": card["raw_class"],
                "confidence": card["confidence_score"],
                "is_healthy": card["is_healthy"],
            }
            for card in cards
        ],
    }


def save_prediction_log(payload: dict, store: Path):
    if settings.storage_backend == "supabase":
        return insert_prediction(payload)
    store.parent.mkdir(parents=True, exist_ok=True)
    record = dict(payload)
    record["timestamp"] = datetime.now(timezone.utc).isoformat()
    with _log_lock, store.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
