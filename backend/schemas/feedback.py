from typing import Literal

from pydantic import BaseModel, Field


class FeedbackIn(BaseModel):
    image_id: str = Field(min_length=1, max_length=64)
    crop: str = Field(max_length=128)
    location: str | None = Field(default=None, max_length=120)
    predicted_class: str = Field(max_length=200)
    user_feedback: Literal["correct", "incorrect", "unsure", "other"]
    expert_label: str | None = Field(default=None, max_length=200)
    remarks: str | None = Field(default=None, max_length=500)
