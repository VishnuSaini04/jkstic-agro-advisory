import os
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)
    app_name: str = "JKSTIC Agro-Advisory API"
    app_env: Literal["development", "production"] = "development"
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
    storage_backend: Literal["local", "supabase"] = "local"
    supabase_url: str = ""
    supabase_key: SecretStr = Field(default=SecretStr(""), exclude=True, repr=False)
    model_version: str | None = None

    @classmethod
    def from_environment(cls):
        backend = os.getenv("STORAGE_BACKEND", "local").strip().lower()
        options = {}
        if backend == "supabase":
            options["supabase_url"] = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
            options["supabase_key"] = os.getenv("SUPABASE_KEY", "").strip()
        return cls(
            app_env=os.getenv("APP_ENV", "development").strip().lower(),
            storage_backend=backend,
            model_version=os.getenv("MODEL_VERSION") or None,
            **options,
        )

    @model_validator(mode="after")
    def check_database(self):
        if self.app_env == "production" and self.storage_backend != "supabase":
            raise ValueError("Production requires STORAGE_BACKEND=supabase.")
        if self.storage_backend == "supabase":
            # Never forward the backend key to an arbitrary hostname or URL path.
            if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", self.supabase_url):
                raise ValueError("Set SUPABASE_URL to the hosted HTTPS project URL.")
            if not re.fullmatch(r"sb_secret_[A-Za-z0-9_-]+", self.supabase_key.get_secret_value()):
                raise ValueError("Set SUPABASE_KEY to a server-side Supabase secret key.")
        return self


settings = Settings.from_environment()
