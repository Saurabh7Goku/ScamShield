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


class AIVerdict(BaseModel):
    risk_score: int
    summary: str
    indicators: list[AIIndicator]
    recommendations: list[str]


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
