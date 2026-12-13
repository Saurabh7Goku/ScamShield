"""Anonymous check statistics for the placement-cell dashboard.

What is stored per check: when, where from (web / Telegram), the verdict, the scam pattern, which red flags
fired, which company was impersonated and the channel. What is never stored: the offer text, the student's
name, number, IP or anything else about who checked. For medium/high-risk offers the *scammer's* UPI IDs,
phone numbers, emails and domains are kept, because warning a batch about them is the point.

Run `python -m app.stats --demo` to add clearly-marked demo checks (for a demo with an empty database),
and `python -m app.stats --clear-demo` to remove them again.
"""
import json
import os
import random
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.actions import channel_key
from app.hindi import LEVEL_HI, RULE_TITLES_HI, SCAM_TYPE_HI
from app.models import Report
from app.rules import RULE_TITLES
from app.scamtypes import SCAM_TYPES

DB_PATH = Path(os.environ.get("SCAMSHIELD_DB", Path(__file__).resolve().parent.parent / "data" / "scamshield.db"))
PATTERN_NAMES = {t.id: t.name for t in SCAM_TYPES}
EXTRA_TITLES = {"impersonation": "Pretends to be a known company", "lookalike_domain": "Look-alike company website"}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,              -- UTC ISO timestamp
    source TEXT NOT NULL,          -- web | telegram
    input_type TEXT NOT NULL,
    level TEXT NOT NULL,
    score INTEGER NOT NULL,
    scam_type TEXT,
    flags TEXT NOT NULL,           -- JSON list of red-flag ids
    company TEXT,
    channel TEXT,
    lang TEXT NOT NULL,
    ai_used INTEGER NOT NULL,
    demo INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS identifiers (
    check_id INTEGER NOT NULL REFERENCES checks(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,            -- upi | phone | email | domain
    value TEXT NOT NULL,           -- as written in the offer
    key TEXT NOT NULL              -- normalised for matching: lower-case, or a phone's last 10 digits
);
CREATE INDEX IF NOT EXISTS checks_at ON checks(at);
CREATE INDEX IF NOT EXISTS identifiers_key ON identifiers(kind, key);
"""


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(_SCHEMA)
    return con


def _insert(con, at: datetime, source: str, input_type: str, level: str, score: int, scam_type: str | None,
            flags: list[str], company: str | None, channel: str | None, lang: str, ai_used: bool,
            ids: list[tuple[str, str]], demo: bool = False) -> None:
    cur = con.execute(
        "INSERT INTO checks (at, source, input_type, level, score, scam_type, flags, company, channel, lang, ai_used, demo)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (at.isoformat(), source, input_type, level, score, scam_type, json.dumps(flags), company, channel, lang,
         int(ai_used), int(demo)))
    con.executemany("INSERT INTO identifiers (check_id, kind, value, key) VALUES (?,?,?,?)",
                    [(cur.lastrowid, k, v, key) for k, v in ids if (key := ident_key(k, v))])


def ident_key(kind: str, value: str) -> str | None:
    """How two sightings of the same contact are matched. Masked numbers (98xxx xx021) can't be matched."""
    if kind == "phone":
        digits = "".join(c for c in value if c.isdigit())
        return digits[-10:] if len(digits) >= 10 and "x" not in value.lower() else None
    return value.strip().lower() or None


def _evidence_ids(ev) -> list[tuple[str, str]]:
    return ([("upi", v) for v in ev.upi_ids] + [("phone", v) for v in ev.phones] + [("email", v) for v in ev.emails])


def seen_before(ev) -> list[dict]:
    """Scammer contacts in this offer that earlier likely-scam checks on this device already contained.
    Demo rows never count: a warning here must come from real checks."""
    found = []
    with _connect() as con:
        for kind, value in _evidence_ids(ev):
            key = ident_key(kind, value)
            if not key:
                continue
            row = con.execute(
                "SELECT COUNT(DISTINCT c.id) AS n, MIN(c.at) AS first, MAX(c.at) AS last FROM identifiers i"
                " JOIN checks c ON c.id = i.check_id WHERE i.kind = ? AND i.key = ? AND c.level = 'high' AND c.demo = 0",
                (kind, key)).fetchone()
            if row["n"]:
                found.append({"kind": kind, "value": value, "count": row["n"], "first_seen": row["first"], "last_seen": row["last"]})
    return found


def record(report: Report, source: str, now: datetime | None = None) -> None:
    """Store one finished check. Called for full checks only, never for the instant rules-only preview."""
    ev = report.evidence
    ids: list[tuple[str, str]] = []
    if report.level != "low":  # only a risky offer's contacts are worth warning about
        ids = _evidence_ids(ev) + [("domain", v.lower()) for v in ev.domains]
    with _connect() as con:
        _insert(con, now or datetime.now(timezone.utc), source, report.input_type, report.level, report.score,
                (report.scam_type or {}).get("id"), list(dict.fromkeys(i.id for i in report.indicators if i.source == "rule")),
                report.claimed_company if report.level != "low" else None, channel_key(report), report.lang,
                report.ai_used, ids)


def _title(flag_id: str) -> str:
    return RULE_TITLES.get(flag_id) or EXTRA_TITLES.get(flag_id, flag_id)


def summary(days: int = 30, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=days)).isoformat()
    with _connect() as con:
        rows = con.execute("SELECT * FROM checks WHERE at >= ? ORDER BY at", (since,)).fetchall()
        idents = con.execute(
            "SELECT i.kind, MIN(i.value) AS value, COUNT(DISTINCT c.id) AS n, MAX(c.at) AS last FROM identifiers i"
            " JOIN checks c ON c.id = i.check_id WHERE c.at >= ? AND c.level = 'high'"
            " GROUP BY i.kind, i.key ORDER BY n DESC, last DESC LIMIT 12", (since,)).fetchall()

    levels = Counter(r["level"] for r in rows)
    risky = [r for r in rows if r["level"] != "low"]
    days_list = [(now - timedelta(days=d)).date().isoformat() for d in range(days - 1, -1, -1)]
    per_day = {d: Counter() for d in days_list}
    for r in rows:
        d = r["at"][:10]
        if d in per_day:
            per_day[d][r["level"]] += 1

    flags = Counter(f for r in risky for f in json.loads(r["flags"]))
    patterns = Counter(r["scam_type"] for r in risky if r["scam_type"])
    return {
        "days": days,
        "total": len(rows),
        "levels": {k: levels.get(k, 0) for k in ("high", "medium", "low")},
        "by_day": [{"date": d, **{k: per_day[d].get(k, 0) for k in ("high", "medium", "low")}} for d in days_list],
        "patterns": [{"id": k, "name": PATTERN_NAMES.get(k, k), "count": n} for k, n in patterns.most_common(8)],
        "flags": [{"id": k, "title": _title(k), "count": n} for k, n in flags.most_common(8)],
        "companies": [{"name": k, "count": n} for k, n in Counter(r["company"] for r in risky if r["company"]).most_common(6)],
        "channels": [{"name": k, "count": n} for k, n in Counter(r["channel"] or "unknown" for r in rows).most_common()],
        "sources": dict(Counter(r["source"] for r in rows)),
        "hindi": sum(r["lang"] == "hi" for r in rows),
        "identifiers": [{"kind": i["kind"], "value": i["value"], "count": i["n"], "last_seen": i["last"]} for i in idents],
        "demo": sum(r["demo"] for r in rows),
    }


