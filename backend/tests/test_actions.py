from app.actions import FILL, build_complaint, build_safe_reply
from app.brands import check_impersonation
from app.evidence import extract_evidence
from app.rules import run_rules
from app.scoring import build_report


def report_for(text):
    ev = extract_evidence(text)
    r = build_report(text, "text", run_rules(text) + check_impersonation(text, ev), None, False)
    r.evidence = ev
    r.claimed_company = "Deloitte" if "Deloitte" in text else None
    return r


def test_complaint_lists_identifiers_and_never_invents():
    r = report_for("Deloitte offer. Pay ₹750 to neha@okicici on WhatsApp +91 9123456789")
    c = build_complaint(r)
    assert "neha@okicici" in c and "+91 9123456789" in c and "₹750" in c
    assert "impersonating Deloitte" in c and "Received via: WhatsApp" in c
    assert f"Money paid by me: {FILL}" in c  # facts we can't know stay as blanks


def test_complaint_with_no_identifiers():
    c = build_complaint(report_for("Congratulations, you are selected. Pay the registration fee."))
    assert "UPI ID(s): none found" in c


def test_safe_reply_names_official_domain():
    assert "@deloitte.com" in build_safe_reply(report_for("Deloitte offer letter"))


def test_safe_reply_without_company():
    assert "your company" in build_safe_reply(report_for("Data entry job, pay fee"))
