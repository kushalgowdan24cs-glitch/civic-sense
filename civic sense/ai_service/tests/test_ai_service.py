import io

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

client = TestClient(app)


def _make_png_bytes(color=(30, 30, 30), size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert len(data["supported_categories"]) == 8
    assert isinstance(data["is_trained_model"], bool)


def test_predict_valid_image_honest_fallback():
    img_bytes = _make_png_bytes(color=(20, 20, 20))
    resp = client.post("/predict", files={"file": ("night.png", img_bytes, "image/png")})
    assert resp.status_code == 200
    data = resp.json()
    assert data["predicted_category_slug"] in {
        "potholes_roads",
        "garbage_waste",
        "water_leakage",
        "broken_streetlights",
        "drainage_sewage",
        "damaged_infrastructure",
        "waterlogging_flooding",
        "other",
    }
    assert 0.0 <= data["confidence"] <= 1.0
    assert data["inference_source"] in ("trained_model", "rule_based_fallback")
    assert len(data["perceptual_hash"]) == 16


def test_predict_rejects_corrupt_bytes():
    resp = client.post("/predict", files={"file": ("bad.png", b"not-an-image", "image/png")})
    assert resp.status_code == 400


def test_text_and_image_similarity():
    resp = client.post(
        "/similarity/text",
        json={
            "source_text": "Deep pothole near hospital main gate",
            "candidate_texts": [
                "Huge pothole outside hospital entrance gate",
                "Broken streetlight at park avenue",
            ],
        },
    )
    assert resp.status_code == 200
    sims = resp.json()["similarities"]
    assert sims[0] > sims[1]

    img1 = _make_png_bytes(color=(100, 120, 140))
    p1 = client.post("/predict", files={"file": ("a.png", img1, "image/png")}).json()["perceptual_hash"]
    sim_resp = client.post("/similarity/image", json={"hash_a": p1, "hash_b": p1})
    assert sim_resp.status_code == 200
    assert sim_resp.json()["similarity"] == 1.0
