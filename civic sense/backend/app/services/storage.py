import io
from pathlib import Path
from typing import Tuple
import uuid

from PIL import Image, ImageOps

from app.core.config import get_settings
from app.core.exceptions import AppException

ALLOWED_MIME_TYPES = {
    "JPEG": ("image/jpeg", ".jpg"),
    "PNG": ("image/png", ".png"),
    "WEBP": ("image/webp", ".webp"),
}


def validate_and_sanitize_image(raw_bytes: bytes) -> Tuple[bytes, str, str]:
    """Validate image magic bytes/content via Pillow and re-encode to strip EXIF metadata."""
    settings = get_settings()
    if not raw_bytes:
        raise AppException(400, "Uploaded file is empty.", "EMPTY_FILE")
    if len(raw_bytes) > settings.max_upload_bytes:
        raise AppException(
            413,
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
            "FILE_TOO_LARGE",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_MIME_TYPES:
                raise AppException(
                    400,
                    "Unsupported image format. Allowed formats: JPEG, PNG, WEBP.",
                    "UNSUPPORTED_MEDIA_TYPE",
                )
            img.verify()

        with Image.open(io.BytesIO(raw_bytes)) as img2:
            img2 = ImageOps.exif_transpose(img2)
            mime_type, ext = ALLOWED_MIME_TYPES[fmt]
            if fmt == "JPEG" and img2.mode not in ("RGB", "L"):
                img2 = img2.convert("RGB")
            elif fmt in ("PNG", "WEBP") and img2.mode not in ("RGB", "RGBA", "L"):
                img2 = img2.convert("RGBA")

            out_buf = io.BytesIO()
            save_kwargs = {"quality": 90} if fmt in ("JPEG", "WEBP") else {"optimize": True}
            img2.save(out_buf, format=fmt, **save_kwargs)
            return out_buf.getvalue(), mime_type, ext
    except AppException:
        raise
    except Exception as exc:
        raise AppException(400, f"Invalid or corrupted image file: {exc}", "INVALID_IMAGE")


def save_upload_bytes(sanitized_bytes: bytes, ext: str, subdir: str = "complaints") -> Tuple[str, str]:
    """Persist sanitized image bytes to configured local storage and return (storage_key, file_url)."""
    settings = get_settings()
    base_dir = Path(settings.LOCAL_UPLOAD_DIR).resolve()
    target_dir = (base_dir / subdir).resolve()
    if not str(target_dir).startswith(str(base_dir)):
        raise AppException(400, "Invalid storage path.", "INVALID_PATH")
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{ext}"
    file_path = target_dir / filename
    file_path.write_bytes(sanitized_bytes)

    storage_key = f"{subdir}/{filename}"
    file_url = f"/media/{storage_key}"
    return storage_key, file_url
