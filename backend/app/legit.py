"""Deterministic signs that an offer is genuine. Shown next to the red flags so the verdict is two-sided."""
import re

from app.brands import _find_brand
from app.evidence import Evidence, registrable_domain

_SIGNALS = (
    (r"(further to|following|after)\s+(your|the)\s+(interview|assessment|discussion)", "Refers to an interview that already happened"),
    (r"interview\b.{0,60}\b(teams|zoom|google meet|webex|video|in[- ]person|campus|office)", "Interview by video call or in person"),
    (r"(reporting|hiring)\s+manager\s*:?\s*[A-Z][a-z]+", "Names a reporting or hiring manager"),
    (r"(no|never)\s+(fee|charges?|payment)s?\s+(is|are)?\s*(required|charged|collected|asked)", "States that no fee is charged"),
    (r"(candidate|careers?|recruitment)\s+portal", "Uses an official candidate portal"),
    (r"background\s+verification", "Mentions a formal background verification"),
)
_COMPILED = [(re.compile(p, re.IGNORECASE), label) for p, label in _SIGNALS]


def legit_signals(text: str, ev: Evidence) -> list[str]:
    out = [label for pat, label in _COMPILED if pat.search(text)]
    found = _find_brand(text)
    if found:
        brand = found[0]
        official = [d for d in ev.domains if registrable_domain(d) in brand.domains]
        if official and len(official) == len(ev.domains):
            out.insert(0, f"Uses {brand.name}'s official domain ({official[0]})")
    return out
