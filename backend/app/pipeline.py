"""One analysis path shared by the web API and the Telegram bot."""
from app.actions import build_complaint, build_safe_reply
from app.brands import check_impersonation, claimed_company
from app.evidence import extract_evidence
from app.extract import ExtractedInput
from app.llm import analyze_text
from app.models import Report
from app.rules import run_rules
from app.scoring import MAX_AI_CHARS, build_report


def analyze_extracted(extracted: ExtractedInput) -> Report:
    full = extracted.text
    evidence = extract_evidence(full)
    hits = run_rules(full) + check_impersonation(full, evidence)
    truncated = len(full) > MAX_AI_CHARS
    result = analyze_text(full[:MAX_AI_CHARS])
    verdict, provider = result if result else (None, None)
    report = build_report(full, extracted.input_type, hits, verdict, truncated, provider)
    report.evidence = evidence
    report.claimed_company = claimed_company(full)
    report.complaint = build_complaint(report)
    report.safe_reply = build_safe_reply(report)
    return report
