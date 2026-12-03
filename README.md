# English to Hindi Translator Web App

A fast, offline-capable Python web application built with **FastAPI**, **CTranslate2**, and **SentencePiece** that translates typed English messages into Hindi (Devanagari script) along with optional Romanized pronunciation.

## Features

- **Instant English → Hindi translation** via a local neural translation model (`ctranslate2` + `sentencepiece`), with no external API keys or rate limits.
- **Interactive web UI** (`/`):
  - Auto-translate as you type (with debounce) or manual translate (`Ctrl+Enter` / button).
  - Multi-sentence and multi-line paragraph support.
  - One-click copy, browser text-to-speech (`hi-IN`), sample prompts, and local translation history.
  - Optional Romanized Hindi (Hinglish) pronunciation display.
- **REST API** (`/api/translate`, `/health`).

## Setup & Run

1. Activate the virtual environment (or create one and install `requirements.txt`):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Start the web server:
   ```bash
   python run.py
   ```
   (On first run, if `models/en_hi` is missing, it automatically downloads the English-to-Hindi model.)
3. Open <http://127.0.0.1:8002> in your browser.

## Run Tests

```bash
.venv/bin/pytest -v
```
