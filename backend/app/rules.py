"""Deterministic India-specific red-flag rules. They pin the score even when the AI is offline."""
import re
from dataclasses import dataclass

from app.models import Indicator, Severity

_CUR = r"(?:₹|rs\.?|inr)"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: Severity
    weight: int
    explanation: str
    patterns: tuple[str, ...]


RULES: tuple[Rule, ...] = (
    Rule("fee_demand", "Asks you to pay a fee or deposit", "critical", 35,
         "Real employers never ask candidates to pay to get hired — not for registration, training, kits or 'refundable' deposits.",
         (r"(registration|security|training|processing|joining|refundable|onboarding|verification|kit)\s*(fee|fees|charge|charges|deposit|amount)",
          rf"(fee|fees|deposit)\s*(of\s*)?{_CUR}\s*\d",
          rf"(pay|deposit)\s*{_CUR}\s*\d",
          r"fees?\s*(bharn|jama)")),
    Rule("payment_app", "Payment via UPI / wallet / crypto", "critical", 30,
         "Scammers ask for UPI, wallet, gift-card or crypto payments because they are instant and hard to reverse.",
         (r"\bupi\b", r"\bg\s?pay\b|google\s*pay|phonepe|paytm", r"gift\s*card", r"crypto|usdt|bitcoin")),
    Rule("task_scam", "'Like / rate and earn' task scam", "critical", 30,
         "Paying people to like videos or rate hotels is a known task scam that ends with you 'investing' money.",
         (r"like\s+(youtube\s+)?(videos?|posts?)", r"(rate|review)\s+(hotels?|products?|restaurants?)",
          r"prepaid\s+task", r"task[- ]based\s+(job|income|earning)")),
    Rule("free_email", "Recruiter uses a free email address", "high", 20,
         "Companies hire from their own domain (e.g. @infosys.com), not Gmail, Yahoo or Outlook.",
         (r"[\w.+-]+@(gmail|yahoo|outlook|hotmail|rediffmail)\.(com|in|co\.in)",)),
    Rule("personal_data", "Asks for sensitive ID or bank data", "high", 20,
         "Aadhaar, PAN, bank details or OTPs before a verified joining process can be used for identity theft.",
         (r"aadhaa?r", r"\bpan\s*card\b", r"bank\s*(account|a/c)\s*(details|number)", r"\botp\b", r"\bcvv\b")),
    Rule("messaging_only", "Moves the conversation to WhatsApp / Telegram", "medium", 15,
         "Genuine HR teams use official email and portals; scammers prefer chat apps that are hard to trace.",
         (r"whats\s?app", r"telegram")),
    Rule("no_interview", "Selection without an interview", "medium", 15,
         "Real companies assess candidates. 'Direct selection, no interview' is a classic hook.",
         (r"no\s+interview", r"without\s+(any\s+)?interview", r"direct\s+(selection|joining)")),
    Rule("unrealistic_pay", "Unrealistic pay for little work", "medium", 15,
         "Daily-income promises for part-time or entry-level work are far above real market pay.",
         (r"(earn|income|salary|stipend).{0,40}(per\s+day|daily|/day)",
          rf"{_CUR}\s*\d[\d,]*\s*(per\s+day|daily|/day)",
          r"part[- ]time.{0,40}(earn|income)")),
    Rule("urgency", "Pressure to act immediately", "low", 10,
         "Artificial deadlines stop you from verifying the offer.",
         (r"\burgent(ly)?\b", r"within\s+\d+\s*(hours|hrs)", r"limited\s+(seats|slots|vacancies)",
          r"today\s+only", r"\bimmediately\b")),
    Rule("guarantee", "Guaranteed job or placement", "low", 10,
         "No legitimate company or agency can guarantee a job.",
         (r"(100\s*%|guaranteed?)\s*(job|placement)", r"job\s+guarantee")),
    Rule("short_link", "Shortened or disguised link", "low", 10,
         "Short links hide the real destination, often a phishing or payment page.",
         (r"\b(bit\.ly|tinyurl\.com|cutt\.ly|t\.ly|rb\.gy)/",)),
)

RULE_WEIGHTS: dict[str, int] = {r.id: r.weight for r in RULES}
# Raised by app.brands (impersonation check), scored like any other rule.
RULE_WEIGHTS.update({"impersonation": 25, "lookalike_domain": 30})
CRITICAL_IDS = frozenset({"fee_demand", "payment_app", "task_scam", "lookalike_domain"})
_COMPILED = [(r, [re.compile(p, re.IGNORECASE) for p in r.patterns]) for r in RULES]


def run_rules(text: str) -> list[Indicator]:
    hits: list[Indicator] = []
    for rule, patterns in _COMPILED:
        matches = [m for p in patterns if (m := p.search(text))]
        if not matches:
            continue
        m = min(matches, key=lambda m: m.start())
        hits.append(Indicator(id=rule.id, title=rule.title, severity=rule.severity, explanation=rule.explanation,
                              evidence=m.group(0), start=m.start(), end=m.end(), source="rule"))
    return hits


def rule_score(hits: list[Indicator]) -> int:
    return min(100, sum(RULE_WEIGHTS.get(h.id, 0) for h in hits))
