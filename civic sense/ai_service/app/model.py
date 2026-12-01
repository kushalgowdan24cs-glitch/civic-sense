import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from app.categories import CATEGORY_NAME_MAP, CATEGORY_SLUGS
from app.preprocessing import compute_phash, decode_and_validate_image, preprocess_for_mobilenet


def build_civic_mobilenet(num_classes: int = len(CATEGORY_SLUGS), pretrained_backbone: bool = False):
    weights = MobileNet_V3_Small_Weights.DEFAULT if pretrained_backbone else None
    model = mobilenet_v3_small(weights=weights)
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, num_classes)
    return model


class CivicIssueClassifier:
    """Wraps trained MobileNetV3 civic classifier with an honest rule-based fallback."""

    def __init__(self, weights_path: str, device: str = "cpu"):
        self.weights_path = Path(weights_path)
        self.device = torch.device(device if torch.cuda.is_available() or device == "cpu" else "cpu")
        self.trained_model: Optional[nn.Module] = None
        self.feature_backbone: Optional[nn.Module] = None
        self.model_version = "mobilenet_v3_small_untrained_fallback"
        self.is_trained_model = False
        self._load_models()

    def _load_models(self) -> None:
        if self.weights_path.exists():
            try:
                ckpt = torch.load(self.weights_path, map_location=self.device)
                model = build_civic_mobilenet(num_classes=len(CATEGORY_SLUGS), pretrained_backbone=False)
                state = ckpt.get("model_state_dict", ckpt)
                model.load_state_dict(state)
                model.to(self.device)
                model.eval()
                self.trained_model = model
                self.is_trained_model = True
                self.model_version = ckpt.get("model_version", "civic_mobilenetv3_v1")
                return
            except Exception:
                self.trained_model = None
                self.is_trained_model = False

        # Initialize lightweight feature backbone without network download requirement
        try:
            backbone = mobilenet_v3_small(weights=None)
            backbone.to(self.device)
            backbone.eval()
            self.feature_backbone = backbone
        except Exception:
            self.feature_backbone = None

    def _extract_embedding(self, tensor: torch.Tensor) -> Optional[List[float]]:
        model = self.trained_model or self.feature_backbone
        if model is None:
            return None
        try:
            with torch.no_grad():
                x = model.features(tensor.to(self.device))
                x = model.avgpool(x)
                vec = torch.flatten(x, 1).squeeze(0).cpu().numpy()
                # Compact 64-dim projection for fast JSON storage & cosine similarity
                step = max(1, len(vec) // 64)
                compact = [float(np.mean(vec[i : i + step])) for i in range(0, len(vec), step)][:64]
                norm = float(np.linalg.norm(compact)) or 1.0
                return [round(v / norm, 5) for v in compact]
        except Exception:
            return None

    def _rule_based_visual_fallback(self, bgr_img: np.ndarray) -> Dict[str, Any]:
        """Transparent, deterministic CV heuristic when trained civic weights are absent.

        Confidence is intentionally capped below 0.55 and inference_source is explicitly marked
        'rule_based_fallback' so neither users nor downstream logic mistake it for a trained model.
        """
        hsv = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)

        mean_v = float(np.mean(hsv[:, :, 2])) / 255.0
        mean_s = float(np.mean(hsv[:, :, 1])) / 255.0
        edges = cv2.Canny(gray, 80, 180)
        edge_density = float(np.mean(edges > 0))

        # Blue/cyan ratio for water/flooding cues
        b, g, r = cv2.split(bgr_img.astype(np.float32))
        blue_dominance = float(np.mean((b > r + 15) & (b > g + 5)))
        # Brown/earthy/dark texture for potholes or sewage
        dark_ratio = float(np.mean(gray < 65))

        scores = {slug: 0.08 for slug in CATEGORY_SLUGS}

        if mean_v < 0.25 or dark_ratio > 0.58:
            scores["broken_streetlights"] += 0.34
        if blue_dominance > 0.18:
            scores["waterlogging_flooding"] += 0.30
            scores["water_leakage"] += 0.24
        if edge_density > 0.14 and mean_s < 0.32:
            scores["potholes_roads"] += 0.28
            scores["damaged_infrastructure"] += 0.20
        if mean_s > 0.35 and edge_density > 0.10:
            scores["garbage_waste"] += 0.26
        if dark_ratio > 0.30 and blue_dominance > 0.08:
            scores["drainage_sewage"] += 0.22

        total = sum(scores.values())
        probs = {k: v / total for k, v in scores.items()}
        ranked = sorted(probs.items(), key=lambda x: x[1], reverse=True)

        # Cap reported fallback confidence to prevent false certainty
        top_slug, raw_conf = ranked[0]
        capped_conf = round(min(0.52, max(0.22, raw_conf)), 4)

        top_predictions = [
            {
                "slug": slug,
                "name": CATEGORY_NAME_MAP[slug],
                "confidence": round(min(0.52, p), 4),
            }
            for slug, p in ranked[:3]
        ]

        return {
            "predicted_category_slug": top_slug,
            "predicted_category_name": CATEGORY_NAME_MAP[top_slug],
            "confidence": capped_conf,
            "inference_source": "rule_based_fallback",
            "model_version": self.model_version,
            "is_trained_model": False,
            "top_predictions": top_predictions,
            "fallback_reason": (
                "Civic-specific MobileNetV3 weights are not loaded yet. "
                "Showing rule-based visual heuristic; please verify or select the category."
            ),
        }

    def predict(self, raw_bytes: bytes) -> Dict[str, Any]:
        pil_img, bgr_img = decode_and_validate_image(raw_bytes)
        phash = compute_phash(bgr_img)
        tensor = preprocess_for_mobilenet(pil_img)
        embedding = self._extract_embedding(tensor)

        if self.trained_model is not None and self.is_trained_model:
            with torch.no_grad():
                logits = self.trained_model(tensor.to(self.device))
                probs = torch.softmax(logits, dim=1).squeeze(0).cpu().numpy()
            ranked_idx = np.argsort(probs)[::-1]
            top_idx = int(ranked_idx[0])
            top_slug = CATEGORY_SLUGS[top_idx]
            top_predictions = [
                {
                    "slug": CATEGORY_SLUGS[int(i)],
                    "name": CATEGORY_NAME_MAP[CATEGORY_SLUGS[int(i)]],
                    "confidence": round(float(probs[int(i)]), 4),
                }
                for i in ranked_idx[:3]
            ]
            return {
                "predicted_category_slug": top_slug,
                "predicted_category_name": CATEGORY_NAME_MAP[top_slug],
                "confidence": round(float(probs[top_idx]), 4),
                "inference_source": "trained_model",
                "model_version": self.model_version,
                "is_trained_model": True,
                "top_predictions": top_predictions,
                "perceptual_hash": phash,
                "embedding": embedding,
                "fallback_reason": None,
            }

        fallback = self._rule_based_visual_fallback(bgr_img)
        fallback["perceptual_hash"] = phash
        fallback["embedding"] = embedding
        return fallback


def get_classifier() -> CivicIssueClassifier:
    weights_path = os.getenv(
        "AI_MODEL_WEIGHTS_PATH",
        str(Path(__file__).resolve().parents[1] / "models" / "civic_mobilenetv3.pt"),
    )
    device = os.getenv("AI_DEVICE", "cpu")
    return CivicIssueClassifier(weights_path=weights_path, device=device)
