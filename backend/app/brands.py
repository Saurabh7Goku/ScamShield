"""Impersonation check: does the offer claim a big employer while using domains that aren't theirs?"""
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from app.evidence import Evidence, registrable_domain
from app.models import Indicator

FREE_MAIL = {"gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com", "rediffmail.com", "proton.me", "protonmail.com"}


@dataclass(frozen=True)
class Brand:
    name: str
    aliases: tuple[str, ...]
    domains: tuple[str, ...]
    key: str  # the word scammers squat on in lookalike domains


BRANDS: tuple[Brand, ...] = (
    Brand("TCS", ("tcs", "tata consultancy services"), ("tcs.com",), "tcs"),
    Brand("Infosys", ("infosys",), ("infosys.com",), "infosys"),
    Brand("Wipro", ("wipro",), ("wipro.com",), "wipro"),
    Brand("HCLTech", ("hcl", "hcltech", "hcl technologies"), ("hcltech.com", "hcl.com"), "hcl"),
    Brand("Tech Mahindra", ("tech mahindra",), ("techmahindra.com",), "techmahindra"),
    Brand("Accenture", ("accenture",), ("accenture.com",), "accenture"),
    Brand("Deloitte", ("deloitte",), ("deloitte.com",), "deloitte"),
    Brand("Cognizant", ("cognizant",), ("cognizant.com",), "cognizant"),
    Brand("Capgemini", ("capgemini",), ("capgemini.com",), "capgemini"),
    Brand("IBM", ("ibm",), ("ibm.com",), "ibm"),
    Brand("Amazon", ("amazon",), ("amazon.com", "amazon.in", "amazon.jobs"), "amazon"),
    Brand("Google", ("google",), ("google.com",), "google"),
    Brand("Microsoft", ("microsoft",), ("microsoft.com",), "microsoft"),
    Brand("Flipkart", ("flipkart",), ("flipkart.com", "flipkartcareers.com"), "flipkart"),
    Brand("Reliance", ("reliance", "jio"), ("ril.com", "jio.com", "relianceretail.com"), "reliance"),
    Brand("Zomato", ("zomato",), ("zomato.com",), "zomato"),
    Brand("Swiggy", ("swiggy",), ("swiggy.in", "swiggy.com"), "swiggy"),
    Brand("EY", ("ernst & young", "ernst and young"), ("ey.com",), "ernstyoung"),
    Brand("KPMG", ("kpmg",), ("kpmg.com",), "kpmg"),
    Brand("PwC", ("pwc", "pricewaterhousecoopers"), ("pwc.com", "pwc.in"), "pwc"),
    Brand("Larsen & Toubro", ("l&t", "larsen & toubro", "larsen and toubro"), ("larsentoubro.com", "lntecc.com"), "larsen"),
    Brand("HDFC Bank", ("hdfc bank",), ("hdfcbank.com",), "hdfc"),
    Brand("ICICI Bank", ("icici bank",), ("icicibank.com",), "icici"),
)

# Government recruitment scams: anything official must be on .gov.in / .nic.in
GOV_PATTERN = re.compile(r"\b(government of india|govt\.? of india|ministry of|indian railways?|railway recruitment|"
                         r"\bssc\b|\bupsc\b|\bdrdo\b|\bisro\b|india post|sarkari)", re.IGNORECASE)
GOV_SUFFIXES = (".gov.in", ".nic.in")

_LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "$": "s", "@": "a"})


def _find_brand(text: str) -> tuple[Brand, re.Match] | None:
    best = None
    for b in BRANDS:
        for alias in b.aliases:
            m = re.search(rf"(?<![\w@.-]){re.escape(alias)}(?![\w-])", text, re.IGNORECASE)
            if m and (best is None or m.start() < best[1].start()):
                best = (b, m)
    return best


def claimed_company(text: str) -> str | None:
    found = _find_brand(text)
    if found:
        return found[0].name
    m = GOV_PATTERN.search(text)
    return "a Government of India body" if m else None


def _is_official(domain: str, brand: Brand) -> bool:
    return registrable_domain(domain) in brand.domains


def _lookalike_of(domain: str) -> Brand | None:
    reg = registrable_domain(domain)
    label = re.sub(r"[^a-z0-9]", "", reg.split(".")[0].translate(_LEET))
    for b in BRANDS:
        if reg in b.domains or len(b.key) < 4:
            continue  # short keys like "tcs"/"ibm" give false positives inside random words
        official_label = b.domains[0].split(".")[0]
        if b.key in label or SequenceMatcher(None, label, official_label).ratio() >= 0.8:
            return b
    return None


def _span_of(text: str, needle: str) -> tuple[int, int] | None:
    i = text.lower().find(needle.lower())
    return (i, i + len(needle)) if i >= 0 else None


def check_impersonation(text: str, ev: Evidence) -> list[Indicator]:
    hits: list[Indicator] = []

    for domain in ev.domains:
        if domain in FREE_MAIL:
            continue
        b = _lookalike_of(domain)
        if b:
            span = _span_of(text, domain)
            hits.append(Indicator(
                id="lookalike_domain", title=f"Fake look-alike of {b.name}'s website", severity="critical",
                explanation=f"'{domain}' imitates {b.name}, whose real domain is {b.domains[0]}. Scammers register look-alike domains to seem official.",
                evidence=domain, start=span[0] if span else None, end=span[1] if span else None, source="rule"))
            break

    found = _find_brand(text)
    if found and ev.domains:
        b, m = found
        if not any(_is_official(d, b) for d in ev.domains):
            used = ", ".join(ev.domains[:3])
            hits.append(Indicator(
                id="impersonation", title=f"Claims to be {b.name}, but isn't using {b.name}'s domain", severity="high",
                explanation=f"{b.name} hires only through {' / '.join(b.domains)}. This offer uses {used}.",
                evidence=m.group(0), start=m.start(), end=m.end(), source="rule"))
    elif not found and ev.domains:
        g = GOV_PATTERN.search(text)
        if g and not any(d.endswith(GOV_SUFFIXES) for d in ev.domains):
            hits.append(Indicator(
                id="impersonation", title="Claims to be a government body, but isn't on a .gov.in site", severity="high",
                explanation="Government recruitment is announced only on .gov.in or .nic.in websites. This offer uses "
                            + ", ".join(ev.domains[:3]) + ".",
                evidence=g.group(0), start=g.start(), end=g.end(), source="rule"))
    return hits
