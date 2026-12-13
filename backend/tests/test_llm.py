import io

import pytest

from app import llm
from app.models import AIVerdict

V = AIVerdict(risk_score=80, summary="s", indicators=[], recommendations=[])


def boom(*a, **k):
    raise RuntimeError("down")


@pytest.fixture(autouse=True)
def two_providers(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDERS", "local,claude")


def test_first_provider_wins(monkeypatch):
    monkeypatch.setattr(llm, "ANALYZERS", {"local": lambda t: V, "claude": boom})
    assert llm.analyze_text("x") == (V, "local")


def test_falls_back_to_second(monkeypatch):
    monkeypatch.setattr(llm, "ANALYZERS", {"local": boom, "claude": lambda t: V})
    assert llm.analyze_text("x") == (V, "claude")


def test_all_fail_returns_none(monkeypatch):
    monkeypatch.setattr(llm, "ANALYZERS", {"local": boom, "claude": boom})
    assert llm.analyze_text("x") is None


def test_user_message_wraps_offer():
    assert llm._user_message("hello") == "<offer>\nhello\n</offer>"


def test_local_sends_json_schema(monkeypatch):
    seen = {}

    def fake_chat(messages, **extra):
        seen.update(extra, messages=messages)
        return V.model_dump_json()

    monkeypatch.setattr(llm, "_local_chat", fake_chat)
    assert llm._local_analyze(llm._user_message("offer", "Today's date: 13 December 2026")) == V
    assert seen["response_format"]["type"] == "json_schema"
    assert "<offer>" in seen["messages"][1]["content"]
    assert "<checked_facts>" in seen["messages"][1]["content"]


def test_transcribe_bad_image_raises():
    with pytest.raises(llm.LLMUnavailable):
        llm.transcribe_image(b"not an image")


def test_transcribe_falls_back(monkeypatch):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (10, 10)).save(buf, format="JPEG")
    monkeypatch.setattr(llm, "TRANSCRIBERS", {"local": boom, "claude": lambda png: " hi "})
    assert llm.transcribe_image(buf.getvalue()) == "hi"
