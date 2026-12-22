from fastapi.testclient import TestClient
from backend.config import settings
from main import app

client = TestClient(app)


def test_predict_rejects_non_image():
    files = {'file': ('x.txt', b'hello', 'text/plain')}
    r = client.post('/predict', files=files)
    assert r.status_code == 400
    assert r.json()['status'] == 'error'
    assert r.json()['message'] == r.json()['detail']


def test_invalid_uploads_have_a_message_for_the_website(monkeypatch):
    monkeypatch.setattr(settings, 'max_upload_bytes', 16)
    for payload, code in [(b'', 400), (b'corrupt', 400), (b'x' * 17, 413)]:
        r = client.post('/predict', files={'file': ('a.png', payload, 'image/png')})
        assert r.status_code == code
        assert r.json()['message']
        assert r.json()['message'] == r.json()['detail']
        assert 'prediction_id' not in r.json()


def test_missing_file_and_wrong_field_type_have_a_readable_error():
    for fields in ({}, {"file": "a string"}):
        r = client.post("/predict", data=fields)
        assert r.status_code == 422
        assert r.json()["status"] == "error"
        assert r.json()["message"] == r.json()["detail"]
    # Other endpoints still receive FastAPI's field-specific validation errors.
    invalid_feedback = client.post("/feedback", json={})
    assert invalid_feedback.status_code == 422
    assert isinstance(invalid_feedback.json()["detail"], list)
