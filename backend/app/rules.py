"""Deterministic India-specific red-flag rules. They pin the score even when the AI is offline.

Covers scams that ask for money up front AND the ones that don't (yet): task scams at first contact,
money-mule recruitment, phone takeover (APK / remote access / QR), data harvesting, overseas trafficking.
"""
import re
from dataclasses import dataclass

from app.models import Indicator, Severity

_CUR = r"(?:₹|rs\.?|inr)"
_SEA = r"(?:thailand|bangkok|cambodia|phnom penh|laos|myanmar|vietnam|malaysia|dubai|philippines)"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: Severity
    weight: int
    explanation: str
    patterns: tuple[str, ...]


RULES: tuple[Rule, ...] = (
    # --- Money up front -------------------------------------------------------------------------
    Rule("fee_demand", "Asks you to pay a fee or deposit", "critical", 35,
         "Real employers never ask candidates to pay to get hired — not for registration, training, kits or 'refundable' deposits.",
         (r"(registration|security|training|processing|joining|refundable|onboarding|verification|kit|certificate)\s*(fee|fees|charge|charges|deposit|amount)",
          rf"(fee|fees|deposit)\s*(of\s*)?{_CUR}\s*\d",
          rf"(pay|deposit)\s*{_CUR}\s*\d",
          r"fees?\s*(bharn|jama)")),
    Rule("payment_app", "Payment via UPI / wallet / crypto", "critical", 30,
         "Scammers ask for UPI, wallet, gift-card or crypto payments because they are instant and hard to reverse.",
         (r"\bupi\b", r"\bg\s?pay\b|google\s*pay|phonepe|paytm", r"gift\s*card", r"crypto|usdt|bitcoin")),
    Rule("task_scam", "'Like / rate and earn' task scam", "critical", 30,
         "Paying people to like videos or rate hotels is a known task scam that ends with you 'investing' money.",
         (r"like\s+(youtube\s+)?(videos?|posts?)", r"(rat(e|ing)|review(ing)?)\s+(\w+\s+)?(hotels?|products?|restaurants?|movies?|apps?)",
          r"prepaid\s+task", r"task[- ]based\s+(job|income|earning)", r"subscribe\s+(to\s+)?(youtube\s+)?channels?",
          r"(vip|level)\s+tasks?", r"commission\s+(on|for)\s+(each|every)\s+task")),

    # --- No money asked (yet): the account, the phone or the person is the target --------------
    Rule("money_mule", "Wants to use your bank account to move money", "critical", 35,
         "Receiving money into your account and forwarding it is money-mule work. The money is usually stolen; your account gets frozen and you can face a police case.",
         (r"receive\s+(client\s+|customer\s+)?(payments?|funds|money|amounts?)\s+(in|into|on|to)\s+your\s+(personal\s+)?(bank\s+)?(account|upi)",
          r"(transfer|forward|send)\s+(the\s+)?(funds|money|amount|payments?)\s+to\s+(our|the|another|other|partner)",
          r"payment\s+processing\s+(agent|assistant|executive|intern)", r"keep\s+\d+\s*%\s*(as\s+)?(commission|share)",
          r"open\s+a\s+(new\s+)?(bank|current|savings)\s+account", r"(rent|lend|give)\s+(us\s+)?your\s+(bank\s+)?account",
          r"(net\s*banking|bank)\s+(login|credentials|user\s*id)")),
    Rule("device_takeover", "Asks you to install an app or give screen access", "critical", 35,
         "Unknown APK files and remote-access apps (AnyDesk, TeamViewer) let scammers read your OTPs and empty your bank account.",
         (r"\.apk\b", r"\banydesk\b|\bteamviewer\b|quick\s*support|\brustdesk\b|\bairdroid\b",
          r"(download|install)\s+(our|this|the)\s+(\w+\s+){0,3}app\s+(from|via|using)\s+(this\s+|the\s+)?(link|whatsapp|telegram)",
          r"screen[- ]?shar(e|ing)\s+app")),
    Rule("qr_receive", "Scan a QR or enter UPI PIN to 'receive' money", "critical", 35,
         "You never need to scan a QR code or enter your UPI PIN to receive money. Doing so sends money out of your account.",
         (r"scan\s+(the\s+|this\s+)?qr.{0,40}(receive|get|credit|claim)", r"(receive|get|claim)\b.{0,40}\b(scan|qr\s*code)",
          r"(enter|put)\s+(your\s+)?upi\s+pin.{0,40}(receive|get|credit)")),
    Rule("tourist_visa_work", "Overseas job on a tourist visa", "critical", 30,
         "Jobs that fly you abroad on a tourist/visit visa are the main route into cyber-slavery compounds in Myanmar, Cambodia and Laos (I4C and MEA advisories).",
         (r"(tourist|visit(or)?)\s+visa", r"work\s+(visa|permit)\s+.{0,30}after\s+(joining|arrival|reaching)")),
    Rule("overseas_job", "Overseas job in a Southeast Asia scam hotspot", "high", 25,
         "'Data entry' or 'customer support' jobs in Thailand, Cambodia, Laos or Myanmar with free tickets are a known trafficking lure. Verify the employer with the Indian embassy first.",
         (rf"{_SEA}.{{0,80}}(data\s+entry|customer\s+(support|service)|digital\s+marketing|call\s+cent|typing|chat\s+support|crypto)",
          rf"(data\s+entry|customer\s+(support|service)|digital\s+marketing|call\s+cent|typing|chat\s+support).{{0,80}}{_SEA}",
          r"(free|company\s+(paid|provided))\s+(air\s+)?(ticket|visa|flight)")),
    Rule("credential_phish", "Asks you to log in to view the offer", "high", 20,
         "Real offer letters don't need your email password. 'Log in to view' pages steal your account.",
         (r"(log\s*in|sign\s*in)\s+(with|using)\s+your\s+(gmail|google|email|microsoft|outlook)",
          r"enter\s+your\s+(email\s+|gmail\s+)?password")),
    Rule("fake_cheque", "Sends you a cheque to buy equipment", "high", 25,
         "In this scam the cheque bounces after you've paid their 'vendor' for a laptop or kit with your own money.",
         (r"(cheque|check)\b.{0,60}(equipment|laptop|supplies|vendor|software)",
          r"(buy|purchase)\s+(the\s+)?(equipment|laptop|software|kit)\s+from\s+(our|the)\s+(approved\s+|authori[sz]ed\s+|preferred\s+)?vendor")),
    Rule("parcel_reshipping", "Receive and reship parcels from home", "high", 20,
         "'Package handler' jobs make you forward goods bought with stolen cards — you become part of the crime.",
         (r"(receive|reship|forward|repack)\w*\s+(the\s+)?(packages?|parcels?)", r"(package|parcel)\s+(forwarding|inspector|handler|reshipp)")),
    Rule("personal_data", "Asks for sensitive ID or bank data", "high", 20,
         "Aadhaar, PAN, bank details or OTPs before a verified joining process can be used for identity theft, loans or mule accounts in your name.",
         (r"aadhaa?r", r"\bpan\s*card\b", r"bank\s*(account|a/c)\s*(details|number)", r"\botp\b", r"\bcvv\b", r"\bselfie\b")),
    Rule("free_email", "Recruiter uses a free email address", "high", 20,
         "Companies hire from their own domain (e.g. @infosys.com), not Gmail, Yahoo or Outlook.",
         (r"[\w.+-]+@(gmail|yahoo|outlook|hotmail|rediffmail)\.(com|in|co\.in)",)),
    Rule("chat_interview", "'Interview' only over chat", "medium", 15,
         "Real companies interview by video, phone or in person. A text-only interview on Telegram or WhatsApp is a scam signature.",
         (r"interview\s+(will\s+be\s+|is\s+)?(conducted\s+|held\s+|done\s+)?(on|via|over|through)\s+(telegram|whatsapp|google\s+chat|signal|chat|text)",
          r"(text|chat)[- ](based\s+)?interview")),
    Rule("messaging_only", "Moves the conversation to WhatsApp / Telegram", "medium", 15,
         "Genuine HR teams use official email and portals; scammers prefer chat apps that are hard to trace.",
         (r"whats\s?app", r"telegram", r"\bwa\.me/", r"\bt\.me/")),
    Rule("no_interview", "Selection without an interview", "medium", 15,
         "Real companies assess candidates. 'Direct selection, no interview' is a classic hook.",
         (r"no\s+interview", r"without\s+(any\s+)?interview", r"direct\s+(selection|joining)")),
    Rule("unrealistic_pay", "Unrealistic pay for little work", "medium", 15,
         "Daily-income promises for part-time or entry-level work are far above real market pay.",
         (r"(earn|income|salary|stipend|kamaa?(o|ye|ein))\b.{0,40}(per\s+day|daily|/day|roz|rozana|har\s+din)",
          rf"{_CUR}\s*\d[\d,]*\s*(-|–|to)?\s*({_CUR}\s*)?[\d,]*\s*(per\s+day|daily|/day)",
          r"part[- ]time.{0,40}(earn|income)", r"ghar\s+baithe")),
    Rule("unsolicited", "Out-of-the-blue offer you didn't apply for", "low", 10,
         "Scammers scrape profiles from job portals and message thousands of people. Ask yourself: did I actually apply?",
         (r"(found|got|saw|came\s+across)\s+your\s+(resume|cv|profile|number)", r"your\s+(resume|cv|profile)\s+(has\s+been\s+|was\s+|is\s+|got\s+)?(shortlisted|selected)",
          r"reply\s+[\"'“]?(yes|hi|ok|interested)\b")),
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
RULE_WEIGHTS.update({"impersonation": 25, "lookalike_domain": 30, "known_scammer": 35})
RULE_TITLES: dict[str, str] = {r.id: r.title for r in RULES}
CRITICAL_IDS = frozenset({"fee_demand", "payment_app", "task_scam", "lookalike_domain", "money_mule",
                          "device_takeover", "qr_receive", "tourist_visa_work", "known_scammer"})
# Offers written in Hindi (Devanagari). Kept apart from the English patterns so each list stays readable;
# no \b here, because word boundaries are unreliable around Devanagari vowel signs.
_FEE_HI = r"(फ़ीस|फीस|शुल्क|चार्ज)"
HINDI_PATTERNS: dict[str, tuple[str, ...]] = {
    "fee_demand": (rf"(रजिस्ट्रेशन|पंजीकरण|ज्वाइनिंग|जॉइनिंग|सिक्योरिटी|प्रोसेसिंग|ट्रेनिंग|किट|आवेदन)\s*{_FEE_HI}",
                   rf"{_FEE_HI}\s*(जमा|भरें|भरना|भरनी|देनी|देना|दें|भेजें)", r"(रिफ़ंडेबल|रिफंडेबल|वापसी\s*योग्य)"),
    "payment_app": (r"(यूपीआई|फ़ोनपे|फोनपे|पेटीएम|गूगल\s*पे)",),
    "task_scam": (r"(लाइक|रिव्यू|रेटिंग|सब्सक्राइब).{0,40}(कमाएँ|कमाएं|कमाई|कमाओ|पैसे)",),
    "money_mule": (r"(बैंक\s*खात|अकाउंट).{0,60}(किराए|किराये|इस्तेमाल|उपयोग|पेमेंट\s*(लेने|प्राप्त))",),
    "device_takeover": (r"(एनीडेस्क|टीमव्यूअर|स्क्रीन\s*शेयर)",),
    "tourist_visa_work": (r"(टूरिस्ट|पर्यटक)\s*वीज़?ा",),
    "personal_data": (r"आधार", r"पैन\s*कार्ड", r"बैंक\s*(खाते|अकाउंट)\s*(की\s*|का\s*)?(जानकारी|विवरण|डिटेल|नंबर)", r"ओटीपी"),
    "messaging_only": (r"(व्हाट्सएप|व्हाट्सऐप|टेलीग्राम)",),
    "no_interview": (r"बिना\s*(किसी\s*)?(इंटरव्यू|साक्षात्कार)", r"(सीधा|सीधी|डायरेक्ट)\s*(चयन|भर्ती|जॉइनिंग)"),
    "unrealistic_pay": (r"(रोज़|रोज|रोजाना|रोज़ाना|प्रतिदिन|हर\s*दिन).{0,30}(कमाएँ|कमाएं|कमाई|कमाओ|₹|रुपये)", r"घर\s*बैठे"),
    "unsolicited": (r"(आपका|आपकी)\s*(रिज़्यूमे|रिज्यूमे|बायोडाटा|प्रोफ़ाइल|प्रोफाइल)\s*(शॉर्टलिस्ट|चयनित)",),
    "urgency": (r"(तुरंत|फ़ौरन|फौरन|आज\s*ही)", r"\d+\s*घंटे\s*(के\s*)?(अंदर|भीतर)", r"सीमित\s*(सीटें|सीट|पद)"),
    "guarantee": (r"(100\s*%|पक्की|गारंटीड)\s*(नौकरी|जॉब|प्लेसमेंट)", r"(नौकरी|जॉब)\s*(की\s*)?गारंटी"),
}
_COMPILED = [(r, [re.compile(p, re.IGNORECASE) for p in r.patterns + HINDI_PATTERNS.get(r.id, ())]) for r in RULES]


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
