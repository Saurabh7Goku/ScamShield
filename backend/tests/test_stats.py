from datetime import datetime, timedelta, timezone

import app.pipeline as pipeline
from app import stats
from app.extract import from_text
from app.main import app  # noqa: F401  (import check: endpoints wire up)
from fastapi.testclient import TestClient

SCAM = ("Amazon internship, no interview. Pay Rs 1,499 registration fee to amazonhr.pay@ybl within 24 hours. "
        "WhatsApp +91 98765 43210, mail amazon.jobs.hr@gmail.com")
GENUINE = "Thank you for interviewing with us last week. Your offer letter is on the candidate portal. No fees are charged."


def check(text, monkeypatch, source="web", when=None):
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": None)
    r = pipeline.analyze_extracted(from_text(text))
    stats.record(r, source, now=when)
    return r


def test_record_stores_no_offer_text(monkeypatch):
    check(SCAM, monkeypatch)
    with stats._connect() as con:
        row = dict(con.execute("SELECT * FROM checks").fetchone())
    assert "registration" not in str(row) and row["level"] == "high"


def test_summary_counts_patterns_flags_and_identifiers(monkeypatch):
    check(SCAM, monkeypatch)
    check(SCAM.replace("Amazon", "Flipkart"), monkeypatch, source="telegram")
    check(GENUINE, monkeypatch)
    s = stats.summary(7)
    assert s["total"] == 3 and s["levels"]["high"] == 2 and s["levels"]["low"] == 1
    assert s["sources"] == {"web": 2, "telegram": 1}
    assert s["flags"][0]["count"] == 2 and any(f["id"] == "fee_demand" for f in s["flags"])
    upi = next(i for i in s["identifiers"] if i["kind"] == "upi")
    assert upi["value"] == "amazonhr.pay@ybl" and upi["count"] == 2
    assert sum(d["high"] for d in s["by_day"]) == 2 and len(s["by_day"]) == 7


def test_old_checks_fall_outside_the_period(monkeypatch):
    check(SCAM, monkeypatch, when=datetime.now(timezone.utc) - timedelta(days=40))
    assert stats.summary(30)["total"] == 0 and stats.summary(60)["total"] == 1


def test_repeat_scammer_is_flagged_on_the_next_offer(monkeypatch):
    first = check(SCAM, monkeypatch)
    assert first.seen_before == []
    # A different message from the same fraudster: same UPI ID, number written differently.
    again = check("Data entry job! Pay Rs 999 kit fee to AmazonHR.pay@ybl. Call 9876543210", monkeypatch)
    kinds = {s["kind"]: s["count"] for s in again.seen_before}
    assert kinds == {"upi": 1, "phone": 1}
    flag = next(i for i in again.indicators if i.id == "known_scammer")
    assert flag.severity == "critical" and "1 earlier check" in flag.title
    assert again.score >= 70 and again.text[flag.start:flag.end].lower() == "amazonhr.pay@ybl"


def test_demo_rows_never_trigger_repeat_warnings(monkeypatch):
    stats.seed_demo(n=50)
    r = check(SCAM, monkeypatch)
    assert r.seen_before == []
    assert stats.summary(30)["demo"] == 50
    assert stats.clear_demo() == 50


def test_batch_alert_in_both_languages(monkeypatch):
    check(SCAM, monkeypatch)
    s = stats.summary(7)
    en = stats.batch_alert(s, "en", "http://college.example/check")
    assert "amazonhr.pay@ybl" in en and "1930" in en and "http://college.example/check" in en
    hi = stats.batch_alert(s, "hi")
    assert "प्लेसमेंट सेल" in hi and "amazonhr.pay@ybl" in hi


def test_api_records_full_checks_but_not_previews(monkeypatch):
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": None)
    client = TestClient(app)
    client.post("/api/analyze", data={"text": SCAM, "ai": "false"})
    client.post("/api/analyze", data={"text": SCAM})
    body = client.get("/api/stats?days=7").json()
    assert body["total"] == 1
    assert "amazonhr.pay@ybl" in client.get("/api/stats/alert?days=7").json()["text"]
