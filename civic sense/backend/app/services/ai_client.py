import hashlib
import io
from typing import Any, Dict, List, Optional

import httpx
from PIL import Image

from app.core.config import get_settings


def _compute_local_dhash(image_bytes: bytes) -> Optional[str]:
    """Compute a 64-bit difference hash locally if the AI service is offline."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            gray = img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
            pixels = list(gray.getdata())
            bits = 0
            for row in range(8):
                for col in range(8):
                    left = pixels[row * 9 + col]
                    right = pixels[row * 9 + col + 1]
                    bits = (bits << 1) | (1 if left > right else 0)
            return f"{bits:016x}"
    except Exception:
        return hashlib.sha256(image_bytes).hexdigest()[:16]


async def analyze_image_with_ai(image_bytes: bytes, filename: str, mime_type: str) -> Dict[str, Any]:
    """Call external AI microservice for image classification + pHash/embedding.

    If AI service is unreachable or returns an error, returns an explicit fallback result
    without fabricating trained-model predictions.
    """
    settings = get_settings()
    url = f"{settings.AI_SERVICE_URL.rstrip('/')}/predict"
    try:
        async with httpx.AsyncClient(timeout=settings.AI_SERVICE_TIMEOUT_SECONDS) as client:
            files = {"file": (filename, image_bytes, mime_type)}
            resp = await client.post(url, files=files)
            resp.raise_for_status()
            data = resp.json()
            return data
    except Exception as exc:
        local_hash = _compute_local_dhash(image_bytes)
        return {
            "predicted_category_slug": None,
            "predicted_category_name": None,
            "confidence": 0.0,
            "inference_source": "rule_based_fallback",
            "model_version": "unavailable",
            "is_trained_model": False,
            "top_predictions": [],
            "perceptual_hash": local_hash,
            "embedding": None,
            "fallback_reason": f"AI inference service unavailable ({type(exc).__name__}). Please select the issue category manually.",
        }


def compute_text_similarity_sync(
    source_text: str, candidate_texts: List[str]
) -> Optional[List[float]]:
    """Ask AI service for semantic/TF-IDF text cosine similarities; return None on failure."""
    if not candidate_texts:
        return []
    settings = get_settings()
    url = f"{settings.AI_SERVICE_URL.rstrip('/')}/similarity/text"
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.post(
                url,
                json={"source_text": source_text, "candidate_texts": candidate_texts},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("similarities")
    except Exception:
        return None
