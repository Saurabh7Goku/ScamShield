"""ScamShield Telegram bot: forward a suspicious offer (text, screenshot or PDF), get the verdict back.

Run from backend/ (needs the local LLM running for screenshots):
    set TELEGRAM_BOT_TOKEN=<token from @BotFather>
    .venv\\Scripts\\python -m bot.telegram_bot

Uses Telegram's Bot API with long polling, so it works behind NAT / venue Wi-Fi with no public URL.
"""
import html
import logging
import os
import time

import httpx

from app import stats
from app.extract import ExtractionError, from_image, from_pdf, from_text
from app.models import Report
from app.pipeline import analyze_extracted

log = logging.getLogger("scamshield.bot")

MAX_MESSAGE = 4000  # Telegram's limit is 4096 characters
LEVEL_ICON = {"high": "🔴", "medium": "🟠", "low": "🟢"}
WELCOME = (
    "👋 <b>ScamShield</b> checks job and internship offers for scams.\n\n"
    "Forward me the WhatsApp message, paste the email, or send a screenshot or the offer letter PDF. "
    "I'll tell you how risky it is, which lines are suspicious, and what to do next.\n\n"
    "/complaint gives a ready-to-file cybercrime complaint for the last offer you checked.\n"
    "/reply gives a safe message to send back to the 'recruiter'.\n"
    "/why explains how the score was worked out.\n"
    "/hindi sends the complaint and reply in Hindi (हिन्दी), /english switches back. "
    "Offers written in Hindi get Hindi drafts automatically."
)


def _e(s: str) -> str:
    return html.escape(s, quote=False)


def format_report(r: Report) -> str:
    lines = [f"{LEVEL_ICON[r.level]} <b>{_e(r.label)}</b> · risk <b>{r.score}/100</b>", f"<i>{_e(r.summary)}</i>"]

    for seen in r.seen_before[:3]:
        n = seen["count"]
        lines += ["", f"🔁 <b>Seen before:</b> <code>{_e(seen['value'])}</code> was in {n} earlier scam "
                      f"check{'s' if n > 1 else ''}. Same scammer, new message."]

    if r.scam_type:
        st = r.scam_type
        lines += ["", f"🧩 <b>Pattern: {_e(st['name'])}</b>",
                  f"This message is at step {st['current_stage'] + 1} of {len(st['stages'])}: {_e(st['stages'][st['current_stage']])}",
                  f"⏭ <b>Next they'll likely:</b> {_e(st['next_move'])}"]

    if r.indicators:
        lines += ["", "<b>Red flags</b>"]
        for i in r.indicators[:6]:
            quote = f" — “{_e(i.evidence)}”" if i.evidence else ""
            lines.append(f"• {_e(i.title)}{quote}")

    ev = r.evidence
    details = [("UPI", ev.upi_ids), ("Phone", ev.phones), ("Email", ev.emails), ("Link", ev.links)]
    details = [(k, v) for k, v in details if v]
    if details and r.level != "low":
        lines += ["", "<b>Scammer details to report</b>"]
        lines += [f"{k}: " + ", ".join(f"<code>{_e(x)}</code>" for x in v) for k, v in details]

    lines += ["", "<b>What to do</b>"]
    lines += [f"{n}. {_e(t)}" for n, t in enumerate(r.recommendations[:4], 1)]

    if r.level != "low":
        lines += ["", "📞 Already paid or shared details? Call <b>1930</b> now or report at cybercrime.gov.in",
                  "Send /complaint for a ready-to-file complaint, or /reply for a safe reply to the sender."
                  + (" (हिन्दी में मिलेगा; अंग्रेज़ी के लिए /english)" if r.lang == "hi" else " Send /hindi for Hindi.")]
    lines += ["", "Send /why to see how this score was worked out."]
    if not r.ai_used:
        lines += ["", "<i>AI model offline: result from the red-flag rules only.</i>"]
    return "\n".join(lines)[:MAX_MESSAGE]


def format_why(r: Report) -> str:
    """The explainable part: scam playbook, AI reasoning, genuine-looking signs and the score arithmetic."""
    lines = [f"<b>Why {r.score}/100?</b>"]
    if r.scam_type:
        st = r.scam_type
        lines += ["", f"<b>How a {_e(st['name'].lower())} unfolds</b>"]
        for i, stage in enumerate(st["stages"]):
            mark = "👉" if i == st["current_stage"] else ("✔️" if i < st["current_stage"] else "▫️")
            lines.append(f"{mark} {i + 1}. {_e(stage)}")
    if r.ai_reasoning:
        lines += ["", "<b>How the AI reasoned</b>"] + [f"{n}. {_e(t)}" for n, t in enumerate(r.ai_reasoning, 1)]
    if r.legit_signals:
        lines += ["", "<b>Signs it's genuine</b>" if r.level == "low" else "<b>Why it might look convincing</b>"]
        lines += [f"• {_e(t)}" for t in r.legit_signals]
    b = r.breakdown
    if b:
        lines += ["", "<b>Score arithmetic</b>"] + [f"+{p.points}  {_e(p.title)}" for p in b.rule_points]
        lines.append(f"Rules total: <b>{b.rule_score}</b>")
        if b.ai_risk is not None:
            lines.append(f"AI estimate: <b>{b.ai_risk}</b>")
            lines.append(f"{round(b.rule_weight * 100)}% × {b.rule_score} + {round(b.ai_weight * 100)}% × {b.ai_risk} = {b.blended}")
        if b.critical_floor is not None:
            lines.append(f"Raised to {b.critical_floor} because of a critical red flag")
        lines.append(f"<b>Final: {b.final}/100</b>")
    return "\n".join(lines)[:MAX_MESSAGE]


