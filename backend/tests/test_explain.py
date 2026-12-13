"""Explainability: score breakdown, scam-type playbook, genuine signals."""
from app.evidence import extract_evidence
from app.extract import ExtractedInput
from app.legit import legit_signals
from app.models import AIVerdict
from app.rules import run_rules
from app.scamtypes import classify
from app.scoring import build_report

MULE = ("Hiring Payment Processing Assistant (WFH). You will receive client payments into your personal bank account "
        "and transfer the funds to our partner accounts. Keep 8% commission. Contact on Telegram.")
APK = "Congratulations, you are shortlisted. Install AnyDesk so our HR team can complete your onboarding."
GENUINE = ("Further to your interview with our panel, we are pleased to offer you the internship. Reporting manager: "
           "Rahul Menon. Sign the letter on the Infosys candidate portal. Questions: careers@infosys.com")


def test_breakdown_adds_up_without_ai():
    hits = run_rules(MULE)
    r = build_report(MULE, "text", hits, None, False)
    b = r.breakdown
    assert sum(p.points for p in b.rule_points) >= b.rule_score  # capped at 100
    assert b.ai_risk is None and b.ai_weight == 0.0
    assert b.critical_floor == 70 or b.blended >= 70
    assert b.final == r.score


def test_breakdown_shows_floor_when_ai_disagrees():
    hits = run_rules(APK)
    ai = AIVerdict(risk_score=10, summary="s", indicators=[], recommendations=[])
    r = build_report(APK, "text", hits, ai, False, "local")
    assert r.breakdown.blended < 70
    assert r.breakdown.critical_floor == 70 and r.score == 70


def test_mule_classified_with_stage():
    t = classify(run_rules(MULE))
    assert t.id == "money_mule" and t.source == "rules"
    assert t.current_stage == 1 and "bank account" in t.next_move


def test_device_takeover_classified():
    assert classify(run_rules(APK)).id == "device_takeover"


def test_ai_type_used_when_rules_inconclusive():
    t = classify([], "task_scam")
    assert t.id == "task_scam" and t.source == "ai"
    assert classify([], "none") is None


def test_rules_and_ai_agree():
    assert classify(run_rules(MULE), "money_mule").source == "rules+ai"


def test_genuine_signals():
    s = legit_signals(GENUINE, extract_evidence(GENUINE))
    assert s[0].startswith("Uses Infosys's official domain")
    assert "Refers to an interview that already happened" in s
    assert "Names a reporting or hiring manager" in s


def test_pipeline_attaches_explanations(monkeypatch):
    from app import pipeline
    monkeypatch.setattr(pipeline, "analyze_text", lambda text, facts="": None)
    r = pipeline.analyze_extracted(ExtractedInput(MULE, "text"))
    assert r.scam_type["id"] == "money_mule"
    assert r.breakdown.final == r.score
    g = pipeline.analyze_extracted(ExtractedInput(GENUINE, "text"))
    assert g.scam_type is None and g.legit_signals


def test_checked_facts_ground_the_ai():
    from app.pipeline import checked_facts
    f = checked_facts(GENUINE, extract_evidence(GENUINE), [])
    assert "Today's date:" in f
    assert "infosys.com is the official domain of Infosys." in f
    assert "Red-flag rules matched: none." in f
