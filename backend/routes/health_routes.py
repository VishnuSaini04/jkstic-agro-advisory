from datetime import datetime, timezone
from fastapi import APIRouter
from backend.config import settings
from backend.services.prediction_service import model_status

router = APIRouter()


@router.get('/health')
def health():
    return {
        'status': 'ok',
        'message': 'Plant Disease Detector is running',
        'model_status': model_status,
        'storage_backend': settings.storage_backend,
        'version': settings.version,
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }
