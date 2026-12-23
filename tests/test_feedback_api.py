import json
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from backend.config import Settings, settings
from backend.routes import feedback_routes, prediction_routes
from backend.services import supabase_store
from main import app

client = TestClient(app)


def test_feedback_endpoint(monkeypatch):
    saved = []
    monkeypatch.setattr(feedback_routes, 'save_feedback', lambda data, store: saved.append(data))
    payload = {
        'image_id': str(uuid4()),
        'crop': 'tomato',
        'location': 'Jammu',
        'predicted_class': 'Tomato___Late_blight',
        'user_feedback': 'incorrect',
        'suggested_correction': 'Tomato early blight',
        'remarks': 'field visit pending',
    }
    r = client.post('/feedback', json=payload)
    assert r.status_code == 200
    assert r.json()['status'] == 'saved'
    assert saved == [{k: v for k, v in payload.items() if k not in ('crop', 'predicted_class')}]


@pytest.fixture
def cloud(monkeypatch):
    # No live credentials or requests, even when a developer has configured Supabase.
    post = Mock(return_value=httpx.Response(201))
    monkeypatch.setattr(supabase_store.httpx, 'post', post)
    monkeypatch.setattr(settings, 'storage_backend', 'supabase')
    monkeypatch.setattr(settings, 'supabase_url', 'https://testproject.supabase.co')
    monkeypatch.setattr(settings, 'supabase_key', SecretStr('sb_secret_test_only'))
    monkeypatch.setattr(settings, 'model_version', 'test-model')
    return post


def simulated_scan(monkeypatch):
    label = 'Tomato___Late_blight'
    result = {
        'prediction_id': str(uuid4()), 'status': 'uncertain', 'message': 'Try again',
        'predicted_class': label, 'readable_label': 'Tomato - Late Blight',
        'confidence': 0.45, 'confidence_level': 'Low', 'uncertain': True,
        'advisory': {'crop': 'Tomato'}, 'disclaimer': 'Check symptoms locally.',
        'predictions': [], 'multi_leaf': False, 'count': 0,
        'top_3': [{'class': label, 'readable_label': 'Tomato', 'confidence': score}
                  for score in (0.45, 0.34, 0.21)],
    }
    monkeypatch.setattr(prediction_routes, 'predict_image', lambda _: result)
    response = client.post('/predict', files={'file': ('private-photo.png', b'image', 'image/png')})
    assert response.status_code == 200
    return response.json()


def rating(scan_id):
    return {
        'image_id': scan_id, 'user_feedback': 'unsure', 'remarks': 'Check shape',
        'crop': 'untrusted', 'predicted_class': 'untrusted',
        'location': '',
    }


def test_prediction_and_feedback_share_one_scan_id(monkeypatch, cloud):
    scan = simulated_scan(monkeypatch)
    assert scan['history_saved'] is True
    assert client.post('/feedback', json=rating(scan['prediction_id'])).json() == {'status': 'saved'}
    prediction, feedback = cloud.call_args_list
    assert prediction.args == ('https://testproject.supabase.co/rest/v1/predictions',)
    assert feedback.args == ('https://testproject.supabase.co/rest/v1/feedback',)
    for request in (prediction, feedback):
        assert request.kwargs['headers'] == {'apikey': 'sb_secret_test_only', 'Prefer': 'return=minimal'}
        assert request.kwargs['follow_redirects'] is False
        assert request.kwargs['timeout'].read <= 5
    assert prediction.kwargs['json'] == {
        'id': scan['prediction_id'], 'uncertain': True, 'matches': [],
        'predicted_class': scan['predicted_class'], 'confidence': 0.45,
        'confidence_level': 'Low', 'is_healthy': None, 'model_version': 'test-model',
        'crop_name': None, 'disease_name': None,
    }
    assert feedback.kwargs['json'] == {
        'prediction_id': scan['prediction_id'], 'feedback_type': 'unsure',
        'remarks': 'Check shape', 'location': None,
    }


def test_cloud_privacy_and_configuration(cloud):
    html = client.get('/').text
    assert 'in Supabase' in html
    assert client.get('/health').json()['storage_backend'] == 'supabase'
    for text in (html, client.get('/health').text, client.get('/openapi.json').text,
                 str(settings), settings.model_dump_json()):
        assert 'sb_secret_test_only' not in text
    cloud.assert_not_called()


@pytest.mark.parametrize('url,key', [
    ('', ''), ('http://example.supabase.co', 'sb_secret_test'),
    ('https://example.supabase.co.invalid', 'sb_secret_test'),
    ('https://example.supabase.co/path', 'sb_secret_test'),
    ('https://example.supabase.co', 'sb_publishable_example'),
])
def test_reject_unsafe_supabase_config(monkeypatch, url, key):
    monkeypatch.setenv('STORAGE_BACKEND', 'supabase')
    monkeypatch.setenv('SUPABASE_URL', url)
    monkeypatch.setenv('SUPABASE_KEY', key)
    with pytest.raises(ValidationError) as error:
        Settings.from_environment()
    if key:
        assert key not in str(error.value)


