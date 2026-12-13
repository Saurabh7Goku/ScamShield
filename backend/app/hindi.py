"""Hindi versions of the drafts a student sends or files: complaint, safe reply and WhatsApp warning.

Same rule as app.actions: templates filled only with facts pulled from the offer, never AI-written text,
so a complaint filed with the police never contains a guess. Words people actually type (UPI, PAN, OTP,
WhatsApp, LinkedIn) stay in English, the way they are used in everyday Hindi.
"""
import re

from app.actions import channel_key
from app.brands import BRANDS
from app.models import Report

FILL_HI = "[भरें]"

RULE_TITLES_HI: dict[str, str] = {
    "fee_demand": "नौकरी के लिए फ़ीस या डिपॉज़िट माँगा गया है",
    "payment_app": "UPI / वॉलेट / क्रिप्टो से पैसे भेजने को कहा गया है",
    "task_scam": "'लाइक या रिव्यू करो और कमाओ' वाला टास्क स्कैम",
    "money_mule": "दूसरों के पैसे घुमाने के लिए आपका बैंक खाता माँगा गया है",
    "device_takeover": "कोई ऐप इंस्टॉल करने या स्क्रीन शेयर करने को कहा गया है",
    "qr_receive": "पैसे 'पाने' के लिए QR स्कैन करने या UPI PIN डालने को कहा गया है",
    "tourist_visa_work": "टूरिस्ट वीज़ा पर विदेश में नौकरी",
    "overseas_job": "दक्षिण-पूर्व एशिया के स्कैम वाले इलाकों में नौकरी",
    "credential_phish": "ऑफ़र देखने के लिए लॉग-इन करने को कहा गया है",
    "fake_cheque": "सामान खरीदने के लिए चेक भेजा गया है",
    "parcel_reshipping": "घर पर पार्सल लेकर आगे भेजने का काम",
    "personal_data": "आधार, PAN या बैंक की जानकारी माँगी गई है",
    "free_email": "रिक्रूटर Gmail जैसे फ़्री ईमेल से लिख रहा है",
    "chat_interview": "इंटरव्यू सिर्फ़ चैट पर",
    "messaging_only": "बातचीत WhatsApp / Telegram पर ले जाई जा रही है",
    "no_interview": "बिना इंटरव्यू के चयन",
    "unrealistic_pay": "कम काम के लिए बहुत ज़्यादा पैसे",
    "unsolicited": "बिना आवेदन किए अचानक ऑफ़र",
    "urgency": "तुरंत फ़ैसला करने का दबाव",
    "guarantee": "पक्की नौकरी या प्लेसमेंट की गारंटी",
    "short_link": "छोटा या छुपाया हुआ लिंक",
}

LEVEL_HI = {"high": "संभवतः स्कैम", "medium": "सावधान रहें", "low": "असली लगता है, फिर भी जाँचें"}

SCAM_TYPE_HI = {
    "advance_fee": "फ़ीस लेकर नौकरी का झाँसा",
    "task_scam": "टास्क स्कैम (लाइक/रिव्यू करके कमाई)",
    "money_mule": "बैंक खाता इस्तेमाल करने वाला स्कैम (मनी म्यूल)",
    "device_takeover": "रिमोट ऐप से फ़ोन या कंप्यूटर पर कब्ज़ा",
    "identity_theft": "आधार/PAN से पहचान की चोरी",
    "overseas_trafficking": "विदेश में नौकरी के नाम पर फँसाना",
    "fake_cheque": "फ़र्ज़ी चेक स्कैम",
    "impersonation": "बड़ी कंपनी के नाम से फ़र्ज़ी ऑफ़र",
}

_CHANNEL_HI = {"whatsapp": "WhatsApp", "telegram": "Telegram", "website": "वेबसाइट", "email": "ईमेल", None: FILL_HI}

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_LATIN = re.compile(r"[A-Za-z]")


def is_hindi(text: str) -> bool:
    """True when the offer itself is mostly written in Devanagari, so the student likely prefers Hindi."""
    dev = len(_DEVANAGARI.findall(text))
    return dev >= 20 and dev >= len(_LATIN.findall(text)) * 0.5


def indicator_title_hi(report: Report, ind_id: str, title: str) -> str:
    if ind_id == "known_scammer":
        return f"{title.split(' was flagged')[0]} पहले भी स्कैम वाले ऑफ़र में मिल चुका है"
    if ind_id in RULE_TITLES_HI:
        return RULE_TITLES_HI[ind_id]
    company = report.claimed_company
    if ind_id == "lookalike_domain" and company:
        return f"{company} की वेबसाइट जैसी दिखने वाली नकली वेबसाइट"
    if ind_id == "impersonation":
        if "government" in title.lower():
            return "सरकारी संस्था होने का दावा, पर वेबसाइट .gov.in पर नहीं है"
        if company:
            return f"{company} होने का दावा, पर {company} का आधिकारिक डोमेन इस्तेमाल नहीं हो रहा"
    return title  # AI findings are written in English; better shown as-is than machine-translated


