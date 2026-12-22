from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from backend.config import settings
from ml.preprocessing import gate_transform, val_transform, validate_and_load_image


def test_preprocessing_valid_image():
    img = Image.new('RGB', (128,128), color=(120,50,30))
    img.paste((60, 100, 90), (0, 0, 64, 128))
    b = BytesIO(); img.save(b, format='PNG')
    loaded = validate_and_load_image(b.getvalue())
    assert loaded.size == (128,128)
    rgb = np.asarray(loaded)
    assert gate_transform(image=rgb)["image"].shape == (3, 224, 224)
    tensor = val_transform(image=rgb)["image"]
    assert tensor.shape == (3, 260, 260)
    assert tensor[0, 0, 0].item() == pytest.approx((60 / 255 - 0.485) / 0.229, abs=1e-5)


def test_blank_image_is_rejected():
    b = BytesIO()
    Image.new("RGB", (128, 128), color="green").save(b, format="PNG")
    with pytest.raises(ValueError, match="blank"):
        validate_and_load_image(b.getvalue())


@pytest.mark.parametrize("field, limit", [("max_image_pixels", 16_383), ("max_image_side", 127)])
def test_resolution_limit_checked_before_thumbnail(monkeypatch, field, limit):
    b = BytesIO()
    Image.new("RGB", (128, 128)).save(b, format="PNG")
    monkeypatch.setattr(settings, field, limit)
    monkeypatch.setattr(Image.Image, "thumbnail", lambda *_: pytest.fail("Decoded oversized photo"))
    with pytest.raises(ValueError, match="resolution too large"):
        validate_and_load_image(b.getvalue())


@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
def test_resize_preserves_aspect_ratio(image_format):
    image = Image.new("RGB", (2048, 1024), color="green")
    image.paste("black", (0, 0, 1024, 1024))
    b = BytesIO()
    image.save(b, format=image_format)
    assert validate_and_load_image(b.getvalue()).size == (1024, 512)
