from pathlib import Path
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    app_name: str = "JKSTIC Agro-Advisory API"
    version: str = "0.1.0"
    model_path: Path = PROJECT_ROOT / "models/best_model.pth"
    class_names_path: Path = PROJECT_ROOT / "class_names.json"
    solutions_path: Path = PROJECT_ROOT / "solutions.json"
    feedback_store: Path = PROJECT_ROOT / "backend/database/feedback.jsonl"
    low_confidence_threshold: float = 0.70
    moderate_confidence_threshold: float = 0.85
    max_upload_bytes: int = 5 * 1024 * 1024
    max_image_pixels: int = 20_000_000
    max_image_side: int = 8192
    prediction_store: Path = PROJECT_ROOT / "backend/database/predictions.jsonl"

settings = Settings()
