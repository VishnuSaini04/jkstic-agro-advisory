from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, UUID4, field_validator, model_validator


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    image_id: UUID4
    # Older clients may supply these. The stored scan is authoritative.
    crop: str | None = Field(default=None, max_length=128, exclude=True)
    location: str | None = Field(default=None, max_length=120)
    predicted_class: str | None = Field(default=None, max_length=200, exclude=True)
    user_feedback: Literal["correct", "incorrect", "unsure", "other"]
    suggested_correction: str | None = Field(default=None, max_length=160)
    remarks: str | None = Field(default=None, max_length=500)

    @field_validator("location", "remarks", "suggested_correction")
    @classmethod
    def optional_text(cls, value):
        if value and "\x00" in value:
            raise ValueError("Invalid text")
        return value or None

    @model_validator(mode="after")
    def check_rating(self):
        if self.suggested_correction and self.user_feedback != "incorrect":
            raise ValueError("Corrections apply only to incorrect ratings.")
        if self.user_feedback == "other" and not self.remarks:
            raise ValueError("Please describe your feedback.")
        return self
