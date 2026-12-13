"""Turn a Report into things the student can act on: a cybercrime complaint and a safe reply.

Built from templates on purpose: a police complaint must contain only facts extracted from the offer, never AI guesses.
"""
from app.brands import BRANDS
from app.models import Report

FILL = "[fill in]"


def channel_key(report: Report) -> str | None:
    """Where the offer most likely arrived; None when we can't tell."""
    t = report.text.lower()
    if "whatsapp" in t or "व्हाट्सएप" in t:
        return "whatsapp"
    if "telegram" in t or "टेलीग्राम" in t:
        return "telegram"
    if report.input_type == "url":
        return "website"
    if report.evidence.emails:
        return "email"
    return None


_CHANNEL = {"whatsapp": "WhatsApp", "telegram": "Telegram", "website": "Website", "email": "Email", None: FILL}


def _channel(report: Report) -> str:
    return _CHANNEL[channel_key(report)]


def _lines(label: str, items: list[str]) -> str:
    return f"- {label}: " + (", ".join(items) if items else "none found")


def build_complaint(report: Report) -> str:
    ev = report.evidence
    who = f", impersonating {report.claimed_company}" if report.claimed_company else ""
    flags = "\n".join(f"- {i.title}" for i in report.indicators[:8]) or "- (none detected)"
    return f"""Category: Online Financial Fraud > Online Job Fraud (choose the closest option on the portal)

Subject: Fraudulent job/internship offer{who}

I received a job/internship offer that appears to be fraudulent{who}.

What happened
- Date received: {FILL}
- Received via: {_channel(report)}
- ScamShield risk score: {report.score}/100 ({report.label})
- Summary: {report.summary}

Warning signs in the offer
{flags}

Details of the suspect
{_lines("UPI ID(s)", ev.upi_ids)}
{_lines("Phone number(s)", ev.phones)}
{_lines("Email(s)", ev.emails)}
{_lines("Website(s) / link(s)", ev.links)}
{_lines("Amount(s) mentioned in the offer", ev.amounts)}

Money paid by me: {FILL} (write "none" if you did not pay)
Transaction / UTR ID: {FILL}
Date of payment: {FILL}

Attached: screenshot or copy of the offer message.

Name: {FILL}
Phone: {FILL}
"""


def build_safe_reply(report: Report) -> str:
    brand = next((b for b in BRANDS if b.name == report.claimed_company), None)
    company = report.claimed_company or "your company"
    official = f" (an address ending in @{brand.domains[0]})" if brand else ""
    return f"""Hello,

Thank you for the offer. Before I go ahead, please send:
1. The offer letter from an official {company} email address{official}.
2. The name and LinkedIn profile of the hiring manager, and the date and panel of my interview.
3. Written confirmation that no fee, deposit or payment of any kind is needed at any stage.

I will verify these details on {company}'s official careers page before sharing any documents or making any payment.

Regards"""
