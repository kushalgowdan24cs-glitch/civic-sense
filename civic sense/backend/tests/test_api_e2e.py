import io
from unittest.mock import AsyncMock, patch

from PIL import Image


def _make_jpeg_bytes(color=(80, 90, 100), size=(80, 80)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _login(client, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_and_reference_data(client):
    assert client.get("/health").status_code == 200
    cats = client.get("/api/v1/categories")
    assert cats.status_code == 200
    assert len(cats.json()) == 8


def test_register_login_and_rbac_enforcement(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newcitizen@example.com",
            "password": "Password@123",
            "full_name": "Test Citizen",
        },
    )
    assert reg.status_code == 201
    citizen_token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "citizen"

    # Citizen MUST be blocked from officer and admin endpoints
    headers = {"Authorization": f"Bearer {citizen_token}"}
    assert client.get("/api/v1/duplicates", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/analytics", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403

    # Officer can access officer endpoints, blocked from admin analytics
    officer_token = _login(client, "officer@civicpulse.demo", "Officer@123")
    off_headers = {"Authorization": f"Bearer {officer_token}"}
    assert client.get("/api/v1/duplicates", headers=off_headers).status_code == 200
    assert client.get("/api/v1/admin/analytics", headers=off_headers).status_code == 403


def test_upload_validation_rejects_non_image(client):
    token = _login(client, "citizen@civicpulse.demo", "Citizen@123")
    resp = client.post(
        "/api/v1/complaints/analyze-image",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("exploit.jpg", b"<script>alert(1)</script>", "image/jpeg")},
    )
    assert resp.status_code == 400


def test_full_complaint_duplicate_priority_workflow_and_analytics(client):
    citizen_token = _login(client, "citizen@civicpulse.demo", "Citizen@123")
    officer_token = _login(client, "officer@civicpulse.demo", "Officer@123")
    admin_token = _login(client, "admin@civicpulse.demo", "Admin@123")

    c_headers = {"Authorization": f"Bearer {citizen_token}"}
    o_headers = {"Authorization": f"Bearer {officer_token}"}
    a_headers = {"Authorization": f"Bearer {admin_token}"}

    mock_ai = {
        "predicted_category_slug": "waterlogging_flooding",
        "predicted_category_name": "Waterlogging and flooding",
        "confidence": 0.25,  # Low AI confidence must NOT reduce priority
        "inference_source": "rule_based_fallback",
        "model_version": "fallback_v1",
        "is_trained_model": False,
        "top_predictions": [],
        "perceptual_hash": "0f0f0f0f0f0f0f0f",
        "embedding": [0.1] * 64,
        "fallback_reason": "Fallback active",
    }

    with patch("app.api.v1.complaints.analyze_image_with_ai", new=AsyncMock(return_value=mock_ai)):
        img_bytes = _make_jpeg_bytes((40, 80, 140))
        analyze_resp = client.post(
            "/api/v1/complaints/analyze-image",
            headers=c_headers,
            files={"file": ("flood.jpg", img_bytes, "image/jpeg")},
        )
        assert analyze_resp.status_code == 200
        staged = analyze_resp.json()

        # Submit high-hazard complaint with low AI confidence -> should still score High/Critical
        comp1 = client.post(
            "/api/v1/complaints",
            headers=c_headers,
            data={
                "category_slug": "waterlogging_flooding",
                "title": "Deep waterlogging with live wire near school",
                "description": "Severe flooding and live wire sparking near school entrance gate.",
                "latitude": "12.9500",
                "longitude": "77.6200",
                "address": "10th Main Road, HSR Layout",
                "ward_or_area": "Ward 99 - HSR",
                "sensitivity_zone": "school_zone",
                "ai_predicted_category_slug": "waterlogging_flooding",
                "ai_confidence": "0.25",
                "ai_inference_source": "rule_based_fallback",
                "staged_file_url": staged["staged_file_url"],
                "staged_storage_key": staged["staged_storage_key"],
                "staged_mime_type": staged["mime_type"],
                "staged_file_size": str(staged["file_size_bytes"]),
                "perceptual_hash": staged["perceptual_hash"],
            },
        )
        assert comp1.status_code == 201, comp1.text
        c1 = comp1.json()
        assert c1["current_priority_level"] in ("High", "Critical")
        assert c1["escalation_eligible"] is True
        assert c1["latest_priority_assessment"]["explanation_json"]["ai_confidence_used"] is False

        # Submit a near-identical duplicate 25 meters away
        comp2 = client.post(
            "/api/v1/complaints",
            headers=c_headers,
            data={
                "category_slug": "waterlogging_flooding",
                "title": "Severe waterlogging outside HSR school",
                "description": "Severe flooding and live wire sparking near school entrance gate!",
                "latitude": "12.9502",
                "longitude": "77.6201",
                "address": "10th Main Road, HSR Layout",
                "ward_or_area": "Ward 99 - HSR",
                "sensitivity_zone": "school_zone",
                "staged_file_url": staged["staged_file_url"],
                "staged_storage_key": staged["staged_storage_key"],
                "staged_mime_type": staged["mime_type"],
                "staged_file_size": str(staged["file_size_bytes"]),
                "perceptual_hash": staged["perceptual_hash"],
            },
        )
        assert comp2.status_code == 201, comp2.text
        c2 = comp2.json()
        assert c2["pending_duplicates_count"] >= 1

    # Officer reviews and confirms duplicate -> increments c1 report_count to 2
    dups = client.get("/api/v1/duplicates", headers=o_headers).json()
    matching = [d for d in dups if d["source_complaint_id"] == c2["id"] and d["target_complaint_id"] == c1["id"]]
    assert len(matching) == 1
    rev = client.post(
        f"/api/v1/duplicates/{matching[0]['id']}/review",
        headers=o_headers,
        json={"decision": "confirmed_duplicate", "notes": "Same flooded school entrance"},
    )
    assert rev.status_code == 200
    assert rev.json()["review_status"] == "confirmed_duplicate"

    c1_refreshed = client.get(f"/api/v1/complaints/{c1['id']}", headers=o_headers).json()
    assert c1_refreshed["report_count"] == 2

    # Officer assigns department, updates status to Resolved, uploads after-image, and tests priority override
    depts = client.get("/api/v1/departments", headers=o_headers).json()
    assign = client.post(
        f"/api/v1/complaints/{c1['id']}/assign",
        headers=o_headers,
        json={"department_id": depts[0]["id"], "notes": "Dispatching drainage crew"},
    )
    assert assign.status_code == 200
    assert assign.json()["status"] == "Assigned"

    override = client.post(
        f"/api/v1/complaints/{c1['id']}/priority-override",
        headers=o_headers,
        json={"new_score": 96.0, "reason": "Live electrical hazard verified on-site by patrol."},
    )
    assert override.status_code == 200
    assert override.json()["current_priority_level"] == "Critical"
    assert override.json()["is_priority_overridden"] is True

    after_img = client.post(
        f"/api/v1/complaints/{c1['id']}/after-image",
        headers=o_headers,
        files={"file": ("fixed.jpg", _make_jpeg_bytes((120, 200, 120)), "image/jpeg")},
    )
    assert after_img.status_code == 200
    assert after_img.json()["image_type"] == "after"

    resolved = client.patch(
        f"/api/v1/complaints/{c1['id']}/status",
        headers=o_headers,
        json={"new_status": "Resolved", "remarks": "Pump cleared floodwater and grid secured."},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "Resolved"

    # Citizen tracking by unique complaint_code
    tracked = client.get(f"/api/v1/complaints/track/{c1['complaint_code']}", headers=c_headers)
    assert tracked.status_code == 200
    assert len(tracked.json()["images"]) == 2
    assert len(tracked.json()["status_history"]) >= 3

    # Citizen receives notifications
    notifs = client.get("/api/v1/notifications", headers=c_headers)
    assert notifs.status_code == 200
    assert notifs.json()["unread_count"] >= 1

    # Admin analytics reflects real DB counts + audit log contains override
    analytics = client.get("/api/v1/admin/analytics", headers=a_headers)
    assert analytics.status_code == 200
    a_data = analytics.json()
    assert a_data["kpis"]["total_complaints"] >= 7
    assert a_data["duplicate_stats"]["confirmed"] >= 1

    audits = client.get("/api/v1/admin/audit-logs", headers=a_headers).json()
    assert any(a["action"] == "PRIORITY_OVERRIDE" for a in audits)
