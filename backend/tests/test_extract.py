import pytest

from app.extract import ExtractionError, from_image, from_pdf, from_text, from_url
from app.llm import LLMUnavailable


def make_pdf(text):
    from fpdf import FPDF
    p = FPDF()
    p.add_page()
    p.set_font("Helvetica", size=12)
    if text:
        p.cell(text=text)
    return bytes(p.output())


def test_text_strips():
    assert from_text("  hi  ").text == "hi"


def test_empty_text_raises():
    with pytest.raises(ExtractionError):
        from_text("   ")


def test_pdf_text_layer():
    assert "registration fee" in from_pdf(make_pdf("Pay the registration fee today please")).text


def test_garbage_pdf_is_friendly():
    with pytest.raises(ExtractionError, match="PDF"):
        from_pdf(b"not a pdf")


def test_empty_pdf_without_ai_is_friendly():
    with pytest.raises(ExtractionError, match="Paste the text"):
        from_pdf(make_pdf(""))


def test_image_without_ai_is_friendly(monkeypatch):
    def boom(*a):
        raise LLMUnavailable()
    monkeypatch.setattr("app.extract.transcribe_image", boom)
    with pytest.raises(ExtractionError, match="Paste the text"):
        from_image(b"x")


def test_url_rejects_non_http():
    with pytest.raises(ExtractionError):
        from_url("file:///etc/passwd")
