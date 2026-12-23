import json
import cv2
import torch
import base64
import io
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from backend.config import settings
from gradcam import GradCAM
from ml.class_names import load_class_names
from ml.confidence import confidence_level
from ml.model_loader import load_model
from ml.predict import NON_LEAF_THRESHOLD, non_leaf_probability, ranked_labels, summarize_prediction
from ml.preprocessing import gate_transform, val_transform, validate_and_load_image

# ── Load class names ──────────────────────────────────────────────────────────
idx_to_class = load_class_names(settings.class_names_path)
NUM_CLASSES = len(idx_to_class)
print(f"Classes loaded: {NUM_CLASSES}")

# ── Load solutions ────────────────────────────────────────────────────────────
with settings.solutions_path.open(encoding="utf-8") as f:
    SOLUTIONS = json.load(f)
print(f"Solutions loaded: {len(SOLUTIONS)} entries")

# ── Load both models once at startup ─────────────────────────────────────────
models, model_status = load_model(settings.model_path, num_classes=NUM_CLASSES)
main_model = models.classifier
gate_model = models.leaf_gate
device = models.device
main_model.requires_grad_(False)
if device.type == "cpu":
    main_model.to(memory_format=torch.channels_last)
print(f"Predictor running on: {device}")
gradcam    = GradCAM(main_model, target_layer_name="blocks.6")
# Decode, score and capture activations on one worker. This also reuses the
# CPU backend's thread-local buffers across simultaneous HTTP requests.
_inference_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="screening")

PATCH_SIZE = 260
STRIDE = 130
MAX_WINDOWS_PER_AXIS = 4
INFERENCE_BATCH_SIZE = 4


# ── Helpers ───────────────────────────────────────────────────────────────────
def numpy_img_to_base64(img_rgb):
    """Convert numpy (H, W, 3) uint8 → base64 PNG string for frontend."""
    pil_img = Image.fromarray(img_rgb)
    buffer  = io.BytesIO()
    pil_img.save(buffer, format="PNG", compress_level=2)
    b64     = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64}"


def get_solution(raw_class):
    """Fetch treatment solution for a class, with safe fallback."""
    return SOLUTIONS.get(raw_class, {
        "common_name":        raw_class.replace("___", " — ").replace("_", " "),
        "cause":              "Information not available for this class.",
        "severity":           "unknown",
        "symptoms":           "Please consult a local agronomist.",
        "organic_treatment":  [],
        "chemical_treatment": [],
        "prevention":         [],
        "recovery_time":      None,
        "spread_risk":        "Unknown"
    })


