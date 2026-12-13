import pytest
from fastapi.testclient import TestClient

import app.main as main
import app.pipeline as pipeline


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": None)


@pytest.fixture
def client():
    return TestClient(main.app)


def test_text_scam_is_high(client):
    r = client.post("/api/analyze", data={"text": "Pay Rs 1500 registration fee via UPI. No interview needed."})
    assert r.status_code == 200 and r.json()["level"] == "high" and r.json()["ai_used"] is False


def test_no_input_is_400(client):
    r = client.post("/api/analyze", data={"text": "   "})
    assert r.status_code == 400 and "Provide" in r.json()["detail"]


def test_two_inputs_is_400(client):
    r = client.post("/api/analyze", data={"text": "hi", "url": "https://example.com"})
    assert r.status_code == 400


def test_bad_file_type_is_400(client):
    r = client.post("/api/analyze", files={"file": ("a.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 400


def test_long_text_flags_truncated(client):
    r = client.post("/api/analyze", data={"text": "word " * 5000})
    assert r.json()["truncated"] is True


def test_samples_listed(client):
    assert {s["id"] for s in client.get("/api/samples").json()} == {"obvious_scam", "subtle_scam", "no_fee_mule", "no_fee_overseas", "hindi_whatsapp", "genuine_offer"}


def test_report_has_evidence_and_actions(client):
    text = "Amazon internship! Pay Rs 999 fee to hr.pay@ybl. Mail amazon.jobs.hr@gmail.com, call 9876543210"
    r = client.post("/api/analyze", data={"text": text}).json()
    assert r["evidence"]["upi_ids"] == ["hr.pay@ybl"]
    assert r["claimed_company"] == "Amazon"
    assert "impersonation" in {i["id"] for i in r["indicators"]}
    assert "hr.pay@ybl" in r["complaint"] and "9876543210" in r["complaint"]
    assert "@amazon.com" in r["safe_reply"]


@pytest.mark.parametrize("sid,check", [
    ("obvious_scam", lambda r: r["level"] == "high"),
    ("subtle_scam", lambda r: r["score"] >= 30),
    ("genuine_offer", lambda r: r["level"] == "low"),
    ("no_fee_mule", lambda r: r["level"] == "high" and r["scam_type"]["id"] == "money_mule"),
    ("no_fee_overseas", lambda r: r["level"] == "high" and r["scam_type"]["id"] == "overseas_trafficking"),
])
def test_samples_rules_only(client, sid, check):
    text = next(s["text"] for s in client.get("/api/samples").json() if s["id"] == sid)
    r = client.post("/api/analyze", data={"text": text}).json()
    assert check(r), r


def test_rules_only_preview_skips_ai(monkeypatch, client):
    from app import pipeline
    called = []
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": called.append(1))
    r = client.post("/api/analyze", data={"text": "Pay registration fee of Rs 999 via UPI", "ai": "false"}).json()
    assert called == [] and r["ai_used"] is False and r["level"] == "high"
