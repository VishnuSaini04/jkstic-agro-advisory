import base64
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from threading import BoundedSemaphore, Event, get_ident
from unittest.mock import Mock, mock_open
from uuid import UUID

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image

import predictor
from backend.config import settings
from backend.routes import prediction_routes
from backend.services.prediction_log_service import save_prediction_log
from backend.services.prediction_service import class_names, model_status, models, predict_image
from main import app
from ml.model_loader import load_model


def _sample_png(size=224):
    image = Image.new("RGB", (size, size), color=(120, 180, 90))
    image.paste((40, 60, 20), (0, 0, size // 2, size))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_checkpoints_and_class_order():
    assert model_status == "loaded"
    assert not models.classifier.training and not models.leaf_gate.training
    assert models.classifier.classifier.out_features == len(class_names) == 43
    assert models.leaf_gate.classifier[1].out_features == 2
    assert class_names[35] == "Tomato___Late_blight"
    with torch.no_grad():
        output = models.leaf_gate(torch.zeros(1, 3, 224, 224, device=models.device))
    assert output.shape == (1, 2) and torch.isfinite(output).all()


def test_gradcam_matches_full_backward_and_releases_buffers():
    # Reference: differentiate through the complete network to the input.
    photo = np.random.default_rng(31).integers(0, 256, (260, 260, 3), dtype=np.uint8)
    x = predictor.val_transform(image=photo)["image"][None].to(models.device).requires_grad_()
    features = []

    def capture(module, inputs, output):
        output.retain_grad()
        features.append(output)

    handle = models.classifier.blocks[6].register_forward_hook(capture)
    try:
        models.classifier(x)[0, 2].backward()
    finally:
        handle.remove()
    fmap = features.pop()
    weights = fmap.grad.mean(dim=(2, 3), keepdim=True)
    cam = (weights * fmap.detach()).sum(dim=1).squeeze().relu()
    span = cam.max() - cam.min()
    expected = (cam - cam.min()) / span if span > 1e-8 else torch.zeros_like(cam)
    result = predictor.gradcam.generate(x.detach(), class_idx=2)
    np.testing.assert_allclose(result, expected.cpu().numpy(), atol=1e-5)
    assert predictor.gradcam.activations is None
    assert not any(parameter.grad is not None for parameter in models.classifier.parameters())


def test_shared_worker_reuses_one_thread_without_mixing_results(monkeypatch):
    def identify(image, threshold):
        return get_ident(), threshold

    monkeypatch.setattr(predictor, "_predict_rgb", identify)
    data = _sample_png()
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda n: predictor.predict(data, n), [0.1, 0.2, 0.3]))
    assert len({worker for worker, _ in results}) == 1
    assert [threshold for _, threshold in results] == [0.1, 0.2, 0.3]


def test_busy_scanner_returns_retry_and_releases_capacity(monkeypatch):
    started, release = Event(), Event()

    def wait_for_scan(payload):
        started.set()
        assert release.wait(10)
        raise prediction_routes.PredictionRejected({"message": "Not a leaf", "gate_confidence": "98%"})

    monkeypatch.setattr(prediction_routes, "_scan_slots", BoundedSemaphore(1))
    monkeypatch.setattr(prediction_routes, "predict_image", wait_for_scan)
    files = {"file": ("image.png", _sample_png(), "image/png")}
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(TestClient(app).post, "/predict", files=files)
        try:
            assert started.wait(10)
            busy = TestClient(app).post("/predict", files=files)
            assert busy.status_code == 503 and busy.headers["retry-after"] == "3"
            assert busy.json()["status"] == "error" and "prediction_id" not in busy.json()
        finally:
            release.set()
        assert first.result().status_code == 400
    assert TestClient(app).post("/predict", files=files).status_code == 400


def test_missing_checkpoint_fails_instead_of_returning_mock_predictions():
    with pytest.raises(FileNotFoundError, match="missing_checkpoint.pth"):
        load_model(Path("models/missing_checkpoint.pth"))


def test_prediction_returns_ranked_labels(monkeypatch):
    # Force only the gate decision. The real classifier processes the test image.
    def accept_leaf(inputs):
        assert inputs.shape == (1, 3, 224, 224)
        return inputs.new_tensor([[5.0, -5.0]])

    monkeypatch.setattr(models.leaf_gate, "forward", accept_leaf)
    result = predict_image(_sample_png())
    top = result["top_3"]
    assert len(top) == 3
    assert result["predicted_class"] == top[0]["class"] in class_names
    assert 1 >= top[0]["confidence"] >= top[1]["confidence"] >= top[2]["confidence"] >= 0