def _flags_hi(report: Report, bullet: str, limit: int) -> list[str]:
    return [f"{bullet} {indicator_title_hi(report, i.id, i.title)}" for i in report.indicators[:limit]]


def _line(label: str, items: list[str]) -> str:
    return f"- {label}: " + (", ".join(items) if items else "कुछ नहीं मिला")


def build_complaint_hi(report: Report) -> str:
    ev = report.evidence
    who = f" ({report.claimed_company} के नाम का गलत इस्तेमाल करके)" if report.claimed_company else ""
    flags = "\n".join(_flags_hi(report, "-", 8)) or "- (कोई संकेत नहीं मिला)"
    return f"""श्रेणी: Online Financial Fraud > Online Job Fraud (पोर्टल पर सबसे मिलता-जुलता विकल्प चुनें)

विषय: नौकरी/इंटर्नशिप का फ़र्ज़ी ऑफ़र{who}

मुझे नौकरी/इंटर्नशिप का एक ऑफ़र मिला है जो फ़र्ज़ी लगता है{who}।

क्या हुआ
- ऑफ़र मिलने की तारीख: {FILL_HI}
- कहाँ मिला: {_CHANNEL_HI[channel_key(report)]}
- ScamShield जोखिम स्कोर: {report.score}/100 ({LEVEL_HI[report.level]})

ऑफ़र में चेतावनी के संकेत
{flags}

संदिग्ध की जानकारी
{_line("UPI ID", ev.upi_ids)}
{_line("फ़ोन नंबर", ev.phones)}
{_line("ईमेल", ev.emails)}
{_line("वेबसाइट / लिंक", ev.links)}
{_line("ऑफ़र में लिखी रकम", ev.amounts)}

मैंने कितने पैसे दिए: {FILL_HI} (अगर कुछ नहीं दिया तो "कुछ नहीं" लिखें)
ट्रांज़ैक्शन / UTR ID: {FILL_HI}
भुगतान की तारीख: {FILL_HI}

संलग्न: ऑफ़र वाले मैसेज का स्क्रीनशॉट या कॉपी।

नाम: {FILL_HI}
फ़ोन: {FILL_HI}
"""


def build_safe_reply_hi(report: Report) -> str:
    brand = next((b for b in BRANDS if b.name == report.claimed_company), None)
    company = report.claimed_company or "आपकी कंपनी"
    official = f" (ऐसा पता जो @{brand.domains[0]} पर ख़त्म होता हो)" if brand else ""
    return f"""नमस्ते,

ऑफ़र के लिए धन्यवाद। आगे बढ़ने से पहले कृपया ये भेजें:
1. {company} के आधिकारिक ईमेल पते{official} से भेजा गया ऑफ़र लेटर।
2. हायरिंग मैनेजर का नाम और LinkedIn प्रोफ़ाइल, और मेरे इंटरव्यू की तारीख और पैनल।
3. लिखित में पुष्टि कि किसी भी चरण पर कोई फ़ीस, डिपॉज़िट या भुगतान नहीं लगेगा।

कोई भी दस्तावेज़ भेजने या भुगतान करने से पहले इन बातों की जाँच {company} के आधिकारिक करियर पेज पर की जाएगी।

धन्यवाद"""


def build_warning_hi(report: Report) -> str:
    lines = [f"⚠️ स्कैम अलर्ट: मैंने ScamShield से एक नौकरी/इंटर्नशिप ऑफ़र जाँचा। जोखिम {report.score}/100 ({LEVEL_HI[report.level]})।"]
    st = report.scam_type or {}
    if st.get("id") in SCAM_TYPE_HI:
        lines.append(f"तरीका: {SCAM_TYPE_HI[st['id']]}।")
    if report.claimed_company:
        lines.append(f"इसमें {report.claimed_company} के नाम का इस्तेमाल किया गया है।")
    flags = _flags_hi(report, "•", 4)
    if flags:
        lines += ["", "चेतावनी के संकेत:", *flags]
    ev = report.evidence
    ids = [*ev.upi_ids, *ev.phones, *ev.emails, *ev.links][:5]
    if ids:
        lines += ["", "इनमें से किसी से भी मैसेज आए तो जवाब न दें:", *(f"• {x}" for x in ids)]
    lines += ["", "नौकरी के लिए कभी फ़ीस न दें, और बैंक की जानकारी या आधार किसी को न भेजें। शिकायत: 1930 पर कॉल करें या cybercrime.gov.in"]
    return "\n".join(lines)
