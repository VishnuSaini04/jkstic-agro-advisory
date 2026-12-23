import re
from time import monotonic
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.config import settings
from backend.services import staff_service as service
from main import app

ORIGIN = "https://testserver"
HEADERS = {"Origin": ORIGIN}
BOARD = "/staff/dashboard"


def client():
    return TestClient(app, base_url=ORIGIN, headers=HEADERS)


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(service, "_sessions", {})
    monkeypatch.setattr(service.httpx, "request", lambda *a, **kw: pytest.fail("Unexpected network call"))


def form(browser):
    html = browser.get(BOARD, params={"case": "00000000-0000-0000-0000-000000000001"}).text
    return {**dict(re.findall(r'type="hidden" name="(.*?)" value="(.*?)"', html)),
            "decision": "corrected", "label": "Tomato early blight", "notes": "<b>example</b>"}


def test_anonymous_and_cross_site():
    browser = client()
    assert browser.get(BOARD, follow_redirects=False).status_code == 303
    assert browser.post("/staff/review").status_code == 403
    assert browser.get("/staff/export.csv").status_code == 403
    assert browser.post("/staff/demo", headers={"Origin": "https://another.test"}).status_code == 403
    assert TestClient(app).get("/staff/").status_code == 403
    assert "Enter as Demo Expert" in browser.get("/staff/").text


def test_local_http_exception_is_development_only(monkeypatch):
    browser = TestClient(app, base_url="http://localhost")
    monkeypatch.setattr(settings, "app_env", "development")
    assert browser.get("/staff/").status_code == 200
    monkeypatch.setattr(settings, "app_env", "production")
    assert browser.get("/staff/").status_code == 403
    assert client().get("/staff/").status_code == 200


def test_demo_is_disposable_and_separate():
    a, b = client(), client()
    first = a.post("/staff/demo", follow_redirects=False)
    assert first.status_code == 303
    cookie = first.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "samesite=strict", "secure", "path=/staff/"))
    assert "Demo Expert" in b.post("/staff/demo").text
    assert a.get("/staff/export.csv").status_code == 403
    data = form(a)
    assert b.post("/staff/review", data=data).status_code == 403
    assert a.post("/staff/review", data={**data, "case": str(uuid4())}).status_code == 403
    assert a.post("/staff/review", data={**data, "label": " "}).status_code == 422
    assert a.post("/staff/review", data={**data, "decision": "admin"}).status_code == 422
    response = a.post("/staff/review", data=data)
    assert "Demo review saved" in response.text and "&lt;b&gt;example&lt;/b&gt;" in response.text
    assert response.headers["cache-control"] == "no-store"
    assert "Tomato early blight" not in b.get(BOARD, params={"case": data["case"]}).text
    assert "No matching scans" in a.get(BOARD, params={"q": "tomato", "status": "pending"}).text
    assert "Tomato" in a.get(BOARD, params={"q": "tomato", "status": "corrected"}).text
    original = a.cookies.get("jkstic_staff")
    a.post("/staff/logout")
    assert service.lookup(original) is None
    assert a.get(BOARD, follow_redirects=False).status_code == 303
    assert b.get(BOARD).status_code == 200


def test_expiry():
    browser = client()
    browser.post("/staff/demo")
    service.lookup(browser.cookies.get("jkstic_staff")).expires = monotonic() - 1
    assert browser.get(BOARD, follow_redirects=False).status_code == 303


@pytest.mark.parametrize("role", ["expert", "administrator"])
def test_live_roles_use_trusted_identity_and_recheck_permissions(monkeypatch, role):
    monkeypatch.setattr(settings, "storage_backend", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://project.supabase.co")
    user = str(uuid4())
    calls = []
    rows = service.demo_session().samples
    rows[0]["reviews"] = [{"review_status": "corrected", "expert_label": "=testformula",
                           "expert_remarks": "", "reviewer": "Reviewer", "reviewed_at": "2026-01-01"}]

    def remote(method, url, **kwargs):
        calls.append((method, url, kwargs))
        if url.endswith("/token"):
            return httpx.Response(200, json={"user": {"id": user}, "access_token": "private_session", "expires_in": 900})
        if url.endswith("/profiles"):
            assert kwargs["params"]["id"] == "eq." + user
            return httpx.Response(200, json=[{"role": role, "name": "Staff"}])
        if url.endswith("/staff_cases"):
            return httpx.Response(200, json=rows)
        if url.endswith("/expert_reviews"):
            assert kwargs["json"]["expert_id"] == user
            return httpx.Response(201)
        if url.endswith("/logout"):
            assert kwargs["params"] == {"scope": "local"}
            return httpx.Response(204)
        pytest.fail(url)

    monkeypatch.setattr(service.httpx, "request", remote)
    browser = client()
    r = browser.post("/staff/login", data={"email": "test@example.org", "password": "example"})
    assert r.status_code == 200 and "private_session" not in r.text
    assert ("Screening dashboard" in r.text) == (role == "administrator")
    out = browser.get("/staff/export.csv")
    if role == "administrator":
        assert out.status_code == 200 and "'=testformula" in out.text
        assert "Lower leaves" not in out.text
    else:
        assert out.status_code == 403
    data = form(browser)
    assert browser.post("/staff/review", data={**data, "expert_id": str(uuid4())}).status_code == 200
    assert any(c[1].endswith("/expert_reviews") for c in calls)
    role = "user"
    assert browser.get(BOARD).status_code == 403
    assert browser.post("/staff/review", data=data).status_code == 403
    assert browser.get("/staff/export.csv").status_code == 403
    browser.post("/staff/logout")
    assert calls[-1][1].endswith("/logout")


def test_login_errors_do_not_echo_password(monkeypatch):
    monkeypatch.setattr(settings, "storage_backend", "supabase")
    browser = client()
    for code, expected in ((400, 403), (503, 503)):
        monkeypatch.setattr(service.httpx, "request", lambda *a, **k: httpx.Response(code, text="private_value"))
        r = browser.post("/staff/login", data={"email": "test@example.org", "password": "private_value"})
        assert r.status_code == expected and "private_value" not in r.text
        assert not browser.cookies.get("jkstic_staff")
