"""Which scam is this, how does it unfold, and where is the student in it right now?

This is the "explain" half of the explainable result: not just *that* it's risky, but *what kind* of scam,
the playbook it follows, and what the scammer will ask for next.
"""
from dataclasses import dataclass

from pydantic import BaseModel

from app.models import Indicator


@dataclass(frozen=True)
class ScamType:
    id: str
    name: str
    stages: tuple[str, ...]           # how it unfolds, in order
    next_move: str                    # what the scammer typically asks for next
    signals: dict[str, int]           # rule id -> how strongly it points to this type
    stage_signals: dict[str, int]     # rule id -> stage index it proves we've reached


SCAM_TYPES: tuple[ScamType, ...] = (
    ScamType(
        "advance_fee", "Pay-to-join (advance fee) scam",
        ("Fake offer, often using a big company's name",
         "'Refundable' fee to confirm your seat",
         "More fees appear: training, kit, verification",
         "Recruiter stops replying; money is gone"),
        "After the first payment they invent new fees — training, laptop kit, verification — until you stop paying. None of it is refunded.",
        {"fee_demand": 5, "payment_app": 3, "impersonation": 2, "lookalike_domain": 2, "no_interview": 1, "free_email": 1},
        {"fee_demand": 1, "payment_app": 1}),
    ScamType(
        "task_scam", "Task / 'like and earn' scam",
        ("Out-of-the-blue part-time job: like, rate or review for money",
         "Small tasks are actually paid, to build trust",
         "You're moved to a Telegram group with a 'mentor'",
         "'Prepaid' or 'VIP' tasks need your money first",
         "Your money is locked; more deposits demanded to withdraw"),
        "They'll pay you a little for the first few tasks, then ask you to 'prepay' for bigger tasks. Every withdrawal will need one more deposit.",
        {"task_scam": 5, "unrealistic_pay": 2, "messaging_only": 1, "unsolicited": 1},
        {"messaging_only": 2, "fee_demand": 3, "payment_app": 3}),
    ScamType(
        "money_mule", "Money-mule recruitment",
        ("Easy 'payment processing' or 'finance assistant' job",
         "They ask for your bank account / UPI, or ask you to open one",
         "Money arrives; you forward it and keep a commission",
         "Your account is frozen; police trace stolen money to you"),
        "They'll ask for your bank account, UPI or net-banking login to route stolen money through it. Your account can be frozen and you can face a criminal case.",
        {"money_mule": 6, "parcel_reshipping": 3, "unrealistic_pay": 1},
        {"money_mule": 1, "personal_data": 1}),
    ScamType(
        "device_takeover", "Phone takeover (APK / remote access / QR)",
        ("Offer looks normal",
         "'Onboarding' needs an app, screen-share or QR scan",
         "The app reads your SMS/OTPs or they watch your screen",
         "Bank account emptied through UPI"),
        "Once the app is installed or the screen is shared, they read your OTPs and move money out of your accounts.",
        {"device_takeover": 6, "qr_receive": 6, "credential_phish": 2},
        {"device_takeover": 1, "qr_receive": 1, "credential_phish": 1}),
    ScamType(
        "identity_theft", "Document / identity harvesting",
        ("Offer asks for Aadhaar, PAN, bank details or a selfie 'for verification'",
         "Your documents are used to open loans, SIMs or bank accounts in your name",
         "You find out when lenders or police contact you"),
        "Your Aadhaar, PAN and selfie can be used to take loans or open mule bank accounts in your name.",
        {"personal_data": 4, "credential_phish": 3, "unsolicited": 1},
        {"personal_data": 0}),
    ScamType(
        "overseas_trafficking", "Overseas job → cyber-slavery trafficking",
        ("High-paying 'data entry / support' job abroad, free ticket",
         "You travel on a tourist visa through an agent",
         "Passport is taken at a compound in Myanmar, Cambodia or Laos",
         "You are forced to run online scams; family asked for ransom"),
        "The 'agent' will push you to travel quickly on a tourist visa. Check the employer with the Indian embassy (MEA) before you go anywhere.",
        {"tourist_visa_work": 6, "overseas_job": 5, "unrealistic_pay": 1},
        {"tourist_visa_work": 1}),
    ScamType(
        "fake_cheque", "Fake cheque / equipment scam",
        ("Remote job offer", "They send a cheque for 'equipment'",
         "You pay their 'vendor' from your own money", "The cheque bounces"),
        "They'll ask you to pay their 'approved vendor' before the cheque clears. It will bounce.",
        {"fake_cheque": 6},
        {"fake_cheque": 1}),
    ScamType(
        "impersonation", "Brand impersonation",
        ("Message claims to be from a famous company or government body",
         "You're asked to reply on chat or a look-alike site",
         "A fee, documents or an app install follows"),
        "Expect a request for a fee, your documents or an app install as soon as you reply.",
        {"impersonation": 4, "lookalike_domain": 4, "free_email": 1},
        {"lookalike_domain": 1}),
)
_BY_ID = {t.id: t for t in SCAM_TYPES}


class ScamTypeResult(BaseModel):
    id: str
    name: str
    stages: list[str]
    current_stage: int
    next_move: str
    matched_signals: list[str]
    source: str  # "rules", "ai" or "rules+ai"


def classify(hits: list[Indicator], ai_type: str | None = None) -> ScamTypeResult | None:
    hit_ids = {h.id for h in hits}
    titles = {h.id: h.title for h in hits}
    scored = [(sum(w for sid, w in t.signals.items() if sid in hit_ids), t) for t in SCAM_TYPES]
    best_score, best = max(scored, key=lambda x: x[0])

    ai_type = (ai_type or "").strip().lower()
    ai_known = ai_type in _BY_ID
    if best_score < 3:  # rules alone aren't conclusive
        if not ai_known:
            return None
        best, source = _BY_ID[ai_type], "ai"
    else:
        source = "rules+ai" if ai_type == best.id else "rules"

    stage = max([idx for sid, idx in best.stage_signals.items() if sid in hit_ids], default=0)
    matched = [titles[sid] for sid in best.signals if sid in hit_ids]
    return ScamTypeResult(id=best.id, name=best.name, stages=list(best.stages), current_stage=stage,
                          next_move=best.next_move, matched_signals=matched, source=source)
