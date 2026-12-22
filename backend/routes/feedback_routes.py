from fastapi import APIRouter, HTTPException
from backend.schemas.feedback import FeedbackIn
from backend.services.feedback_service import save_feedback
from backend.services.supabase_store import FeedbackConflict, StorageUnavailable
from backend.config import settings

router = APIRouter()


@router.post('/feedback')
def feedback(data: FeedbackIn):
    try:
        save_feedback(data.model_dump(), settings.feedback_store)
    except FeedbackConflict:
        raise HTTPException(409, "This scan is unavailable or already has feedback.") from None
    except (OSError, StorageUnavailable):
        raise HTTPException(503, "Could not confirm feedback storage. Please try again.") from None
    return {'status': 'saved'}