_KIND = {"upi": "UPI", "phone": "phone", "email": "email", "domain": "website"}
_KIND_HI = {"upi": "UPI", "phone": "फ़ोन", "email": "ईमेल", "domain": "वेबसाइट"}


def batch_alert(s: dict, lang: str = "en", check_url: str = "") -> str:
    """One message the placement cell can send to the whole batch, built from the dashboard numbers."""
    hi = lang == "hi"
    scams = s["levels"]["high"]
    ids = [i for i in s["identifiers"] if i["kind"] != "domain" or i["count"] > 1][:6]
    if hi:
        out = [f"⚠️ प्लेसमेंट सेल की चेतावनी: फ़र्ज़ी नौकरी और इंटर्नशिप ऑफ़र",
               "", f"पिछले {s['days']} दिनों में छात्रों ने ScamShield से {s['total']} ऑफ़र जाँचे, जिनमें से {scams} {LEVEL_HI['high']} निकले।"]
        if s["patterns"]:
            out += ["", "सबसे आम तरीके:", *(f"• {SCAM_TYPE_HI.get(p['id'], p['name'])} ({p['count']})" for p in s["patterns"][:3])]
        if s["flags"]:
            out += ["", "इन बातों से सावधान रहें:", *(f"• {RULE_TITLES_HI.get(f['id'], f['title'])}" for f in s["flags"][:3])]
        if ids:
            out += ["", "इनसे आए किसी भी मैसेज का जवाब न दें, पैसे न भेजें, दस्तावेज़ न भेजें:",
                    *(f"• {i['value']} ({_KIND_HI[i['kind']]}, {i['count']} बार दिखा)" for i in ids)]
        if s["companies"]:
            out += ["", "इन कंपनियों के नाम से फ़र्ज़ी ऑफ़र आ रहे हैं: " + ", ".join(c["name"] for c in s["companies"][:4])]
        out += ["", "याद रखें: असली कंपनी कभी फ़ीस, आपका बैंक खाता, जॉइनिंग से पहले आधार/PAN या स्क्रीन-शेयर ऐप नहीं माँगती।"]
        if check_url:
            out.append(f"कोई भी ऑफ़र मिले तो पहले यहाँ जाँचें: {check_url}")
        out += ["पैसे दे चुके हैं? तुरंत 1930 पर कॉल करें या cybercrime.gov.in पर शिकायत करें।", "", "– प्लेसमेंट सेल"]
        return "\n".join(out)

    out = ["⚠️ Placement cell alert: fake job and internship offers",
           "", f"In the last {s['days']} days, students checked {s['total']} offers with ScamShield and {scams} were likely scams."]
    if s["patterns"]:
        out += ["", "The most common tricks:", *(f"• {p['name']} ({p['count']})" for p in s["patterns"][:3])]
    if s["flags"]:
        out += ["", "Watch out for:", *(f"• {f['title']}" for f in s["flags"][:3])]
    if ids:
        out += ["", "Don't reply to, pay, or send documents to:",
                *(f"• {i['value']} ({_KIND[i['kind']]}, seen {i['count']} time{'s' if i['count'] > 1 else ''})" for i in ids)]
    if s["companies"]:
        out += ["", "Fake offers are using these companies' names: " + ", ".join(c["name"] for c in s["companies"][:4])]
    out += ["", "Remember: a real employer never asks for a fee, your bank account, Aadhaar/PAN before joining, "
                "or a screen-share app."]
    if check_url:
        out.append(f"Check any offer before you act: {check_url}")
    out += ["Already paid? Call 1930 now or report at cybercrime.gov.in.", "", "– Placement cell"]
    return "\n".join(out)


