from fastapi import APIRouter
from backend.schemas.feedback import FeedbackIn
from backend.services.feedback_service import save_feedback
from backend.config import settings

router = APIRouter()


@router.post('/feedback')
def feedback(data: FeedbackIn):
    save_feedback(data.model_dump(), settings.feedback_store)
    return {'status': 'saved'}
