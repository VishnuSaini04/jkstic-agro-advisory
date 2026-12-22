from fastapi import APIRouter, HTTPException
from backend.schemas.feedback import FeedbackIn
from backend.services.feedback_service import save_feedback
from backend.services.supabase_store import CorrectionColumnMissing, FeedbackConflict, StorageUnavailable
from backend.config import settings

router = APIRouter()


@router.post('/feedback')
def feedback(data: FeedbackIn):
    try:
        saved_in = save_feedback(data.model_dump(mode="json", exclude_none=True), settings.feedback_store)
    except CorrectionColumnMissing:
        raise HTTPException(422, "Please shorten the comments or wait for the correction field update.") from None
    except FeedbackConflict:
        raise HTTPException(409, "This scan is unavailable or already has feedback.") from None
    except (OSError, StorageUnavailable):
        raise HTTPException(503, "Could not confirm feedback storage. Please try again.") from None
    if saved_in == "remarks":
        return {'status': 'saved', 'correction_saved_in': 'remarks'}
    return {'status': 'saved'}
