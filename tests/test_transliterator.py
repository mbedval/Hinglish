"""Tests for English-script (Hinglish) to Devanagari Hindi script conversion and API."""

from fastapi.testclient import TestClient

from app.main import app
from app.transliterator import roman_to_devanagari, roman_to_script, transliterate_hinglish


def test_roman_to_devanagari_common_sentences() -> None:
    assert roman_to_devanagari("namaste doston, aap kaise ho?") == "नमस्ते दोस्तों, आप कैसे हो?"
    assert (
        roman_to_devanagari("mera naam rahul hai aur main bharat mein rehta hoon.")
        == "मेरा नाम राहुल है और मैं भारत में रहता हूँ।"
    )
    assert (
        roman_to_devanagari("aaj mausam bahut achha hai")
        == "आज मौसम बहुत अच्छा है"
    )


def test_roman_to_devanagari_phonetic_names_and_clusters() -> None:
    assert roman_to_devanagari("rohit") == "रोहित"
    assert roman_to_devanagari("priya") == "प्रिया"
    assert roman_to_devanagari("vikram") == "विक्रम"
    assert roman_to_devanagari("sangeet") == "संगीत"
    assert roman_to_devanagari("muskurahat") == "मुस्कुराहट"
    assert roman_to_devanagari("sajawat") == "सजावट"
    assert roman_to_devanagari("karenge") == "करेंगे"


def test_roman_to_devanagari_preserves_newlines_digits_and_abbreviations() -> None:
    text = "Dr. Sharma\nkal subah 9 baje milte hain."
    converted = roman_to_devanagari(text)
    assert converted == "डॉ. शर्मा\nकल सुबह 9 बजे मिलते हैं।"


def test_roman_to_devanagari_preserves_hashtags_and_mentions() -> None:
    text = "aaj @narendramodi ji ne #womenreservationbill par baat ki."
    assert (
        roman_to_devanagari(text)
        == "आज @narendramodi जी ने #womenreservationbill पर बात की।"
    )
    assert (
        roman_to_devanagari("#WomenReservationBill, @Narendra_Modi_123!")
        == "#WomenReservationBill, @Narendra_Modi_123!"
    )
    assert roman_to_devanagari("namaste @narendramodi.") == "नमस्ते @narendramodi."


def test_roman_to_script_gujarati() -> None:
    assert roman_to_script("kem cho? hu majama chu.", language="gu") == "કેમ છો? હું મજામાં છું."
    assert (
        roman_to_script("maru naam rahul che ane hu gujarat ma rahu chu.", language="gu")
        == "મારું નામ રાહુલ છે અને હું ગુજરાત માં રહું છું."
    )
    assert roman_to_script("rohit priya sangeet", language="gu") == "રોહિત પ્રિયા સંગીત"
    assert (
        roman_to_script("aaje @narendramodi ji sathe #womenreservationbill par vaat.", language="gu")
        == "આજે @narendramodi જી સાથે #womenreservationbill પર વાત."
    )


def test_transliterate_hinglish_empty_and_timing() -> None:
    empty = transliterate_hinglish("   ")
    assert empty.hindi == ""
    assert empty.converted == ""
    assert empty.language == "hi"
    assert empty.duration_ms == 0.0

    result = transliterate_hinglish("shukriya bhai")
    assert result.hindi == "शुक्रिया भाई"
    assert result.converted == "शुक्रिया भाई"
    assert result.language == "hi"
    assert result.duration_ms >= 0.0

    gu_result = transliterate_hinglish("aabhar bhai", language="gu")
    assert gu_result.converted == "આભાર ભાઈ"
    assert gu_result.language == "gu"


def test_transliterate_api_and_new_ui_section() -> None:
    with TestClient(app) as client:
        page_res = client.get("/")
        assert page_res.status_code == 200
        assert 'id="tab-translator"' in page_res.text
        assert 'id="tab-converter"' in page_res.text
        assert 'id="panel-translator"' in page_res.text
        assert 'id="panel-converter"' in page_res.text
        assert 'id="hinglish-section"' in page_res.text
        assert 'id="hinglish-input"' in page_res.text
        assert 'id="hinglish-output"' in page_res.text
        assert 'id="hinglish-lang-select"' in page_res.text
        assert 'value="gu"' in page_res.text
        assert "/static/brand-styles.css" in page_res.text
        assert "/static/brand-styles.js" in page_res.text
        assert "group-purple" in page_res.text
        assert "group-pink" in page_res.text
        assert "group-cyan" in page_res.text
        assert "group-green" in page_res.text

        res = client.post(
            "/api/transliterate",
            json={"text": "Namaste Bharat! Aap kaise ho?"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["source"] == "Namaste Bharat! Aap kaise ho?"
        assert body["language"] == "hi"
        assert body["converted"] == "नमस्ते भारत! आप कैसे हो?"
        assert body["hindi"] == "नमस्ते भारत! आप कैसे हो?"
        assert body["duration_ms"] >= 0

        gu_res = client.post(
            "/api/transliterate",
            json={"text": "Kem cho? Hu majama chu.", "language": "gu"},
        )
        assert gu_res.status_code == 200
        gu_body = gu_res.json()
        assert gu_body["language"] == "gu"
        assert gu_body["converted"] == "કેમ છો? હું મજામાં છું."

        bad_lang_res = client.post(
            "/api/transliterate",
            json={"text": "namaste", "language": "xx"},
        )
        assert bad_lang_res.status_code == 422

        bad_res = client.post("/api/transliterate", json={"text": "   "})
        assert bad_res.status_code == 422