# ---------------- demo data ----------------

_DEMO_PROFILES = [  # (weight, level, scam_type, flags, company, channel, ids)
    (9, "high", "advance_fee", ["fee_demand", "payment_app", "no_interview", "urgency", "free_email"], "Amazon", "whatsapp",
     [("upi", "amazonhr.pay@ybl"), ("phone", "+91 98765 43210")]),
    (6, "high", "advance_fee", ["fee_demand", "payment_app", "personal_data", "messaging_only"], "Infosys", "whatsapp",
     [("upi", "infosys.onboard@axl"), ("email", "infosys.hrdesk.recruit@gmail.com")]),
    (7, "high", "task_scam", ["task_scam", "unrealistic_pay", "messaging_only", "unsolicited"], None, "telegram",
     [("phone", "+91 70123 45678")]),
    (4, "high", "money_mule", ["money_mule", "unrealistic_pay", "messaging_only"], None, "telegram",
     [("email", "payroll.partner.desk@gmail.com")]),
    (3, "high", "device_takeover", ["device_takeover", "personal_data", "chat_interview"], "TCS", "telegram",
     [("phone", "+91 90011 22334")]),
    (2, "high", "overseas_trafficking", ["tourist_visa_work", "overseas_job", "unrealistic_pay"], None, "whatsapp",
     [("phone", "+66 81 234 5678")]),
    (5, "medium", "identity_theft", ["personal_data", "free_email", "unsolicited"], None, "email",
     [("email", "careers.hr.team@gmail.com")]),
    (3, "medium", None, ["messaging_only", "urgency"], None, "whatsapp", []),
    (16, "low", None, [], None, "email", []),
]


def seed_demo(n: int = 180, days: int = 30, seed: int = 7) -> int:
    rnd = random.Random(seed)
    now = datetime.now(timezone.utc)
    weights = [p[0] for p in _DEMO_PROFILES]
    with _connect() as con:
        for _ in range(n):
            _, level, st, flags, company, channel, ids = rnd.choices(_DEMO_PROFILES, weights)[0]
            age = days * (rnd.random() ** 1.6)  # more checks recently, like a scam wave building up
            score = {"high": rnd.randint(70, 99), "medium": rnd.randint(32, 58), "low": rnd.randint(2, 24)}[level]
            _insert(con, now - timedelta(days=age), rnd.choice(["web", "web", "telegram"]), "text", level, score, st,
                    flags, company, channel, "hi" if rnd.random() < 0.18 else "en", True, ids, demo=True)
    return n


def clear_demo() -> int:
    with _connect() as con:
        return con.execute("DELETE FROM checks WHERE demo = 1").rowcount


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(f"Added {seed_demo()} demo checks to {DB_PATH}")
    elif "--clear-demo" in sys.argv:
        print(f"Removed {clear_demo()} demo checks from {DB_PATH}")
    else:
        print(json.dumps(summary(), indent=2))
