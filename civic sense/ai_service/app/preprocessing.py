import io
from typing import Tuple

import cv2
import numpy as np
from PIL import Image
import torch
from torchvision import transforms

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

EVAL_TRANSFORM = transforms.Compose(
    [
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ]
)


def decode_and_validate_image(raw_bytes: bytes) -> Tuple[Image.Image, np.ndarray]:
    """Decode raw bytes into RGB PIL Image and BGR OpenCV array."""
    if not raw_bytes:
        raise ValueError("Empty image payload.")
    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        pil_img.verify()
        pil_img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    except Exception as exc:
        raise ValueError(f"Invalid or corrupted image file: {exc}") from exc
    if pil_img.width < 16 or pil_img.height < 16:
        raise ValueError("Image resolution too small (minimum 16x16).")
    rgb_np = np.array(pil_img)
    bgr_np = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2BGR)
    return pil_img, bgr_np


def preprocess_for_mobilenet(pil_img: Image.Image) -> torch.Tensor:
    return EVAL_TRANSFORM(pil_img).unsqueeze(0)


def compute_phash(bgr_img: np.ndarray) -> str:
    """Compute a 64-bit DCT perceptual hash (pHash) via OpenCV."""
    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    dct = cv2.dct(resized)
    dct_low = dct[:8, :8]
    # Exclude DC component (0,0) when computing median threshold
    flat = dct_low.flatten()
    median_val = float(np.median(flat[1:]))
    bits = 0
    for val in flat:
        bits = (bits << 1) | (1 if val > median_val else 0)
    return f"{bits:016x}"
