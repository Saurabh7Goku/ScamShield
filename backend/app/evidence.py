"""Pull out the scammer's identifiers: UPI IDs, phones, emails, links, amounts. These go into the complaint."""
import re

from pydantic import BaseModel

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
# UPI handles look like name@bank with no dot-TLD after the bank handle.
_UPI = re.compile(r"\b[\w.-]{2,}@[a-zA-Z]{2,20}\b(?![\w@-])(?!\.\w)")
_PHONE = re.compile(r"(?<![\w])(?:\+91[\s-]?|0)?[6-9](?:[\dxX][\s-]?){8}[\dxX](?![\w])")
_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)
_BARE_DOMAIN = re.compile(
    r"(?<![@\w./-])(?:[a-z0-9-]+\.)+(?:com|in|co\.in|org|net|io|xyz|online|site|info|top|live|club|work|jobs|tech|biz)\b(?:/[^\s<>\"')]*)?",
    re.IGNORECASE)
_AMOUNT = re.compile(r"(?:₹|\brs\.?|\binr)\s*\d[\d,]*(?:\.\d+)?", re.IGNORECASE)
_SECOND_LEVEL = {"co.in", "org.in", "net.in", "gov.in", "nic.in", "ac.in", "edu.in", "co.uk"}


class Evidence(BaseModel):
    upi_ids: list[str] = []
    phones: list[str] = []
    emails: list[str] = []
    links: list[str] = []
    domains: list[str] = []
    amounts: list[str] = []


def _unique(items) -> list[str]:
    return list(dict.fromkeys(i.strip().rstrip(".,;:") for i in items))


def host_of(link_or_email: str) -> str:
    s = link_or_email.lower()
    if "@" in s and "://" not in s:
        return s.split("@", 1)[1]
    s = re.sub(r"^https?://", "", s)
    s = s.split("/", 1)[0].split(":", 1)[0]
    return s.removeprefix("www.")


def registrable_domain(host: str) -> str:
    parts = host.lower().strip(".").split(".")
    n = 3 if ".".join(parts[-2:]) in _SECOND_LEVEL else 2
    return ".".join(parts[-n:])


def extract_evidence(text: str) -> Evidence:
    emails = _unique(m.group(0) for m in _EMAIL.finditer(text))
    upi_ids = _unique(m.group(0) for m in _UPI.finditer(text) if m.group(0) not in emails)
    phones = _unique(m.group(0) for m in _PHONE.finditer(text))
    urls = _unique(m.group(0) for m in _URL.finditer(text))
    without_urls_emails = _URL.sub(" ", _EMAIL.sub(" ", text))
    bare = _unique(m.group(0) for m in _BARE_DOMAIN.finditer(without_urls_emails))
    links = urls + [b for b in bare if b not in urls]
    domains = _unique(host_of(x) for x in emails + links)
    amounts = _unique(m.group(0) for m in _AMOUNT.finditer(text))
    return Evidence(upi_ids=upi_ids, phones=phones, emails=emails, links=links, domains=domains, amounts=amounts)
