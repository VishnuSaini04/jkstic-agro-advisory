"""Staff-only HTML routes and a separate, disposable interviewer session."""
import csv
import io
from collections import Counter
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from backend.config import PROJECT_ROOT, settings
from backend.services import staff_service as service
from ml.class_names import readable_label

staff_app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
templates = Jinja2Templates(directory=PROJECT_ROOT / "templates")
COOKIE = "jkstic_staff"
HOME = "/staff/"
BOARD = "/staff/dashboard"


def page(request, code=200, **values):
    return templates.TemplateResponse(request=request, name="staff.html", status_code=code, context={
        "live": settings.storage_backend == "supabase", **values,
    })


@staff_app.middleware("http")
async def protect(request, call_next):
    local = settings.app_env == "development" and request.url.hostname in ("127.0.0.1", "localhost", "::1")
    if request.url.scheme != "https" and not local:
        response = HTMLResponse("Use HTTPS to open staff access.", 403)
    elif request.method == "POST" and request.headers.get("origin") != f"{request.url.scheme}://{request.url.netloc}":
        response = HTMLResponse("Open the form on this site and try again.", 403)
    else:
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
    )
    return response


@staff_app.exception_handler(service.AccessDenied)
def denied(request, exc):
    return page(request, 403, error="Sign in with an authorized expert or administrator account.")


@staff_app.exception_handler(service.StaffUnavailable)
def unavailable(request, exc):
    return page(request, 503, error="Staff services are unavailable. Check the connection before trying again.")


def key(request):
    return request.cookies.get(COOKIE, "")


def start(request, session):
    service.forget(key(request))
    session_id = service.remember(session)
    response = RedirectResponse(BOARD, 303)
    response.set_cookie(COOKIE, session_id, max_age=1800, path=HOME, httponly=True,
                        secure=request.url.scheme == "https", samesite="strict")
    return response


@staff_app.get("/")
def entry(request: Request):
    if service.lookup(key(request)):
        return RedirectResponse(BOARD, 303)
    return page(request)


@staff_app.post("/demo")
def demo(request: Request):
    return start(request, service.demo_session())


@staff_app.post("/login")
async def login(request: Request):
    form = await request.form()
    email, password = form.get("email"), form.get("password")
    if not (isinstance(email, str) and isinstance(password, str) and
            0 < len(email) <= 254 and 0 < len(password) <= 1024):
        raise service.AccessDenied()
    session = await run_in_threadpool(service.sign_in, email.strip(), password)
    return await run_in_threadpool(start, request, session)


@staff_app.post("/logout")
def logout(request: Request):
    service.forget(key(request))
    response = RedirectResponse(HOME, 303)
    response.delete_cookie(COOKIE, path=HOME)
    return response


def summary(rows):
    days = [(datetime.now(timezone.utc).date() - timedelta(days=n)).isoformat() for n in range(6, -1, -1)]
    daily = Counter(row["created_at"][:10] for row in rows)
    levels = Counter(row["confidence_level"] for row in rows)
    return {
        "total": len(rows), "feedback": sum(bool(r["feedback_type"]) for r in rows),
        "reviewed": sum(bool(r["reviews"]) for r in rows),
        "days": [(day[5:], daily[day]) for day in days],
        "peak": max(1, *(daily[day] for day in days)),
        "levels": [(name, levels[name]) for name in ("High", "Moderate", "Low")],
        "crops": Counter(r["crop_name"] for r in rows if r["crop_name"]).most_common(5),
        "diseases": Counter(r["disease_name"] for r in rows if r["disease_name"]).most_common(5),
    }


def filtered(rows, q, status):
    for row in rows:
        newest = row["reviews"][0] if row["reviews"] else None
        if status == "pending" and newest:
            continue
        if status == "reviewed" and not newest:
            continue
        if status == "low" and row["confidence_level"] != "Low":
            continue
        if status == "feedback" and not row["feedback_type"]:
            continue
        if status == "corrected" and (not newest or newest["review_status"] != "corrected"):
            continue
        searchable = [row.get(k) for k in ("id", "crop_name", "location", "feedback_type", "suggested_correction")]
        searchable += [readable_label(row["predicted_class"])] + [r["expert_label"] for r in row["reviews"]]
        if q.strip().casefold() in " ".join(filter(None, searchable)).casefold():
            yield row


@staff_app.get("/dashboard")
def dashboard(request: Request, q: str = "", status: str = "", case: str = "", p: int = 1, saved: bool = False):
    session = service.lookup(key(request))
    if not session:
        return RedirectResponse(HOME, 303)
    person = service.profile(session)
    rows = service.list_cases(session)
    matches = list(filtered(rows, q, status))
    pages = max(1, (len(matches) + 9) // 10)
    p = min(max(p, 1), pages)
    selected = next((r for r in rows if r["id"] == case), None)
    return page(request, person=person, demo=session.demo, csrf=session.csrf,
                stats=summary(rows) if person["role"] == "administrator" else None,
                cases=matches[(p-1)*10:p*10], selected=selected, total=len(matches),
                q=q, status=status, p=p, pages=pages, label=readable_label, saved=saved)


@staff_app.post("/review")
async def review(request: Request):
    session = service.lookup(key(request))
    if not session:
        raise service.AccessDenied()
    form = await request.form()
    if form.get("csrf") != session.csrf:
        raise service.AccessDenied()
    await run_in_threadpool(service.profile, session)
    try:
        scan_id = str(UUID(str(form.get("case"))))
    except ValueError:
        return HTMLResponse("Invalid scan ID.", 422)
    decision = form.get("decision")
    notes = str(form.get("notes", "")).strip()
    label = str(form.get("label", "")).strip() if decision == "corrected" else ""
    if (decision not in ("confirmed", "corrected", "inconclusive") or
            (decision == "corrected" and not label) or len(notes) > 500 or len(label) > 160 or
            "\x00" in notes + label):
        return HTMLResponse("Check the decision and correction. Go back to edit your review.", 422)
    await run_in_threadpool(service.save_review, session, scan_id, decision, label or None, notes or None)
    return RedirectResponse(f"{BOARD}?case={scan_id}&saved=true#case", 303)


def csv_cell(value):
    text = "" if value is None else str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


@staff_app.get("/export.csv")
def export(request: Request, q: str = "", status: str = ""):
    session = service.lookup(key(request))
    if not session or service.profile(session)["role"] != "administrator":
        raise service.AccessDenied()
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    fields = ["id", "created_at", "crop_name", "predicted_class", "confidence", "confidence_level", "feedback_type"]
    writer.writerow(fields + ["review_status", "expert_label"])
    for row in filtered(service.list_cases(session), q, status):
        latest = row["reviews"][0] if row["reviews"] else {}
        values = [row[k] for k in fields] + [latest.get("review_status", "pending"), latest.get("expert_label")]
        writer.writerow([csv_cell(value) for value in values])
    return Response(output.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="screenings.csv"'})
