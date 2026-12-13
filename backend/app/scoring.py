"""Merge rule hits and the AI verdict into one explainable Report."""
from app.models import AIVerdict, Indicator, InputType, Report
from app.rules import CRITICAL_IDS, rule_score

MAX_AI_CHARS = 20_000
CRITICAL_FLOOR = 70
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

    if ai is not None:
        ai_risk = max(0, min(100, ai.risk_score))
        score = round(0.5 * r_score + 0.5 * ai_risk)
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

    if any(h.id in CRITICAL_IDS for h in rule_hits):
        score = max(score, CRITICAL_FLOOR)
    score = max(0, min(100, score))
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
                  ai_provider=ai_provider if ai is not None else None, input_type=input_type)
