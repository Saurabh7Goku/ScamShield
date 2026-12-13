import app.pipeline as pipeline
from app.extract import from_text
from app.hindi import FILL_HI, RULE_TITLES_HI, build_complaint_hi, build_safe_reply_hi, build_warning_hi, is_hindi
from app.rules import RULES, run_rules
from tests.test_actions import report_for

HINDI_SCAM = ("बधाई हो! आपका चयन बिना इंटरव्यू के वर्क फ्रॉम होम जॉब के लिए हुआ है। रोज़ ₹2,500 कमाएँ। "
              "24 घंटे के अंदर ₹1,499 रजिस्ट्रेशन फीस यूपीआई से hr.pay@ybl पर जमा करें और आधार कार्ड "
              "व्हाट्सएप पर भेजें: +91 9123456789")


def test_every_rule_has_a_hindi_title():
    assert {r.id for r in RULES} <= set(RULE_TITLES_HI)


def test_detects_hindi_offers_only():
    assert is_hindi(HINDI_SCAM)
    assert not is_hindi("Congratulations! Pay the registration fee. आधार")  # a stray word isn't a Hindi offer


def test_rules_catch_a_scam_written_in_hindi():
    ids = {h.id for h in run_rules(HINDI_SCAM)}
    assert {"fee_demand", "payment_app", "personal_data", "no_interview", "urgency", "messaging_only",
            "unrealistic_pay"} <= ids


def test_hindi_complaint_keeps_facts_and_blanks():
    r = report_for("Deloitte offer. Pay ₹750 to neha@okicici on WhatsApp +91 9123456789")
    c = build_complaint_hi(r)
    assert "neha@okicici" in c and "+91 9123456789" in c and "₹750" in c
    assert "Deloitte के नाम का गलत इस्तेमाल" in c and "कहाँ मिला: WhatsApp" in c
    assert f"मैंने कितने पैसे दिए: {FILL_HI}" in c
    assert "नौकरी के लिए फ़ीस या डिपॉज़िट माँगा गया है" in c


def test_hindi_reply_and_warning():
    r = report_for("Deloitte offer letter. Pay the registration fee to hr.pay@ybl")
    assert "@deloitte.com" in build_safe_reply_hi(r) and "नमस्ते" in build_safe_reply_hi(r)
    w = build_warning_hi(r)
    assert w.startswith("⚠️ स्कैम अलर्ट") and "hr.pay@ybl" in w and "1930" in w


def test_pipeline_sets_hindi_drafts_and_language(monkeypatch):
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": None)
    r = pipeline.analyze_extracted(from_text(HINDI_SCAM))
    assert r.lang == "hi" and r.level == "high"
    assert "hr.pay@ybl" in r.complaint_hi and r.safe_reply_hi and r.warning_hi
    english = pipeline.analyze_extracted(from_text("Pay Rs 999 registration fee to hr@ybl"))
    assert english.lang == "en" and english.complaint_hi  # Hindi drafts are always available
