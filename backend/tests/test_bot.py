import pytest

import app.pipeline as pipeline
from bot.telegram_bot import ScamShieldBot, format_report


class FakeAPI:
    def __init__(self, files=None):
        self.sent = []
        self.files = files or {}

    def send(self, chat_id, text, html_mode=True):
        self.sent.append((chat_id, text, html_mode))

    def typing(self, chat_id):
        pass

    def download(self, file_id):
        return self.files[file_id]


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": None)


def msg(text=None, **extra):
    m = {"chat": {"id": 42}, **extra}
    if text is not None:
        m["text"] = text
    return {"update_id": 1, "message": m}


SCAM = "Amazon internship <urgent>! Pay Rs 999 registration fee to hr.pay@ybl. Mail amazon.jobs@gmail.com"


def test_text_message_gets_verdict():
    api = FakeAPI()
    ScamShieldBot(api).handle(msg(SCAM))
    chat, text, html_mode = api.sent[-1]
    assert chat == 42 and html_mode and "Likely scam" in text and "<code>hr.pay@ybl</code>" in text


def test_report_escapes_html():
    api = FakeAPI()
    bot = ScamShieldBot(api)
    bot.handle(msg(SCAM))
    assert "<urgent>" not in format_report(bot.last[42])


def test_complaint_after_check():
    api = FakeAPI()
    bot = ScamShieldBot(api)
    bot.handle(msg(SCAM))
    bot.handle(msg("/complaint"))
    _, text, html_mode = api.sent[-1]
    assert "hr.pay@ybl" in text and html_mode is False


def test_complaint_before_check():
    api = FakeAPI()
    ScamShieldBot(api).handle(msg("/complaint"))
    assert "first" in api.sent[-1][1]


def test_start_shows_welcome():
    api = FakeAPI()
    ScamShieldBot(api).handle(msg("/start"))
    assert "ScamShield" in api.sent[-1][1]


def test_unsupported_document_is_friendly():
    api = FakeAPI(files={"f1": b"zip"})
    ScamShieldBot(api).handle(msg(document={"file_id": "f1", "mime_type": "application/zip"}))
    assert "PDF" in api.sent[-1][1]


def test_sticker_only_message_is_friendly():
    api = FakeAPI()
    ScamShieldBot(api).handle(msg(sticker={"file_id": "x"}))
    assert "screenshot" in api.sent[-1][1]


def test_why_command_explains_score(monkeypatch):
    from app import pipeline
    monkeypatch.setattr(pipeline, "analyze_text", lambda text, facts="": None)
    from app.extract import ExtractedInput
    from bot.telegram_bot import format_report, format_why
    r = pipeline.analyze_extracted(ExtractedInput(
        "Install AnyDesk so our HR can complete onboarding. Receive client payments into your personal bank account "
        "and transfer the funds to our partner accounts.", "text"))
    assert "Pattern:" in format_report(r)
    why = format_why(r)
    assert "Score arithmetic" in why and f"Final: {r.score}/100" in why and "👉" in why


def test_hindi_command_switches_drafts():
    api = FakeAPI()
    bot = ScamShieldBot(api)
    bot.handle(msg(SCAM))
    bot.handle(msg("/hindi"))
    bot.handle(msg("/reply"))
    assert "नमस्ते" in api.sent[-1][1]
    bot.handle(msg("/english"))
    bot.handle(msg("/complaint"))
    assert "Subject:" in api.sent[-1][1]


def test_hindi_offer_gets_hindi_drafts_by_default():
    api = FakeAPI()
    bot = ScamShieldBot(api)
    bot.handle(msg("बधाई हो! बिना इंटरव्यू चयन। 24 घंटे के अंदर ₹1,499 रजिस्ट्रेशन फीस यूपीआई से hr.pay@ybl पर जमा करें, आधार भेजें"))
    bot.handle(msg("/complaint"))
    assert "विषय:" in api.sent[-1][1] and "hr.pay@ybl" in api.sent[-1][1]


def test_repeat_scammer_shown_in_chat():
    api = FakeAPI()
    bot = ScamShieldBot(api)
    bot.handle(msg(SCAM))
    bot.handle(msg("New opening! Pay Rs 500 kit fee to hr.pay@ybl today"))
    assert "Seen before" in api.sent[-1][1] and "hr.pay@ybl" in api.sent[-1][1]
