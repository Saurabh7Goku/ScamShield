"""ScamShield API. Run: uvicorn app.main:app --reload --port 8000 (from backend/)."""
import logging
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.extract import ExtractedInput, ExtractionError, from_image, from_pdf, from_text, from_url
from app.llm import LOCAL_LLM_URL
from app.models import Report
from app import stats
from app.pipeline import analyze_extracted

logging.basicConfig(level=logging.INFO)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"
SAMPLES = {
    "obvious_scam": "Obvious scam (WhatsApp)",
    "subtle_scam": "Subtle scam (email)",
    "no_fee_mule": "No fee: bank-account job",
    "no_fee_overseas": "No fee: job abroad",
    "hindi_whatsapp": "Hindi WhatsApp offer",
    "genuine_offer": "Genuine offer letter",
}

app = FastAPI(title="ScamShield")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def _extract(text: str | None, url: str | None, file: UploadFile | None) -> ExtractedInput:
    given = [x for x in ((text or "").strip(), (url or "").strip(), file and file.filename) if x]
    if len(given) != 1:
        raise ExtractionError("Provide text, a file, or a URL.")
    if file is not None and file.filename:
        data = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise ExtractionError("File is larger than 10 MB.")
        if file.content_type == "application/pdf":
            return from_pdf(data)
        if file.content_type in IMAGE_TYPES:
            return from_image(data)
        raise ExtractionError("Upload a PDF, PNG, JPG or WEBP file.")
    if (url or "").strip():
        return from_url(url)
    return from_text(text)


@app.post("/api/analyze", response_model=Report)
def analyze(text: str | None = Form(None), url: str | None = Form(None),
            file: UploadFile | None = File(None), ai: bool = Form(True)) -> Report:
    try:
        extracted = _extract(text, url, file)
    except ExtractionError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    report = analyze_extracted(extracted, use_ai=ai)
    if ai:  # the instant preview is the same check, so only the full result is counted
        _record(report, "web")
    return report


def _record(report: Report, source: str) -> None:
    try:
        stats.record(report, source)
    except Exception:  # statistics must never break a check
        logging.getLogger("scamshield").exception("Could not record check statistics")


@app.get("/api/stats")
def get_stats(days: int = 30) -> dict:
    return stats.summary(max(1, min(days, 365)))


@app.get("/api/stats/alert")
def get_alert(days: int = 7, lang: str = "en", check_url: str = "") -> dict:
    s = stats.summary(max(1, min(days, 365)))
    return {"text": stats.batch_alert(s, "hi" if lang == "hi" else "en", check_url[:200])}


EVAL_DIR = Path(__file__).resolve().parent.parent / "eval" / "results"


@app.get("/api/eval")
def get_eval() -> dict:
    """Latest accuracy-check results (rules-only and with the AI), as written by `python -m eval.run`."""
    import json
    return {mode: json.loads((EVAL_DIR / f"latest-{mode}.json").read_text(encoding="utf-8"))
            for mode in ("rules", "ai") if (EVAL_DIR / f"latest-{mode}.json").exists()}


@app.get("/api/samples")
def samples() -> list[dict]:
    return [{"id": sid, "title": title, "text": (SAMPLES_DIR / f"{sid}.txt").read_text(encoding="utf-8").strip()}
            for sid, title in SAMPLES.items()]


@app.get("/api/health")
def health() -> dict:
    try:
        local_ok = httpx.get(f"{LOCAL_LLM_URL}/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        local_ok = False
    return {"api": "ok", "local_llm": local_ok}
