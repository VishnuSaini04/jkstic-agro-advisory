import numpy as np
import torch

from ml.class_names import readable_label
from ml.confidence import confidence_level
from ml.disease_advisory import advisory_for_label
from ml.model_loader import PlantModels
from ml.preprocessing import gate_transform


NON_LEAF_THRESHOLD = 0.70


@torch.inference_mode()
def non_leaf_probability(models: PlantModels, rgb: np.ndarray) -> float:
    inputs = gate_transform(image=rgb)["image"].unsqueeze(0).to(models.device)
    # Rejection Model.ipynb maps leaf to 0 and non_leaf to 1.
    return models.leaf_gate(inputs).softmax(dim=1)[0, 1].item()


def ranked_labels(probs: torch.Tensor, classes: list[str]) -> list[dict]:
    """Rank alternatives within a single image region, preserving class order for ties."""
    indices = probs.argsort(descending=True, stable=True)[:3]
    return [
        {"class": classes[i], "readable_label": readable_label(classes[i]), "confidence": score}
        for i, score in zip(indices.tolist(), probs[indices].tolist())
    ]


def summarize_prediction(
    probs: torch.Tensor, classes: list[str], low_threshold: float = 0.70,
    high_threshold: float = 0.85, *, multiple_matches: bool = False,
) -> dict:
    """Use the winning patch's existing scores for the API's ranked labels."""
    top3 = ranked_labels(probs, classes)
    pred_class = top3[0]["class"]
    conf = top3[0]["confidence"]
    level = confidence_level(conf, low_threshold, high_threshold)
    uncertain = level == "Low"
    return {
        "predicted_class": pred_class,
        "readable_label": top3[0]["readable_label"],
        "confidence": conf,
        "confidence_level": level,
        "top_3": top3,
        "advisory": advisory_for_label(pred_class, uncertain=uncertain, multiple_matches=multiple_matches),
        "uncertain": uncertain,
    }
