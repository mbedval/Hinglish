# English to Hindi Translator Web App

A fast, offline-capable Python web application built with **FastAPI**, **CTranslate2**, and **SentencePiece** that translates typed English messages into Hindi (Devanagari script) along with optional Romanized pronunciation.

## Features

- **Instant English → Hindi translation** via a local neural translation model (`ctranslate2` + `sentencepiece`), with no external API keys or rate limits.
- **English Text → Indian Script Converter (Hindi / Gujarati)** in a dedicated second tab, converting English-written Hindi (Hinglish) or Gujarati (Gujlish) words directly into Devanagari or Gujarati script with language selection.
- **Interactive 2-tab web UI** (`/`):
  - Tab 1: **English to Hindi Translator** with auto-translate, Romanized pronunciation toggle, and local translation history.
  - Tab 2: **English Text to Indian Script Converter** with Hindi / Gujarati language picker, auto-convert, and `#`/`@` tag preservation.
  - Multi-sentence and multi-line paragraph support, one-click copy, browser text-to-speech (`hi-IN` / `gu-IN`), and sample prompts.
- **REST API** (`/api/translate`, `/api/transliterate`, `/health`).

## Setup & Run

1. Activate the virtual environment (or create one and install `requirements.txt`):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Start the web server:
   ```bash
   python app.py
   ```
   (On first run, if `models/en_hi` is missing, it automatically downloads the English-to-Hindi model.)
3. Open <http://127.0.0.1:8002> in your browser.

## Run Tests

```bash
.venv/bin/pytest -v
```
