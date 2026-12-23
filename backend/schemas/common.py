from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, UUID4


Score = Annotated[float, Field(ge=0, le=1)]
ConfidenceLevel = Literal["Low", "Moderate", "High"]


class TopPred(BaseModel):
    class_name: str = Field(alias="class")
    readable_label: str
    confidence: Score


class DiseaseSolution(BaseModel):
    common_name: str
    cause: str | None
    severity: str
    symptoms: str
    organic_treatment: list[str]
    chemical_treatment: list[str]
    prevention: list[str]
    recovery_time: str | None
    spread_risk: str


class PredictionCard(BaseModel):
    field_practice: str | None = None
    plant: str
    disease: str
    raw_class: str
    confidence: str = Field(description="Percentage formatted for the original website.")
    confidence_score: Score
    confidence_level: ConfidenceLevel
    top_3: list[TopPred] = Field(min_length=3, max_length=3)
    is_healthy: bool
    heatmap: str
    coords: tuple[int, int, int, int] = Field(description="x, y, width, height in the resized image.")
    solution: DiseaseSolution


class PredictResponse(BaseModel):
    prediction_id: UUID4
    screened_at: datetime
    history_saved: bool
    status: Literal["success", "uncertain"]
    message: str | None = None
    predicted_class: str
    readable_label: str
    confidence: Score = Field(description="Highest regional model score. Accuracy has not been calibrated.")
    confidence_level: ConfidenceLevel
    uncertain: bool
    top_3: list[TopPred] = Field(min_length=3, max_length=3)
    advisory: dict[str, str]
    disclaimer: str
    multi_leaf: bool = Field(description="Legacy flag for multiple distinct labels. Does not count leaves.")
    count: int = Field(ge=0)
    predictions: list[PredictionCard]


class PredictionError(BaseModel):
    status: Literal["error", "rejected"]
    message: str
    detail: str
    gate_confidence: str | None = None
