from app.rules import rule_score, run_rules


def ids(text):
    return {h.id for h in run_rules(text)}


def test_fee_and_upi():
    assert {"fee_demand", "payment_app"} <= ids("Pay Rs. 1999 registration fee via UPI to confirm")


def test_hinglish_fee():
    assert "fee_demand" in ids("Joining ke liye 1500 rs registration fees bharna hoga")


def test_rupee_symbol():
    assert "fee_demand" in ids("A refundable deposit of ₹2,500 is required")


def test_free_email_and_whatsapp():
    assert {"free_email", "messaging_only"} <= ids("Contact HR at tcs.hr.recruit@gmail.com on WhatsApp")


def test_task_scam():
    assert "task_scam" in ids("Earn 3000 daily, just like YouTube videos")


def test_offsets_point_at_evidence():
    t = "Hello. Kindly pay the security deposit today."
    h = next(h for h in run_rules(t) if h.id == "fee_demand")
    assert t[h.start:h.end] == h.evidence


def test_genuine_text_is_clean():
    assert ids(
        "We are pleased to offer you the role of Software Engineer Intern at Infosys. "
        "Your interview on 2 Dec was successful. Stipend: 25,000 per month. Reply to careers@infosys.com."
    ) == set()


def test_rule_score_caps_at_100():
    assert rule_score(run_rules("registration fee via UPI, like videos, gmail.com aadhaar whatsapp no interview")) == 100
