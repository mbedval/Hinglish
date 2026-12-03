"""FastAPI web server for English-to-Hindi message translation."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.translator import HindiTranslator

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