def test_non_leaf_rejected_before_classification(monkeypatch):
    monkeypatch.setattr(prediction_routes, "save_prediction_log", lambda *_: pytest.fail("Unexpected log"))
    monkeypatch.setattr(models.leaf_gate, "forward", lambda x: x.new_tensor([[-5.0, 5.0]]))
    monkeypatch.setattr(models.classifier, "forward", lambda x: pytest.fail("Gate was bypassed"))
    with pytest.raises(ValueError, match="plant leaf"):
        predict_image(_sample_png())
    r = TestClient(app).post('/predict', files={'file': ('leaf.png', _sample_png(), 'image/png')})
    assert r.status_code == 400
    assert r.json()['status'] == 'rejected'
    assert r.json()['gate_confidence'].endswith('%')
    assert r.json()['detail'] == r.json()['message']
    assert 'prediction_id' not in r.json()


@pytest.mark.parametrize('threshold, expected', [(0.0, 'success'), (1.0, 'uncertain')])
def test_unified_prediction_response(monkeypatch, threshold, expected):
    logs = []
    monkeypatch.setattr(settings, 'low_confidence_threshold', threshold)
    monkeypatch.setattr(models.leaf_gate, 'forward', lambda x: x.new_tensor([[5.0, -5.0]]))
    monkeypatch.setattr(prediction_routes, 'save_prediction_log', lambda data, store: logs.append(data))
    r = TestClient(app).post('/predict', files={'file': ('leaf.png', _sample_png(), 'image/png')})
    assert r.status_code == 200
    result = r.json()
    assert result['status'] == expected
    assert result['history_saved'] is True
    assert datetime.fromisoformat(result['screened_at'].replace('Z', '+00:00')).utcoffset() == timedelta(0)
    assert UUID(result['prediction_id']).version == 4
    assert result['count'] == len(result['predictions'])
    assert result['multi_leaf'] is False
    assert len(logs) == 1
    assert logs[0]['prediction_id'] == result['prediction_id']
    assert logs[0]['status'] == expected
    assert logs[0]['predicted_class'] == result['predicted_class'] == result['top_3'][0]['class']
    assert 'filename' not in logs[0]
    assert 'heatmap' not in json.dumps(logs[0])
    if expected == 'uncertain':
        assert logs[0]['crop_name'] is logs[0]['is_healthy'] is logs[0]['disease_name'] is None
        assert result['uncertain'] and result['message']
        assert result['confidence_level'] == 'Low'
        assert result['predictions'] == logs[0]['matches'] == []
        assert result['advisory']['condition'] == 'Uncertain condition'
    else:
        card = result['predictions'][0]
        assert card['field_practice']
        assert logs[0]['crop_name'] == card['plant']
        assert logs[0]['is_healthy'] == card['is_healthy']
        assert logs[0]['disease_name'] == (None if card['is_healthy'] else card['disease'])
        assert card['raw_class'] == result['predicted_class']
        assert card['confidence'] == f"{result['confidence']:.1%}"
        assert card['confidence_score'] == result['confidence']
        assert card['confidence_level'] == result['confidence_level']
        assert card['top_3'] == result['top_3']
        assert card['solution']['common_name']
        prefix, encoded = card['heatmap'].split(',', 1)
        assert prefix == 'data:image/png;base64'
        with Image.open(BytesIO(base64.b64decode(encoded))) as heatmap:
            assert heatmap.size == (260, 260)
            heatmap.verify()


def test_direct_prediction_respects_threshold_and_skips_gradcam(monkeypatch):
    monkeypatch.setattr(predictor, "non_leaf_probability", lambda *_: 0.0)
    monkeypatch.setattr(predictor, "_classify_regions", lambda _: torch.tensor([[0.65, 0.25, 0.10]]))
    monkeypatch.setattr(predictor.gradcam, "generate", Mock(side_effect=AssertionError("Unexpected heatmap")))
    result = predictor.predict(_sample_png())
    assert result["status"] == "uncertain"
    assert result["confidence_level"] == "Low"
    assert result["predictions"] == []


