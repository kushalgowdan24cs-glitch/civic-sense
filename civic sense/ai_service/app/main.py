from typing import List

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.categories import CIVIC_CATEGORIES
from app.model import get_classifier

app = FastAPI(title="CivicPulse AI & Similarity Service", version="1.0.0")
classifier = get_classifier()


class TextSimilarityRequest(BaseModel):
    source_text: str
    candidate_texts: List[str]


class ImageSimilarityRequest(BaseModel):
    hash_a: str
    hash_b: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "civicpulse-ai",
        "model_version": classifier.model_version,
        "is_trained_model": classifier.is_trained_model,
        "supported_categories": [slug for slug, _ in CIVIC_CATEGORIES],
    }


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    raw_bytes = await file.read()
    try:
        return classifier.predict(raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Inference failure: {exc}")


@app.post("/similarity/text")
def text_similarity(payload: TextSimilarityRequest):
    if not payload.candidate_texts:
        return {"similarities": [], "method": "tfidf_cosine"}
    corpus = [payload.source_text or ""] + [t or "" for t in payload.candidate_texts]
    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        matrix = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        return {
            "similarities": [round(float(max(0.0, min(1.0, s))), 4) for s in sims],
            "method": "tfidf_cosine",
        }
    except ValueError:
        return {"similarities": [0.0 for _ in payload.candidate_texts], "method": "tfidf_cosine"}


@app.post("/similarity/image")
def image_similarity(payload: ImageSimilarityRequest):
    if len(payload.hash_a) != len(payload.hash_b):
        raise HTTPException(status_code=400, detail="Perceptual hashes must have equal length.")
    try:
        xor_val = int(payload.hash_a, 16) ^ int(payload.hash_b, 16)
        hamming = xor_val.bit_count()
        total_bits = len(payload.hash_a) * 4
        return {"similarity": round(max(0.0, 1.0 - (hamming / total_bits)), 4), "hamming_distance": hamming}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid hex perceptual hash.")
