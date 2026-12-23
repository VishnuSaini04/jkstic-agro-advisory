import logging
from datetime import datetime, timezone
from threading import BoundedSemaphore

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.services.advisory_service import add_report_notes
from backend.schemas.common import PredictionError, PredictResponse
from backend.services.prediction_log_service import prediction_log_entry, save_prediction_log
from backend.services.prediction_service import PredictionRejected, class_names, predict_image
from backend.services.supabase_store import StorageUnavailable


router = APIRouter()
logger = logging.getLogger(__name__)
# One running scan and up to three waiting uploads per application process.
_scan_slots = BoundedSemaphore(4)


@router.get('/classes')
def classes():
    return {'classes': class_names}


def upload_error(message: str, code: int = 400, *, gate_confidence: str | None = None):
    # The website reads message, while API clients expect detail.
    error = PredictionError(
        status="rejected" if gate_confidence is not None else "error",
        message=message,
        detail=message,
        gate_confidence=gate_confidence,
    )
    return JSONResponse(status_code=code, content=error.model_dump(exclude_none=True))


@router.post(
    "/predict",
    response_model=PredictResponse,
    response_model_exclude_unset=True,
    responses={code: {"model": PredictionError} for code in (400, 413, 422, 503)},
)
def predict(file: UploadFile = File(...)):
    if file.content_type not in {'image/jpeg', 'image/png', 'image/jpg', 'image/webp'}:
        return upload_error('Only JPG, PNG and WebP images are supported.')
    if not _scan_slots.acquire(blocking=False):
        busy = upload_error("All scan slots are busy. Please try again in a few seconds.", 503)
        busy.headers["Retry-After"] = "3"
        return busy
    try:
        payload = file.file.read(settings.max_upload_bytes + 1)
        if not payload:
            return upload_error('Uploaded file is empty. Please try again.')
        if len(payload) > settings.max_upload_bytes:
            limit = settings.max_upload_bytes / (1024 * 1024)
            return upload_error(f'File too large. Max upload size is {limit:g} MB.', 413)
        result = predict_image(payload)
    except PredictionRejected as exc:
        return upload_error(str(exc), gate_confidence=exc.result.get("gate_confidence"))
    finally:
        _scan_slots.release()

    result["screened_at"] = datetime.now(timezone.utc).isoformat()
    try:
        add_report_notes(result["predictions"])
    except (OSError, ValueError):
        logger.warning("Field practices unavailable for report")
    try:
        save_prediction_log(prediction_log_entry(result), settings.prediction_store)
        result["history_saved"] = True
    except (OSError, StorageUnavailable) as exc:
        # A temporary storage problem should not discard a completed screening.
        result["history_saved"] = False
        logger.warning("Could not log prediction %s (%s)", result["prediction_id"], type(exc).__name__)
    return result
