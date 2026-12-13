"""Merge rule hits and the AI verdict into one explainable Report."""
from app.models import AIVerdict, Indicator, InputType, Report, RulePoints, ScoreBreakdown
from app.rules import CRITICAL_IDS, RULE_WEIGHTS, rule_score

MAX_AI_CHARS = 20_000
CRITICAL_FLOOR = 70
RULE_SHARE = 0.5  # final = 50% rules + 50% AI, then the critical floor
MAX_RECOMMENDATIONS = 8

BASE_RECOMMENDATIONS = [
    "Never pay any fee to get a job or internship.",
    "Verify the offer on the company's official careers page or LinkedIn.",
    "Report fraud at cybercrime.gov.in or call the 1930 helpline.",
]

RULE_ADVICE = {
    "fee_demand": "Do not pay the fee or 'refundable' deposit — genuine employers cover hiring costs.",
    "payment_app": "Do not send money via UPI, wallets, gift cards or crypto to anyone offering a job.",
    "task_scam": "Stop engaging: 'like and earn' tasks escalate into demands to invest your own money.",
    "free_email": "Check the sender's domain matches the company's official website before replying.",
    "personal_data": "Do not share Aadhaar, PAN, bank details or OTPs until you verify the company independently.",
    "messaging_only": "Ask for communication through the company's official email or careers portal.",
    "no_interview": "Ask for a formal interview with a named panel; refuse offers that skip assessment.",
    "unrealistic_pay": "Compare the pay with the same role on trusted job portals — if it's far higher, it's bait.",
    "urgency": "Take your time — a real offer will still be there after you verify it.",
    "guarantee": "Treat any 'guaranteed job' promise as a red flag.",
    "short_link": "Don't open shortened links; type the company's official website yourself.",
    "impersonation": "Contact the company yourself through its official website or LinkedIn page and ask if this offer is real.",
    "lookalike_domain": "Don't enter any details on the look-alike website; it is not the real company.",
    "money_mule": "Never let anyone use your bank account or UPI to receive and forward money — it's a crime even if you didn't know.",
    "device_takeover": "Don't install APK files or AnyDesk/TeamViewer, and never share your screen with a recruiter.",
    "qr_receive": "Never scan a QR code or enter your UPI PIN to receive money — that only sends money out.",
    "tourist_visa_work": "Don't travel abroad for work on a tourist visa. Verify the employer with the Indian embassy and use only MEA-registered agents (emigrate.gov.in).",
    "overseas_job": "Check the employer and agent on emigrate.gov.in and with the Indian embassy before accepting any overseas job.",
    "credential_phish": "Don't enter your email password on any page linked from a job message.",
    "fake_cheque": "Don't pay any 'vendor' with your own money, even if you've been sent a cheque.",
    "parcel_reshipping": "Refuse any job that involves receiving and forwarding parcels for strangers.",
    "chat_interview": "Insist on a video or in-person interview with named people from the company.",
    "unsolicited": "Ask yourself whether you actually applied for this job. If not, be very careful.",
}

_SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def level_for(score: int) -> tuple[str, str]:
    if score >= 60:
        return "high", "Likely scam"
    if score >= 30:
        return "medium", "Be careful"
    return "low", "Looks legitimate – still verify"


def locate_quote(text: str, quote: str) -> tuple[int, int] | None:
    quote = (quote or "").strip()
    if not quote:
        return None
    i = text.lower().find(quote.lower())
    return (i, i + len(quote)) if i >= 0 else None


def build_report(text: str, input_type: InputType, rule_hits: list[Indicator], ai: AIVerdict | None,
                 truncated: bool, ai_provider: str | None = None) -> Report:
    r_score = rule_score(rule_hits)
    indicators = list(rule_hits)
    ai_risk: int | None = None

    if ai is not None:
        ai_risk = max(0, min(100, ai.risk_score))
        score = round(RULE_SHARE * r_score + (1 - RULE_SHARE) * ai_risk)
        summary = ai.summary
        rule_spans = [(h.start, h.end) for h in rule_hits if h.start is not None]
        for i, ind in enumerate(ai.indicators):
            span = locate_quote(text, ind.quote)
            if span and any(s < span[1] and span[0] < e for s, e in rule_spans):
                continue  # the AI is pointing at text a rule already flagged: don't list it twice
            indicators.append(Indicator(id=f"ai_{i}", title=ind.title, severity=ind.severity,
                                        explanation=ind.explanation, evidence=ind.quote,
                                        start=span[0] if span else None, end=span[1] if span else None,
                                        source="ai"))
    else:
        score = r_score
        summary = f"AI analysis unavailable – result based on {len(rule_hits)} red-flag rules."

    blended = score
    floor_applied = any(h.id in CRITICAL_IDS for h in rule_hits) and score < CRITICAL_FLOOR
    if any(h.id in CRITICAL_IDS for h in rule_hits):
        score = max(score, CRITICAL_FLOOR)
    score = max(0, min(100, score))
    breakdown = ScoreBreakdown(
        rule_points=[RulePoints(id=h.id, title=h.title, points=RULE_WEIGHTS.get(h.id, 0)) for h in rule_hits],
        rule_score=r_score, ai_risk=ai_risk,
        rule_weight=RULE_SHARE if ai is not None else 1.0, ai_weight=(1 - RULE_SHARE) if ai is not None else 0.0,
        blended=blended, critical_floor=CRITICAL_FLOOR if floor_applied else None, final=score)
    indicators.sort(key=lambda h: (_SEVERITY_ORDER[h.severity], h.source != "rule"))

    extra: list[str] = [RULE_ADVICE[h.id] for h in rule_hits if h.id in RULE_ADVICE]
    if ai is not None:
        extra += ai.recommendations
    seen = set(BASE_RECOMMENDATIONS)
    deduped = [r for r in extra if not (r in seen or seen.add(r))]
    recommendations = deduped[: MAX_RECOMMENDATIONS - len(BASE_RECOMMENDATIONS)] + BASE_RECOMMENDATIONS

    level, label = level_for(score)
    return Report(score=score, level=level, label=label, summary=summary, text=text, truncated=truncated,
                  indicators=indicators, recommendations=recommendations, ai_used=ai is not None,
                  ai_provider=ai_provider if ai is not None else None, input_type=input_type,
                  breakdown=breakdown, ai_reasoning=ai.reasoning if ai is not None else [],
                  legit_signals=ai.legit_signals if ai is not None else [])