class TelegramAPI:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"
        self.file_base = f"https://api.telegram.org/file/bot{token}"
        self.http = httpx.Client(timeout=60)

    def call(self, method: str, **params) -> dict:
        resp = self.http.post(f"{self.base}/{method}", json=params)
        resp.raise_for_status()
        return resp.json()["result"]

    def send(self, chat_id: int, text: str, html_mode: bool = True) -> None:
        params = {"chat_id": chat_id, "text": text[:MAX_MESSAGE]}
        if html_mode:
            params["parse_mode"] = "HTML"
        self.call("sendMessage", **params)

    def typing(self, chat_id: int) -> None:
        self.call("sendChatAction", chat_id=chat_id, action="typing")

    def download(self, file_id: str) -> bytes:
        path = self.call("getFile", file_id=file_id)["file_path"]
        return self.http.get(f"{self.file_base}/{path}").content


class ScamShieldBot:
    def __init__(self, api):
        self.api = api
        self.last: dict[int, Report] = {}
        self.lang: dict[int, str] = {}  # per-chat choice from /hindi or /english; unset = follow the offer's language

    def handle(self, update: dict) -> None:
        msg = update.get("message") or update.get("channel_post")
        if not msg:
            return
        chat = msg["chat"]["id"]
        text = (msg.get("text") or msg.get("caption") or "").strip()

        if text.startswith("/start") or text.startswith("/help"):
            self.api.send(chat, WELCOME)
            return
        if text.startswith("/why"):
            r = self.last.get(chat)
            self.api.send(chat, format_why(r) if r else "Send me an offer to check first.")
            return
        if text.startswith("/hindi") or text.startswith("/english"):
            hindi = text.startswith("/hindi")
            self.lang[chat] = "hi" if hindi else "en"
            self.api.send(chat, "ठीक है, अब शिकायत और जवाब हिन्दी में मिलेंगे। अंग्रेज़ी के लिए /english भेजें।" if hindi
                          else "OK, drafts will be in English. Send /hindi for Hindi.")
            return
        if text.startswith("/complaint") or text.startswith("/reply"):
            r = self.last.get(chat)
            if r is None:
                self.api.send(chat, "Send me an offer to check first.")
            else:
                hindi = self.lang.get(chat, r.lang) == "hi"
                if text.startswith("/complaint"):
                    draft = r.complaint_hi if hindi else r.complaint
                else:
                    draft = r.safe_reply_hi if hindi else r.safe_reply
                self.api.send(chat, draft, html_mode=False)
            return

        self.api.typing(chat)
        try:
            extracted = self._extract(msg, text)
        except ExtractionError as e:
            self.api.send(chat, _e(str(e)))
            return
        if extracted is None:
            self.api.send(chat, "Send the offer as text, a screenshot, or a PDF.")
            return
        report = analyze_extracted(extracted)
        self.last[chat] = report
        try:
            stats.record(report, "telegram")
        except Exception:
            log.exception("Could not record check statistics")
        self.api.send(chat, format_report(report))

    def _extract(self, msg: dict, text: str):
        if msg.get("photo"):
            return from_image(self.api.download(msg["photo"][-1]["file_id"]))
        doc = msg.get("document")
        if doc:
            mime = doc.get("mime_type", "")
            data = self.api.download(doc["file_id"])
            if mime == "application/pdf":
                return from_pdf(data)
            if mime.startswith("image/"):
                return from_image(data)
            raise ExtractionError("I can read text, screenshots and PDF files.")
        if text:
            return from_text(text)
        return None


def load_env_file(path: str) -> None:
    """Read KEY=VALUE lines from backend/.env (git-ignored) without overriding real env vars."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # its request logs would print the token in URLs
    load_env_file(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in backend/.env (create a bot with @BotFather in Telegram).")

    class _Redact(logging.Filter):  # error messages can contain the Bot API URL, which embeds the token
        def filter(self, record: logging.LogRecord) -> bool:
            record.msg = str(record.getMessage()).replace(token, "<token>")
            record.args = ()
            if record.exc_info and record.exc_info[1] is not None:
                record.exc_text = logging.Formatter().formatException(record.exc_info).replace(token, "<token>")
                record.exc_info = None
            return True

    for h in logging.getLogger().handlers:
        h.addFilter(_Redact())
    api = TelegramAPI(token)
    bot = ScamShieldBot(api)
    me = api.call("getMe")
    log.info("ScamShield bot running as @%s", me.get("username"))
    offset = 0
    while True:
        try:
            updates = api.http.post(f"{api.base}/getUpdates", json={"offset": offset, "timeout": 30},
                                    timeout=40).json().get("result", [])
        except httpx.HTTPError as e:
            log.warning("polling failed: %s", e)
            time.sleep(3)
            continue
        for u in updates:
            offset = u["update_id"] + 1
            try:
                bot.handle(u)
            except Exception:  # noqa: BLE001 - one bad message must not stop the bot
                log.exception("failed to handle update")
                try:
                    chat = (u.get("message") or {}).get("chat", {}).get("id")
                    if chat:
                        api.send(chat, "Something went wrong checking that. Try again, or paste the text.")
                except Exception:  # noqa: BLE001
                    pass


if __name__ == "__main__":
    main()
