"""FastAPI web server for English-to-Hindi message translation."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.translator import HindiTranslator
from app.transliterator import transliterate_hinglish

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

translator = HindiTranslator()


class TranslateRequest(BaseModel):
    """Payload for translating an English message to Hindi."""

    text: str = Field(..., min_length=1, max_length=5000, description="English text to translate")


class TranslateResponse(BaseModel):
    """Translation result returned by the API."""

    source: str
    hindi: str
    romanized: str
    duration_ms: float


class TransliterateRequest(BaseModel):
    """Payload for converting English-script text into an Indian script."""

    text: str = Field(..., min_length=1, max_length=5000, description="English-written text to convert")
    language: str = Field("hi", description="Target language code ('hi' for Hindi, 'gu' for Gujarati)")


class TransliterateResponse(BaseModel):
    """Transliteration result returned by the API."""

    source: str
    language: str
    converted: str
    hindi: str
    duration_ms: float


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Preload the translation model on startup for instant first requests."""
    translator.load()
    yield


app = FastAPI(
    title="English to Hindi Translator",
    description="Web app that translates English messages into Hindi using an offline neural model.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the translator web page."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, object]:
    """Return service health and model readiness."""
    return {"status": "ok", "model_loaded": translator.is_loaded}


@app.post("/api/translate", response_model=TranslateResponse)
def translate_message(payload: TranslateRequest) -> TranslateResponse:
    """Translate an English message into Hindi."""
    cleaned = payload.text.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Please enter a non-empty English message.")

    result = translator.translate(payload.text)
    return TranslateResponse(
        source=result.source,
        hindi=result.hindi,
        romanized=result.romanized,
        duration_ms=result.duration_ms,
    )


@app.post("/api/transliterate", response_model=TransliterateResponse)
def transliterate_message(payload: TransliterateRequest) -> TransliterateResponse:
    """Convert English-script text into Hindi or Gujarati script."""
    cleaned = payload.text.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Please enter non-empty English-written text.")

    try:
        result = transliterate_hinglish(payload.text, language=payload.language)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return TransliterateResponse(
        source=result.source,
        language=result.language,
        converted=result.converted,
        hindi=result.hindi,
        duration_ms=result.duration_ms,
    )
