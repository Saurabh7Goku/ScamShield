"""Shared data shapes. The Report JSON is the contract with the Next.js frontend."""
from typing import Literal

from pydantic import BaseModel

from app.evidence import Evidence

Severity = Literal["critical", "high", "medium", "low"]
InputType = Literal["text", "pdf", "image", "url"]


class Indicator(BaseModel):
    id: str
    title: str
    severity: Severity
    explanation: str
    evidence: str
    start: int | None = None
    end: int | None = None
    source: Literal["rule", "ai"]


class AIIndicator(BaseModel):
    title: str
    explanation: str
    quote: str
    severity: Severity


ScamTypeId = Literal["advance_fee", "task_scam", "money_mule", "device_takeover", "identity_theft",
                     "overseas_trafficking", "fake_cheque", "impersonation", "other", "none"]


class AIVerdict(BaseModel):
    # Field order matters: the local model writes JSON in this order, so it reasons before it scores.
    reasoning: list[str] = []
    legit_signals: list[str] = []
    scam_type: ScamTypeId = "none"
    risk_score: int
    summary: str
    indicators: list[AIIndicator]
    recommendations: list[str]


class RulePoints(BaseModel):
    id: str
    title: str
    points: int


class ScoreBreakdown(BaseModel):
    """How the final number was computed — every point is accounted for."""
    rule_points: list[RulePoints]
    rule_score: int          # sum of rule points, capped at 100
    ai_risk: int | None      # the AI's own 0–100 estimate, if it ran
    rule_weight: float
    ai_weight: float
    blended: int             # before the critical floor
    critical_floor: int | None  # set when a critical red flag raised the score to this minimum
    final: int


class Report(BaseModel):
    score: int
    level: Literal["low", "medium", "high"]
    label: str
    summary: str
    text: str
    truncated: bool
    indicators: list[Indicator]
    recommendations: list[str]
    ai_used: bool
    ai_provider: str | None = None
    input_type: InputType
    evidence: Evidence = Evidence()
    claimed_company: str | None = None
    complaint: str = ""
    safe_reply: str = ""
    # Hindi drafts, built from the same facts. `lang` is "hi" when the offer itself is written in Hindi.
    complaint_hi: str = ""
    safe_reply_hi: str = ""
    warning_hi: str = ""
    lang: Literal["en", "hi"] = "en"
    # Scammer contacts in this offer that earlier likely-scam checks on this device already contained.
    seen_before: list[dict] = []
    breakdown: ScoreBreakdown | None = None
    scam_type: dict | None = None        # app.scamtypes.ScamTypeResult as a dict
    ai_reasoning: list[str] = []
    legit_signals: list[str] = []
