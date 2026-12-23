from io import BytesIO

import cv2
import numpy as np
import torch
from PIL import Image, ImageOps, ImageStat

from backend.config import settings


def validate_and_load_image(content: bytes, min_size: int = 64) -> Image.Image:
    if len(content) > settings.max_upload_bytes:
        raise ValueError("Image exceeds the upload size limit.")
    try:
        with Image.open(BytesIO(content), formats=("JPEG", "PNG", "WEBP")) as source:
            # Check header dimensions before thumbnail() can decode the full image.
            if (
                max(source.size) > settings.max_image_side
                or source.width * source.height > settings.max_image_pixels
            ):
                raise Image.DecompressionBombError("Image exceeds configured resolution limits")
            source.thumbnail((1024, 1024))
            image = ImageOps.exif_transpose(source).convert("RGB")
    except Image.DecompressionBombError as exc:
        raise ValueError("Image resolution too large. Please resize the photo and try again.") from exc
    except (OSError, SyntaxError, OverflowError, ValueError) as exc:
        raise ValueError("Invalid or corrupt image") from exc
    if image.width < min_size or image.height < min_size:
        raise ValueError("Image too small. Please upload a clearer image.")
    stat = ImageStat.Stat(image)
    if max(stat.stddev) < 3:
        raise ValueError("Image appears blank or near-blank.")
    return image


# Match the trained RGB transform's float32 operation order in byte space.
_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32) * 255
_INV_STD = 1 / (np.array([0.229, 0.224, 0.225], dtype=np.float32) * 255)


def _inference_transform(size: int):
    def transform(*, image: np.ndarray) -> dict[str, torch.Tensor]:
        if image.shape[:2] != (size, size):
            image = cv2.resize(image, (size, size), interpolation=cv2.INTER_LINEAR)
        # Always own the buffer. Overlapping patches share the original pixels.
        normalized = image.astype(np.float32, order="C", copy=True)
        normalized -= _MEAN
        normalized *= _INV_STD
        return {"image": torch.from_numpy(normalized).permute(2, 0, 1)}

    return transform


# Shared by the original detector and the modular prediction service.
gate_transform = _inference_transform(224)
val_transform = _inference_transform(260)
