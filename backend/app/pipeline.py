"""One analysis path shared by the web API and the Telegram bot."""
from app.actions import build_complaint, build_safe_reply
from app.hindi import build_complaint_hi, build_safe_reply_hi, build_warning_hi, is_hindi
from datetime import date

from app.brands import FREE_MAIL, _find_brand, check_impersonation, claimed_company
from app.evidence import Evidence, extract_evidence, registrable_domain
from app.extract import ExtractedInput
from app.legit import legit_signals
from app.llm import analyze_text
from app.models import Indicator, Report
from app.rules import run_rules
from app.scamtypes import classify
from app.scoring import MAX_AI_CHARS, build_report
from app.stats import seen_before


def checked_facts(text: str, ev: Evidence, hits: list[Indicator]) -> str:
    """What our deterministic checks verified, handed to the AI so it reasons from facts, not guesses."""
    lines = [f"Today's date: {date.today():%d %B %Y}."]
    found = _find_brand(text)
    for d in ev.domains:
        reg = registrable_domain(d)
        if found and reg in found[0].domains:
            lines.append(f"{d} is the official domain of {found[0].name}.")
        elif reg in FREE_MAIL:
            lines.append(f"{d} is a free personal email provider.")
        else:
            lines.append(f"{d} is not a known official company domain.")
    lines.append("Red-flag rules matched: " + (", ".join(h.title for h in hits) if hits else "none") + ".")
    return "\n".join(lines)


_KIND_NAME = {"upi": "UPI ID", "phone": "Phone number", "email": "Email"}


def _repeat_hits(text: str, repeats: list[dict]) -> list[Indicator]:
    """One critical red flag for the most-seen repeat contact, highlighted where it appears in the offer."""
    if not repeats:
        return []
    top = max(repeats, key=lambda r: r["count"])
    n = top["count"]
    at = text.lower().find(top["value"].lower())
    return [Indicator(
        id="known_scammer", severity="critical", source="rule", evidence=top["value"],
        title=f"{_KIND_NAME[top['kind']]} {top['value']} was flagged in {n} earlier check{'s' if n > 1 else ''}",
        explanation=(f"Offers checked on this device before were rated likely scams and contained {top['value']}. "
                     "Scammers reuse the same UPI IDs, numbers and emails across many fake offers."),
        start=at if at >= 0 else None, end=at + len(top["value"]) if at >= 0 else None)]


def analyze_extracted(extracted: ExtractedInput, use_ai: bool = True) -> Report:
    """use_ai=False gives an instant rules-only preview (the web app shows it while the AI is still reading)."""
    full = extracted.text
    evidence = extract_evidence(full)
    hits = run_rules(full) + check_impersonation(full, evidence)
    repeats = seen_before(evidence)
    hits += _repeat_hits(full, repeats)
    truncated = len(full) > MAX_AI_CHARS
    result = analyze_text(full[:MAX_AI_CHARS], checked_facts(full, evidence, hits)) if use_ai else None
    verdict, provider = result if result else (None, None)
    report = build_report(full, extracted.input_type, hits, verdict, truncated, provider)
    report.evidence = evidence
    report.claimed_company = claimed_company(full)

    # Explainability: which scam playbook this follows, and what looks genuine (rules first, then the AI's view).
    scam = classify(hits, verdict.scam_type if verdict else None)
    if scam and report.level != "low":
        report.scam_type = scam.model_dump()
    seen: set[str] = set()
    report.legit_signals = [s for s in legit_signals(full, evidence) + report.legit_signals
                            if not (s.lower() in seen or seen.add(s.lower()))][:6]

    report.complaint = build_complaint(report)
    report.safe_reply = build_safe_reply(report)
    report.complaint_hi = build_complaint_hi(report)
    report.safe_reply_hi = build_safe_reply_hi(report)
    report.warning_hi = build_warning_hi(report)
    report.lang = "hi" if is_hindi(report.text) else "en"
    report.seen_before = repeats
    return report
