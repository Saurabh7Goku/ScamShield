"""Turn every supported input into plain text."""
import io
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.llm import LLMUnavailable, transcribe_image

MAX_SCANNED_PAGES = 3


class ExtractionError(ValueError):
    """Message is shown to the user as-is."""


@dataclass
class ExtractedInput:
    text: str
    input_type: str


def from_text(text: str) -> ExtractedInput:
    text = (text or "").strip()
    if not text:
        raise ExtractionError("Please paste the offer text.")
    return ExtractedInput(text, "text")


def from_pdf(data: bytes) -> ExtractedInput:
    try:
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages).strip()
    except Exception as e:  # noqa: BLE001
        raise ExtractionError("That file isn't a readable PDF.") from e
    if len(text) >= 20:
        return ExtractedInput(text, "pdf")
    # Scanned PDF: read the embedded page images with the vision model.
    try:
        parts = [transcribe_image(img.data) for page in reader.pages[:MAX_SCANNED_PAGES] for img in page.images]
    except LLMUnavailable as e:
        raise ExtractionError("This PDF has no readable text. Paste the text instead.") from e
    text = "\n".join(parts).strip()
    if not text:
        raise ExtractionError("This PDF has no readable text. Paste the text instead.")
    return ExtractedInput(text, "pdf")


def from_image(data: bytes) -> ExtractedInput:
    try:
        text = transcribe_image(data)
    except LLMUnavailable as e:
        raise ExtractionError("Reading images needs the AI model running. Paste the text instead.") from e
    return ExtractedInput(text, "image")


def from_url(url: str) -> ExtractedInput:
    url = (url or "").strip()
    if urlparse(url).scheme not in ("http", "https"):
        raise ExtractionError("Enter a website link starting with http:// or https://")
    try:
        resp = httpx.get(url, timeout=8, follow_redirects=True,
                         headers={"User-Agent": "Mozilla/5.0 (ScamShield offer checker)"})
        resp.raise_for_status()
    except httpx.HTTPError as e:
        raise ExtractionError("Couldn't open that website.") from e
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    if not text:
        raise ExtractionError("That website has no readable text.")
    return ExtractedInput(text, "url")
