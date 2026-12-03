"""Tests for English-to-Hindi translation logic and FastAPI endpoints."""

from fastapi.testclient import TestClient

from app.main import app
from app.translator import HindiTranslator, devanagari_to_roman, split_sentences


def test_split_sentences_preserves_abbreviations() -> None:
    text = "Dr. Sharma arrived at 5 p.m. Please meet him outside! Are you ready?"
    parts = split_sentences(text)
    assert parts == [
        "Dr. Sharma arrived at 5 p.m.",
        "Please meet him outside!",
        "Are you ready?",
    ]


def test_devanagari_to_roman_basic() -> None:
    roman = devanagari_to_roman("नमस्ते भारत")
    assert "namaste" in roman
    assert "bhaarat" in roman


def test_translator_english_to_hindi() -> None:
    translator = HindiTranslator(auto_download=False)
    result = translator.translate("Hello, how are you?\nThank you.")
    assert result.hindi
    assert "\n" in result.hindi
    # Output should contain Devanagari characters.
    assert any("\u0900" <= ch <= "\u097f" for ch in result.hindi)
    assert result.romanized
    assert result.duration_ms >= 0


def test_api_endpoints() -> None:
    with TestClient(app) as client:
        health_res = client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json() == {"status": "ok", "model_loaded": True}

        page_res = client.get("/")
        assert page_res.status_code == 200
        assert "English" in page_res.text and "Hindi" in page_res.text

        tr_res = client.post("/api/translate", json={"text": "Good morning! How are you?"})
        assert tr_res.status_code == 200
        body = tr_res.json()
        assert body["source"] == "Good morning! How are you?"
        assert any("\u0900" <= ch <= "\u097f" for ch in body["hindi"])
        assert body["romanized"]

        bad_res = client.post("/api/translate", json={"text": "   "})
        assert bad_res.status_code == 422
