"""Write the two server-owned record types through the Supabase Data API."""

import logging
from typing import Literal

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)


class StorageUnavailable(Exception):
    """No confirmed database write. Never include response bodies or credentials."""


class FeedbackConflict(Exception):
    """The scan is absent or already has a rating."""


class CorrectionColumnMissing(Exception):
    """PostgREST rejected this column before inserting the row."""


def _insert(table: Literal["predictions", "feedback"], row: dict) -> None:
    try:
        response = httpx.post(
            f"{settings.supabase_url}/rest/v1/{table}",
            headers={
                "apikey": settings.supabase_key.get_secret_value(),
                "Prefer": "return=minimal",
            },
            json=row,
            timeout=httpx.Timeout(5.0, connect=3.0),
            follow_redirects=False,
            trust_env=False,
        )
    except httpx.HTTPError as exc:
        logger.warning("Supabase insert into %s failed (%s)", table, type(exc).__name__)
        raise StorageUnavailable("Supabase request failed") from None
    if table == "feedback" and response.status_code == 409:
        raise FeedbackConflict()
    if response.status_code != 201:
        try:
            error = response.json()
        except ValueError:
            error = None
        code = error.get("code") if isinstance(error, dict) else None
        if (table == "feedback" and "suggested_correction" in row
                and response.status_code == 400 and code == "PGRST204"
                and "suggested_correction" in str(error.get("message", ""))):
            logger.warning("Supabase feedback is missing suggested_correction. Check the Step 9 migration.")
            raise CorrectionColumnMissing()
        logger.warning("Supabase insert into %s returned HTTP %s", table, response.status_code)
        raise StorageUnavailable(f"Supabase returned HTTP {response.status_code}")


def insert_prediction(record: dict) -> None:
    # Explicit mapping keeps photos, original filenames and heatmaps out of storage.
    _insert("predictions", {
        "id": record["prediction_id"],
        "crop_name": record["crop_name"],
        "predicted_class": record["predicted_class"],
        "disease_name": record["disease_name"],
        "confidence": record["confidence"],
        "confidence_level": record["confidence_level"],
        "is_healthy": record["is_healthy"],
        "uncertain": record["uncertain"],
        "model_version": settings.model_version,
        "matches": record["matches"],
    })


def insert_feedback(payload: dict) -> str | None:
    # The foreign key identifies the original prediction. Never trust a client to
    # set crop, class, reviewer identity or an expert label on the database row.
    row = {
        "prediction_id": payload["image_id"],
        "feedback_type": payload["user_feedback"],
        "remarks": payload.get("remarks") or None,
        "location": payload.get("location") or None,
    }
    if payload.get("suggested_correction"):
        row["suggested_correction"] = payload["suggested_correction"]
    try:
        _insert("feedback", row)
    except CorrectionColumnMissing:
        # Step 8 databases can preserve the entire suggestion in the comment.
        # Never repeat a write on a timeout or other ambiguous response.
        note = "Suggested correction: " + row.pop("suggested_correction")
        if row["remarks"]:
            note += "\n" + row["remarks"]
        if len(note) > 500:
            raise
        row["remarks"] = note
        _insert("feedback", row)
        return "remarks"