def test_production_requires_configured_database(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("STORAGE_BACKEND", raising=False)
    with pytest.raises(ValueError, match="Production requires"):
        Settings.from_environment()
    monkeypatch.setenv("STORAGE_BACKEND", "supabase")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_KEY", "")
    with pytest.raises(ValueError, match="SUPABASE_KEY"):
        Settings.from_environment()
    monkeypatch.setenv("SUPABASE_KEY", "sb_secret_example")
    assert Settings.from_environment().app_env == "production"


def test_explicit_environment_selection(monkeypatch):
    monkeypatch.delenv('STORAGE_BACKEND', raising=False)
    monkeypatch.setenv('SUPABASE_URL', 'https://example.supabase.co/')
    monkeypatch.setenv('SUPABASE_KEY', 'sb_secret_example')
    local = Settings.from_environment()
    assert local.storage_backend == 'local' and not local.supabase_key.get_secret_value()
    monkeypatch.setenv('STORAGE_BACKEND', 'supabase')
    assert Settings.from_environment().supabase_url == 'https://example.supabase.co'


@pytest.mark.parametrize('status', [401, 403, 500, 302, 200])
def test_failed_writes_do_not_claim_success(monkeypatch, cloud, caplog, status):
    cloud.return_value = httpx.Response(status, text='sensitive upstream response')
    scan = simulated_scan(monkeypatch)
    assert scan['history_saved'] is False
    response = client.post('/feedback', json=rating(scan['prediction_id']))
    assert response.status_code == 503
    assert 'sensitive upstream response' not in response.text + caplog.text


def test_timeout_preserves_screening_and_never_falls_back(monkeypatch, cloud, caplog):
    cloud.side_effect = httpx.ReadTimeout('private upstream details')
    monkeypatch.setattr(settings, 'prediction_store', Mock())
    monkeypatch.setattr(settings, 'feedback_store', Mock())
    scan = simulated_scan(monkeypatch)
    assert scan['history_saved'] is False and scan['status'] == 'uncertain'
    response = client.post('/feedback', json=rating(scan['prediction_id']))
    assert response.status_code == 503
    assert 'private upstream details' not in response.text + caplog.text
    settings.prediction_store.open.assert_not_called()
    settings.feedback_store.open.assert_not_called()


def test_feedback_constraints(cloud):
    assert client.post('/feedback', json=rating('not-a-scan')).status_code == 422
    for invalid in ({'user_feedback': 'fake'}, {'remarks': 'x' * 501}, {'location': 'x' * 121}):
        assert client.post('/feedback', json={**rating(str(uuid4())), **invalid}).status_code == 422
    cloud.assert_not_called()
    cloud.return_value = httpx.Response(409, text='internal constraint name')
    response = client.post('/feedback', json=rating(str(uuid4())))
    assert response.status_code == 409 and 'internal constraint name' not in response.text
    cloud.assert_called_once()


def test_public_feedback_validation(cloud):
    for invalid in [
        {'expert_label': 'healthy'}, {'expert_id': str(uuid4())}, {'role': 'expert'},
        {'suggested_correction': 'wrong rating'}, {'user_feedback': 'other', 'remarks': '   '},
        {'user_feedback': 'incorrect', 'suggested_correction': 'x' * 161},
    ]:
        assert client.post('/feedback', json={**rating(str(uuid4())), **invalid}).status_code == 422
    cloud.assert_not_called()


def test_farmer_correction_is_separate(cloud):
    data = {**rating(str(uuid4())), 'user_feedback': 'incorrect',
            'suggested_correction': '  Potato  ', 'location': ' Jammu '}
    assert client.post('/feedback', json=data).status_code == 200
    assert cloud.call_args.kwargs['json'] == {
        'prediction_id': data['image_id'], 'feedback_type': 'incorrect',
        'suggested_correction': 'Potato', 'location': 'Jammu', 'remarks': 'Check shape',
    }


def test_missing_correction_column_preserves_feedback(cloud):
    missing = httpx.Response(400, json={'code': 'PGRST204', 'message': "Could not find the 'suggested_correction' column"})
    cloud.side_effect = [missing, httpx.Response(201), missing]
    data = {**rating(str(uuid4())), 'user_feedback': 'incorrect', 'suggested_correction': 'Potato'}
    response = client.post('/feedback', json=data)
    assert response.json() == {'status': 'saved', 'correction_saved_in': 'remarks'}
    row = cloud.call_args.kwargs['json']
    assert row['remarks'] == 'Suggested correction: Potato\nCheck shape'
    assert 'suggested_correction' not in row and row['prediction_id'] == data['image_id']
    assert client.post('/feedback', json={**data, 'remarks': 'x' * 500}).status_code == 422
    assert cloud.call_count == 3


def test_local_feedback_links_saved_scan_and_blocks_duplicates(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'storage_backend', 'local')
    monkeypatch.setattr(settings, 'prediction_store', tmp_path / 'scans.jsonl')
    monkeypatch.setattr(settings, 'feedback_store', tmp_path / 'ratings.jsonl')
    scan_id = str(uuid4())
    data = rating(scan_id)
    assert client.post('/feedback', json=data).status_code == 409
    settings.prediction_store.write_text(json.dumps({
        'prediction_id': scan_id, 'crop_name': 'Apple', 'predicted_class': 'Apple___healthy',
    }), encoding='utf-8')
    assert client.post('/feedback', json=data).status_code == 200
    assert client.post('/feedback', json=data).status_code == 409
    record = json.loads(settings.feedback_store.read_text(encoding='utf-8'))
    assert record['crop'] == 'Apple' and record['predicted_class'] == 'Apple___healthy'
    assert record['image_id'] == scan_id
