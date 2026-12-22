from io import BytesIO

import albumentations as A
from albumentations.pytorch import ToTensorV2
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


def _inference_transform(size: int) -> A.Compose:
    return A.Compose([
        A.Resize(size, size),
        A.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ToTensorV2(),
    ])


# Shared by the original detector and the modular prediction service.
gate_transform = _inference_transform(224)
val_transform = _inference_transform(260)
