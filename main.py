import mimetypes

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.config import PROJECT_ROOT, settings
from backend.routes.advisory_routes import router as advisory_router
from backend.routes.feedback_routes import router as feedback_router
from backend.routes.health_routes import router as health_router
from backend.routes.prediction_routes import router as prediction_router, upload_error
from backend.routes.staff_routes import staff_app
from backend.services.advisory_service import GUIDES, crops_index, guide_crop_key
from backend.services.prediction_service import class_names
from ml.class_names import readable_label

app = FastAPI(title=settings.app_name, version=settings.version)
# Windows Python installations can lack the WebP extension in their MIME table.
mimetypes.add_type("image/webp", ".webp")
app.mount("/static", StaticFiles(directory=PROJECT_ROOT / "static"), name="static")
app.mount("/staff", staff_app)
templates = Jinja2Templates(directory=PROJECT_ROOT / "templates")

app.include_router(health_router)
app.include_router(prediction_router)
app.include_router(advisory_router)
app.include_router(feedback_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Missing or incorrectly typed file fields fail before the route runs.
    if request.url.path == "/predict":
        return upload_error("Please upload an image in the file field.", 422)
    return await request_validation_exception_handler(request, exc)


def screening_crops():
    """Keep website coverage in sync with the labels loaded by the detector."""
    crops = {}
    for label in class_names:
        crop, _, condition = readable_label(label).partition(" - ")
        if crop == "Pepper, Bell":
            crop = "Bell pepper (capsicum)"
        if condition == "Haunglongbing (citrus Greening)":
            condition = "Citrus greening"
        crops.setdefault(crop, []).append(condition)
    return crops


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    screening = screening_crops()
    return templates.TemplateResponse(request=request, name="index.html", context={
        "screening_crops": screening,
        "guide_crop_key": guide_crop_key,
        "guide_conditions": {guide_crop_key(name): labels for name, labels in screening.items()},
        "label_count": len(class_names),
        "storage_backend": settings.storage_backend,
        "guide_crops": {guide: crops_index(guide) for guide in GUIDES},
        "max_bytes": settings.max_upload_bytes,
        "max_pixels": settings.max_image_pixels,
        "max_side": settings.max_image_side,
    })


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
