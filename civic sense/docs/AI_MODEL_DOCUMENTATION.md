# AI Model Documentation — CivicPulse AI & Similarity Service

> **Integrity Policy**: This document strictly distinguishes between **implemented**, **trained**, and **fallback** behavior. Model training or accuracy metrics will NEVER be fabricated; only verified post-training metrics will be recorded here.

---

## 1. Current Implementation Status
- **Status**: `IMPLEMENTED (Inference Service + Fallback + Training Pipeline Ready; Civic Weights Not Yet Trained)`
- **Implemented**:
  - Dedicated FastAPI inference microservice (`ai_service/app/main.py`) with `/health`, `/predict`, `/similarity/text`, and `/similarity/image`.
  - Image validation & preprocessing (`ai_service/app/preprocessing.py`): `224x224` RGB ImageNet normalization, 64-bit OpenCV DCT perceptual hash (`pHash`), and compact 64-dim MobileNetV3 feature embeddings.
  - Honest rule-based visual fallback (`_rule_based_visual_fallback`) explicitly tagged `inference_source: "rule_based_fallback"` and `is_trained_model: false` with confidence capped at `<= 0.52` whenever civic-trained weights (`models/civic_mobilenetv3.pt`) are absent.
  - Reproducible training & evaluation pipeline (`ai_service/training/dataset_prep.py`, `preprocess.py`, `train.py`, `evaluate.py`).
- **Pending / Not Yet Executed**:
  - Training on a real labeled civic issue image dataset (no civic weights trained yet; therefore no fabricated accuracy metrics are reported).

---

## 2. Planned Model Architecture
- **Backbone**: `MobileNetV3-Small` (via `torchvision.models.mobilenet_v3_small`) with transfer learning.
  - *Rationale*: Lightweight (~2.5M params), fast CPU inference (<50ms/image), well-suited for local and containerized deployment without requiring a GPU.
- **Classifier Head**: Custom linear/dropout head outputting logits for the **8 supported civic issue classes**:
  1. `potholes_roads` — Potholes and damaged roads
  2. `garbage_waste` — Garbage accumulation and overflowing bins
  3. `water_leakage` — Water leakage and pipeline damage
  4. `broken_streetlights` — Broken streetlights
  5. `drainage_sewage` — Drainage and sewage problems
  6. `damaged_infrastructure` — Damaged public infrastructure
  7. `waterlogging_flooding` — Waterlogging and flooding
  8. `other` — Other civic problems
- **Feature Extraction**: Penultimate pooled feature layer (`576`-dim embedding) extracted alongside classification for visual duplicate similarity.

---

## 3. Dataset Strategy & Preparation (`ai_service/training/`)
- **Pipeline Modules**:
  - `dataset_prep.py`: Directory/manifest verification, class distribution check, corrupt-image filtering, stratified `train / val / test` split (`70% / 15% / 15%`).
  - `preprocess.py`: Deterministic inference preprocessing (`Resize(256)` -> `CenterCrop(224)` -> `ToTensor` -> ImageNet mean/std normalization) + training augmentations (`RandomHorizontalFlip`, `ColorJitter`, `RandomResizedCrop`).
  - `train.py`: Two-stage transfer learning (frozen backbone warmup -> fine-tuning upper blocks with AdamW + CosineAnnealingLR + class-weighted CrossEntropyLoss), saving best checkpoint (`model_weights.pt`) + metadata (`model_meta.json`).
  - `evaluate.py`: Computes accuracy, macro/weighted precision, recall, F1-score, per-class metrics, and confusion matrix on held-out test split.
- **Dataset Source Plan**: During Phase 5, we will inspect available datasets or construct a verified benchmark dataset from reproducible open/curated sources, documenting exact image counts, provenance, and limitations before reporting any evaluation metrics.

---

## 4. Prediction Workflow & Honest Fallback Mechanism

```mermaid
flowchart TD
    Upload["Citizen Image Upload"] --> Validate["Validate Magic Bytes, Dimensions & Decode via OpenCV/PIL"]
    Validate -->|"Invalid"| Reject["400 Validation Error"]
    Validate -->|"Valid"| CheckWeights{"Trained Civic Weights Loaded?"}
    CheckWeights -->|"Yes"| Inference["MobileNetV3 Forward Pass + Softmax"]
    Inference --> ReturnModel["Return Prediction (inference_source='trained_model')"]
    CheckWeights -->|"No / Inference Error"| Fallback["Visual Heuristic + Explicit Unavailable Notice"]
    Fallback --> ReturnFallback["Return Result (inference_source='rule_based_fallback')"]
```

### Confidence Interpretation
- Softmax probability of the top predicted class in `[0.0, 1.0]`.
- **High Confidence (`>= 0.75`)**: Pre-selects predicted category with green confidence badge; citizen can still override.
- **Moderate/Low Confidence (`< 0.75`)**: Highlights top-2 suggestions and prompts citizen to verify/select manually.
- **Priority Rule**: Low AI confidence **never** reduces issue severity or priority score.

---

## 5. Duplicate Image & Text Similarity
- **Perceptual Hashing**: 64-bit `pHash` via `imagehash` / OpenCV DCT, enabling fast Hamming-distance comparison (`similarity = 1 - hamming_distance / 64`).
- **Text Similarity**: SentenceTransformers (`all-MiniLM-L6-v2`) when model cache/runtime is available, with automatic Scikit-learn `TfidfVectorizer` cosine similarity fallback (explicitly tagged in similarity metadata).

---

## 6. Model Limitations (Documented Upfront)
1. Nighttime or heavily motion-blurred photos (especially broken streetlights) have lower visual signal and rely more on citizen confirmation.
2. Visually similar categories (e.g., `water_leakage` vs `waterlogging_flooding` vs `drainage_sewage`) may overlap and benefit from user description context.
3. Domain shift between training photos and local municipal camera conditions requires periodic fine-tuning on officer-verified complaint images.
