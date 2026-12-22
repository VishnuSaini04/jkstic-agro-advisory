from pydantic import BaseModel


class FeedbackIn(BaseModel):
    image_id: str
    crop: str
    location: str
    predicted_class: str
    user_feedback: str
    expert_label: str | None = None
    remarks: str | None = None