def test_large_image_covers_edges_in_bounded_batches(monkeypatch):
    regions = list(predictor._image_regions(np.zeros((1024, 1024, 3), dtype=np.uint8)))
    assert len(regions) == 17
    assert regions[0][1] == (0, 0, 260, 260)
    assert regions[-2][1] == (764, 764, 260, 260)
    assert regions[-1][1] == (0, 0, 1024, 1024)
    assert len(list(predictor._image_regions(regions[0][0]))) == 1
    sizes = []

    def classify(batch):
        sizes.append(len(batch))
        return batch.new_zeros((len(batch), len(class_names)))

    monkeypatch.setattr(models.classifier, "forward", classify)
    assert predictor._classify_regions(regions).shape == (17, 43)
    assert sizes == [4, 4, 4, 4, 1]


def test_distinct_matches_keep_best_region_and_its_own_ranking(monkeypatch):
    # Four windows plus the full view. Two regions agree, one is below threshold.
    scores = torch.zeros(5, len(class_names))
    for row, (index, score) in enumerate([(7, .76), (35, .82), (7, .94), (5, .64), (35, .78)]):
        scores[row, index] = score
        scores[row, 0] = 1 - score
    monkeypatch.setattr(predictor, "non_leaf_probability", lambda *_: 0.0)
    monkeypatch.setattr(predictor, "_classify_regions", lambda regions: scores)
    generate = Mock(wraps=predictor.gradcam.generate)
    monkeypatch.setattr(predictor.gradcam, "generate", generate)
    logs = []
    monkeypatch.setattr(prediction_routes, "save_prediction_log", lambda data, store: logs.append(data))
    response = TestClient(app).post("/predict", files={"file": ("photo.png", _sample_png(390), "image/png")})
    assert response.status_code == 200
    result = response.json()
    assert result["multi_leaf"] and result["count"] == 2
    assert result["advisory"]["condition"] == "Multiple possible matches"
    first, second = result["predictions"]
    assert first["field_practice"] and second["field_practice"]
    assert first["field_practice"] != second["field_practice"]
    assert first["plant"] == "Cashew" and first["is_healthy"]
    assert first["coords"] == [0, 130, 260, 260]
    assert first["confidence_level"] == "High"
    assert first["top_3"] == result["top_3"]
    assert second["coords"] == [130, 0, 260, 260]
    assert second["disease"] == "Late blight" and not second["is_healthy"]
    assert second["confidence_level"] == "Moderate"
    assert [call.kwargs["class_idx"] for call in generate.call_args_list] == [7, 35]
    assert len(logs) == 1 and len(logs[0]["matches"]) == 2
    assert logs[0]["crop_name"] is logs[0]["disease_name"] is logs[0]["is_healthy"] is None
    for match, card in zip(logs[0]["matches"], result["predictions"]):
        assert match["raw_class"] == card["raw_class"] == card["top_3"][0]["class"]
        assert match["confidence"] == card["confidence_score"] == card["top_3"][0]["confidence"]
        assert "solution" not in match and "heatmap" not in match


def test_repeat_upload_gets_new_id_even_if_storage_fails(monkeypatch, caplog):
    monkeypatch.setattr(predictor, "non_leaf_probability", lambda *_: 0.0)
    monkeypatch.setattr(predictor, "_classify_regions", lambda _: torch.tensor([[0.4, 0.3, 0.3]]))
    monkeypatch.setattr(prediction_routes, "save_prediction_log", Mock(side_effect=OSError("disk full")))
    client = TestClient(app)
    files = {"file": ("photo.png", _sample_png(), "image/png")}
    first, second = [client.post("/predict", files=files).json() for _ in range(2)]
    assert first["status"] == second["status"] == "uncertain"
    assert first["history_saved"] is second["history_saved"] is False
    assert first["prediction_id"] != second["prediction_id"]
    assert first["prediction_id"] in caplog.text


def test_jsonl_appends_one_utc_record_without_changing_payload(monkeypatch):
    monkeypatch.setattr(settings, 'storage_backend', 'local')
    store = Mock()
    store.open = mock_open()
    record = {"prediction_id": "sample", "count": 0}
    save_prediction_log(record, store)
    store.open.assert_called_once_with("a", encoding="utf-8")
    line = store.open().write.call_args.args[0]
    assert line.endswith("\n") and len(line.splitlines()) == 1
    data = json.loads(line)
    assert datetime.fromisoformat(data.pop("timestamp")).utcoffset() == timedelta(0)
    assert data == record