def _window_starts(length: int) -> list[int]:
    """Keep roughly half-window spacing on small images and cover both edges on large ones."""
    span = length - PATCH_SIZE
    count = min(MAX_WINDOWS_PER_AXIS, span // STRIDE + 1)
    if count == 1:
        return [span // 2]
    return np.linspace(0, span, num=count, dtype=int).tolist()


def _image_regions(img_rgb: np.ndarray):
    h, w = img_rgb.shape[:2]
    if min(h, w) >= PATCH_SIZE and max(h, w) > PATCH_SIZE:
        for y in _window_starts(h):
            for x in _window_starts(w):
                patch = img_rgb[y:y + PATCH_SIZE, x:x + PATCH_SIZE]
                yield patch, (x, y, PATCH_SIZE, PATCH_SIZE)

    # Always score the entire photo, including small or narrow uploads.
    yield cv2.resize(img_rgb, (PATCH_SIZE, PATCH_SIZE)), (0, 0, w, h)


@torch.inference_mode()
def _classify_regions(regions) -> torch.Tensor:
    """Keep only the class scores between batches. Grad-CAM runs separately."""
    scores = []
    for start in range(0, len(regions), INFERENCE_BATCH_SIZE):
        batch = regions[start:start + INFERENCE_BATCH_SIZE]
        tensors = [val_transform(image=patch)["image"] for patch, _ in batch]
        if device.type == "cpu":
            # Stack the HWC views directly to avoid an extra full batch copy.
            inputs = torch.stack([t.permute(1, 2, 0) for t in tensors]).permute(0, 3, 1, 2)
        else:
            inputs = torch.stack(tensors)
        scores.append(main_model(inputs.to(device)).softmax(dim=1).cpu())
    return torch.cat(scores)


def predict(image_bytes: bytes, conf_threshold: float | None = None):
    if conf_threshold is None:
        conf_threshold = settings.low_confidence_threshold
    return _inference_worker.submit(_predict_bytes, image_bytes, conf_threshold).result()


def _predict_bytes(image_bytes, conf_threshold):
    try:
        image = validate_and_load_image(image_bytes)
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}
    return _predict_rgb(np.asarray(image), conf_threshold)


def _predict_rgb(img_rgb: np.ndarray, conf_threshold: float):
    gate_prob = non_leaf_probability(models, img_rgb)
    if gate_prob > NON_LEAF_THRESHOLD:
        return {
            "status": "rejected",
            "message": "This does not look like a plant leaf.",
            "gate_confidence": f"{gate_prob:.1%}",
        }

    regions = list(_image_regions(img_rgb))
    probs = _classify_regions(regions)
    confs, pred_idxs = probs.max(dim=1)
    # Sort once, then keep the strongest region per label. Overlapping windows
    # can disagree about the same leaf, so these are possible matches.
    order = confs.argsort(descending=True, stable=True).tolist()
    best_by_class = {}
    for i in order:
        if confs[i].item() < conf_threshold:
            break
        best_by_class.setdefault(pred_idxs[i].item(), i)

    multiple_matches = len(best_by_class) > 1
    high_threshold = settings.moderate_confidence_threshold
    summary = summarize_prediction(
        probs[order[0]], idx_to_class, conf_threshold, high_threshold,
        multiple_matches=multiple_matches,
    )
    if not best_by_class:
        return {
            **summary,
            "status": "uncertain",
            "message": "Confidence too low. Try a clearer, well-lit photo.",
            "predictions": [],
            "count": 0,
            "multi_leaf": False,
        }

    # Generate one Grad-CAM overlay per distinct label using its best region.
    final_results = []
    for pred_idx, i in best_by_class.items():
        patch, coords = regions[i]
        raw_class = idx_to_class[pred_idx]
        plant, _, disease = raw_class.replace("___", "__").partition("__")
        disease = disease.replace("_", " ").strip() or "Unknown"
        score = confs[i].item()

        t = val_transform(image=patch)["image"].unsqueeze(0).to(device)
        cam = gradcam.generate(t, class_idx=pred_idx)
        overlay = gradcam.overlay_on_image(patch, cam, alpha=0.5)

        final_results.append({
            "plant": plant.replace("_", " "),
            "disease": disease,
            "raw_class": raw_class,
            "confidence": f"{score:.1%}",  # Original website display format.
            "confidence_score": score,
            "confidence_level": confidence_level(score, conf_threshold, high_threshold),
            "top_3": ranked_labels(probs[i], idx_to_class),
            "is_healthy": disease.lower() == "healthy",
            "heatmap": numpy_img_to_base64(overlay),
            "coords": coords,
            "solution": get_solution(raw_class),
        })

    return {
        **summary,
        "status": "success",
        "multi_leaf": multiple_matches,  # Legacy field for multiple distinct labels.
        "count": len(final_results),
        "predictions": final_results,
    }

@torch.inference_mode()
def _warm_up():
    dummy = np.zeros((PATCH_SIZE, PATCH_SIZE, 3), dtype=np.uint8)
    main_model(val_transform(image=dummy)["image"].unsqueeze(0).to(device))
    gate_model(gate_transform(image=dummy)["image"].unsqueeze(0).to(device))


print("Warming up models...")
_inference_worker.submit(_warm_up).result()
print("Warmup complete - ready for predictions")
