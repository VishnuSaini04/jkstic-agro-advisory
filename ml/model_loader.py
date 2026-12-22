from dataclasses import dataclass
from pathlib import Path

import timm
import torch
from torch import nn
from torchvision.models import mobilenet_v2


@dataclass(frozen=True)
class PlantModels:
    classifier: nn.Module
    leaf_gate: nn.Module
    device: torch.device


def _restore(model: nn.Module, checkpoint: Path, device: torch.device) -> nn.Module:
    # Both training notebooks saved state_dicts. Check every key and tensor shape.
    weights = torch.load(checkpoint, map_location="cpu", weights_only=True)
    try:
        model.load_state_dict(weights, strict=True)
    except RuntimeError as exc:
        raise RuntimeError(f"Incompatible model weights in {checkpoint}: {exc}") from exc
    return model.to(device).eval()


def load_model(path: Path, *, num_classes: int = 43) -> tuple[PlantModels, str]:
    """Load the disease classifier and its sibling leaf gate at app startup."""
    gate_path = path.with_name("leaf_gate.pth")
    for checkpoint in (path, gate_path):
        if not checkpoint.is_file():
            raise FileNotFoundError(f"Required model checkpoint is missing: {checkpoint}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    classifier = timm.create_model(
        "efficientnet_b2", pretrained=False, num_classes=num_classes
    )
    gate = mobilenet_v2(weights=None)
    gate.classifier[1] = nn.Linear(gate.classifier[1].in_features, 2)

    models = PlantModels(
        classifier=_restore(classifier, path, device),
        leaf_gate=_restore(gate, gate_path, device),
        device=device,
    )
    return models, "loaded"
