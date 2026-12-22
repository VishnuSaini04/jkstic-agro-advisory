"""Server-side staff sessions. Demo identities have no Supabase credentials."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from uuid import UUID

import httpx

from backend.config import settings


class AccessDenied(Exception):
    pass


class StaffUnavailable(Exception):
    pass


@dataclass
class Session:
    expires: float
    user_id: str | None = None
    token: str = field(default="", repr=False)
    samples: list | None = None
    csrf: str = field(default_factory=lambda: token_urlsafe(24), repr=False)

    @property
    def demo(self):
        return self.samples is not None


_sessions: dict[str, Session] = {}
_lock = Lock()


def remember(session: Session) -> str:
    with _lock:
        for key in [k for k, value in _sessions.items() if value.expires <= monotonic()]:
            del _sessions[key]
        # Keep public demo traffic from consuming every real staff slot.
        if len(_sessions) >= 512 or (session.demo and sum(s.demo for s in _sessions.values()) >= 256):
            raise StaffUnavailable()
        key = token_urlsafe(32)
        _sessions[key] = session
        return key


def lookup(key: str):
    with _lock:
        session = _sessions.get(key)
        if session and session.expires > monotonic():
            return session
        _sessions.pop(key, None)
        return None


def _request(method, path, *, token=None, params=None, data=None):
    if settings.storage_backend != "supabase":
        raise StaffUnavailable()
    headers = {"apikey": settings.supabase_key.get_secret_value()}
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        response = httpx.request(
            method, settings.supabase_url + path, headers=headers, params=params,
            json=data, timeout=7, follow_redirects=False, trust_env=False,
        )
        if path.startswith("/auth/") and response.status_code in (400, 401, 403, 422):
            raise AccessDenied()
        if response.status_code not in (200, 201, 204, 206):
            raise StaffUnavailable()
        return response.json() if response.content else None
    except (httpx.HTTPError, ValueError):
        raise StaffUnavailable() from None


def profile(session: Session):
    if session.demo:
        return {"name": "Demo Expert", "role": "expert"}
    if not session.user_id or not session.token:
        raise AccessDenied()
    # Read the role again on every request, including POSTs and CSV downloads.
    rows = _request("GET", "/rest/v1/profiles", params={
        "id": "eq." + session.user_id, "select": "name,role",
    })
    if not rows or rows[0]["role"] not in ("expert", "administrator"):
        raise AccessDenied()
    return rows[0]


def sign_in(email: str, password: str):
    result = _request("POST", "/auth/v1/token", params={"grant_type": "password"},
                      data={"email": email, "password": password})
    try:
        ttl = min(1800, int(result["expires_in"]))
        session = Session(monotonic() + ttl, str(UUID(result["user"]["id"])), result["access_token"])
    except (ValueError, KeyError, TypeError):
        raise StaffUnavailable() from None
    if ttl <= 0:
        raise AccessDenied()
    try:
        profile(session)
    except (AccessDenied, StaffUnavailable):
        _revoke(session)
        raise
    return session


def _revoke(session):
    if session and not session.demo:
        try:
            _request("POST", "/auth/v1/logout", token=session.token, params={"scope": "local"})
        except (AccessDenied, StaffUnavailable):
            # The application session has already been invalidated.
            pass


def forget(key: str):
    with _lock:
        session = _sessions.pop(key, None)
    _revoke(session)


def list_cases(session):
    if session.demo:
        return session.samples
    rows = []
    while True:
        batch = _request("GET", "/rest/v1/staff_cases", params={
            "order": "created_at.desc,id.desc", "limit": 500, "offset": len(rows),
        })
        if not batch:
            return rows
        rows.extend(batch)
        if len(batch) < 500:
            return rows


def save_review(session, scan_id, decision, label, notes):
    entry = {"review_status": decision, "expert_label": label, "expert_remarks": notes}
    if session.demo:
        with _lock:
            case = next((row for row in session.samples if row["id"] == scan_id), None)
            if not case:
                raise AccessDenied()
            case["reviews"].insert(0, {**entry, "reviewer": "Demo Expert",
                                      "reviewed_at": datetime.now(timezone.utc).isoformat()})
            del case["reviews"][20:]
        return
    _request("POST", "/rest/v1/expert_reviews",
             data={**entry, "prediction_id": scan_id, "expert_id": session.user_id})


def demo_session():
    # Fictional cases are built fresh for each visitor. No database reads or writes.
    examples = [
        ("Tomato", "Late blight", 0.62, "incorrect", "Early blight", "Lower leaves showed rings first.", "Jammu"),
        ("Apple", "Apple scab", 0.91, "correct", None, "Dark patches after rain.", "Shopian"),
        ("Grape", "Black rot", 0.79, "unsure", None, "Spots on just one vine.", "Srinagar"),
        ("Maize", "Common rust", 0.55, None, None, None, None),
        ("Potato", "Early blight", 0.88, "incorrect", "Leaf scorch", "Edges dried first.", "Udhampur"),
        ("Cherry", "Powdery mildew", 0.82, "other", None, "New leaves look different.", "Baramulla"),
        ("Peach", "Healthy", 0.96, "correct", None, None, "Kathua"),
        ("Strawberry", "Leaf scorch", 0.68, "unsure", None, None, "Jammu"),
    ]
    rows = []
    for i, (crop, label, score, feedback, suggestion, notes, district) in enumerate(examples):
        observed = datetime.now(timezone.utc) - timedelta(hours=3 + i * 15)
        reviews = []
        if i in (4, 6, 7):
            reviews.append({
                "review_status": {4: "corrected", 6: "confirmed", 7: "inconclusive"}[i],
                "expert_label": suggestion, "reviewer": "Sample reviewer",
                "expert_remarks": "Example decision for the interview demo.",
                "reviewed_at": (observed + timedelta(hours=2)).isoformat(),
            })
        rows.append({
            "id": str(UUID(int=i + 1)), "crop_name": crop if score >= .7 else None,
            "disease_name": label if score >= .7 and label != "Healthy" else None,
            "predicted_class": crop + "___" + label.replace(" ", "_"), "confidence": score,
            "confidence_level": "Low" if score < .7 else "Moderate" if score < .85 else "High",
            "uncertain": score < .7, "matches": [], "created_at": observed.isoformat(),
            "feedback_type": feedback, "feedback_at": (observed + timedelta(minutes=5)).isoformat() if feedback else None,
            "location": district, "remarks": notes, "suggested_correction": suggestion, "reviews": reviews,
        })
    return Session(monotonic() + 1800, samples=rows)
