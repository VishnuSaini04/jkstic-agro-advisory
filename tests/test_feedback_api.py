from fastapi.testclient import TestClient
from backend.routes import feedback_routes
from main import app

client = TestClient(app)


def test_feedback_endpoint(monkeypatch):
    saved = []
    monkeypatch.setattr(feedback_routes, 'save_feedback', lambda data, store: saved.append(data))
    payload = {
        'image_id': 'img-1',
        'crop': 'tomato',
        'location': 'Jammu',
        'predicted_class': 'Tomato___Late_blight',
        'user_feedback': 'incorrect',
        'expert_label': 'Tomato___Early_blight',
        'remarks': 'field visit pending',
    }
    r = client.post('/feedback', json=payload)
    assert r.status_code == 200
    assert r.json()['status'] == 'saved'
    assert saved == [payload]
