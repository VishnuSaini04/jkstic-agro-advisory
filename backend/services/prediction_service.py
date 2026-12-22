from uuid import uuid4

import predictor

# The original detector owns the only model pair and Grad-CAM hooks.
class_names = predictor.idx_to_class
models = predictor.models
model_status = predictor.model_status


class PredictionRejected(ValueError):
    """Keep the detector's rejection details for the original result cards."""

    def __init__(self, result: dict):
        super().__init__(result["message"])
        self.result = result


def predict_image(content: bytes) -> dict:
    result = predictor.predict(content)
    if result["status"] in {"error", "rejected"}:
        raise PredictionRejected(result)
    # One identifier for the entire screening, including all its matching regions.
    result["prediction_id"] = str(uuid4())
    result["disclaimer"] = "AI-assisted screening only. Field validation and expert confirmation are recommended."
    return result
