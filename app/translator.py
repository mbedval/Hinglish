"""Offline neural English-to-Hindi translator powered by CTranslate2 and SentencePiece."""

from __future__ import annotations

import logging
import re
import threading
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import ctranslate2
import requests
import sentencepiece as spm

logger = logging.getLogger(__name__)

MODEL_URL = "https://argos-net.com/v1/translate-en_hi-1_1.argosmodel"
DEFAULT_MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "en_hi"

# Abbreviations (lowercased without trailing dot) that should not end a sentence.
_ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs",
    "e.g", "i.e", "fig", "no", "vol", "jan", "feb",
    "mar", "apr", "aug", "sept", "sep", "oct", "nov", "dec",
}
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

# Devanagari to readable Romanized Hindi (Hinglish) mapping.
_CONSONANTS: dict[str, str] = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f",
}
_VOWELS: dict[str, str] = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "ऑ": "o", "ॲ": "e",
}
_MATRAS: dict[str, str] = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॉ": "o", "ॅ": "e",
}
_VIRAMA = "्"
_NUKTA = "़"
_SIGNS: dict[str, str] = {
    "ं": "n",
    "ँ": "n",
    "ः": "h",
    "।": ".",
    "॥": ".",
}
_DIGITS: dict[str, str] = {
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}


@dataclass(frozen=True)
class TranslationResult:
    """Structured result returned by the translator."""

    source: str
    hindi: str
    romanized: str
    duration_ms: float


def split_sentences(line: str) -> list[str]:
    """Split a single non-empty line into sentences while preserving abbreviations."""
    stripped = line.strip()
    if not stripped:
        return []

    raw_parts = [part.strip() for part in _SENTENCE_SPLIT_RE.split(stripped) if part.strip()]
    if len(raw_parts) <= 1:
        return raw_parts or [stripped]

    merged: list[str] = []
    for part in raw_parts:
        if merged and merged[-1].endswith("."):
            last_token = merged[-1].rsplit(None, 1)[-1][:-1].lower()
            if last_token in _ABBREVIATIONS:
                merged[-1] = f"{merged[-1]} {part}"
                continue
        merged.append(part)
    return merged


def devanagari_to_roman(text: str) -> str:
    """Convert Devanagari Hindi text into a readable Romanized (Hinglish) approximation."""
    if not text:
        return ""

    out: list[str] = []
    n = len(text)
    i = 0

    while i < n:
        ch = text[i]

        # Handle consonant + nukta combinations (e.g., ज़, फ़, क़) as a single base consonant.
        if i + 1 < n and text[i + 1] == _NUKTA and (ch + _NUKTA) in _CONSONANTS:
            cons = _CONSONANTS[ch + _NUKTA]
            i += 2
        elif ch in _CONSONANTS:
            cons = _CONSONANTS[ch]
            i += 1
        elif ch in _VOWELS:
            out.append(_VOWELS[ch])
            i += 1
            continue
        elif ch in _SIGNS:
            out.append(_SIGNS[ch])
            i += 1
            continue
        elif ch in _DIGITS:
            out.append(_DIGITS[ch])
            i += 1
            continue
        else:
            out.append(ch)
            i += 1
            continue

        # A consonant was matched; inspect the following modifier if any.
        next_ch = text[i] if i < n else ""
        if next_ch == _VIRAMA:
            out.append(cons)
            i += 1
        elif next_ch in _MATRAS:
            out.append(cons + _MATRAS[next_ch])
            i += 1
        else:
            # Implicit schwa: drop it at the end of a word (unless single-consonant word).
            is_word_end = i >= n or (text[i] not in _CONSONANTS and text[i] not in _VOWELS and text[i] not in _MATRAS and text[i] not in _SIGNS)
            has_prev_letter = bool(out) and out[-1][-1].isalpha()
            if is_word_end and has_prev_letter:
                out.append(cons)
            else:
                out.append(cons + "a")

    return "".join(out)


def ensure_model_downloaded(model_dir: Path = DEFAULT_MODEL_DIR) -> Path:
    """Ensure the en->hi CTranslate2 model and SentencePiece files exist locally."""
    sp_path = model_dir / "sentencepiece.model"
    ct2_bin = model_dir / "model" / "model.bin"
    if sp_path.exists() and ct2_bin.exists():
        return model_dir

    model_dir.parent.mkdir(parents=True, exist_ok=True)
    archive_path = model_dir.parent / "en_hi.argosmodel"
    logger.info("Downloading English-to-Hindi model from %s", MODEL_URL)

    with requests.get(MODEL_URL, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(archive_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)

    with zipfile.ZipFile(archive_path) as zf:
        wanted = [
            name for name in zf.namelist()
            if name.startswith("en_hi/model/")
            or name in ("en_hi/sentencepiece.model", "en_hi/metadata.json", "en_hi/README.md")
        ]
        zf.extractall(model_dir.parent, members=wanted)

    archive_path.unlink(missing_ok=True)
    return model_dir


class HindiTranslator:
    """Thread-safe offline English-to-Hindi translator."""

    def __init__(self, model_dir: Optional[Path] = None, auto_download: bool = True) -> None:
        self.model_dir = Path(model_dir) if model_dir else DEFAULT_MODEL_DIR
        self._auto_download = auto_download
        self._lock = threading.Lock()
        self._sp: Optional[spm.SentencePieceProcessor] = None
        self._translator: Optional[ctranslate2.Translator] = None

    @property
    def is_loaded(self) -> bool:
        """Return whether the model and tokenizer are loaded in memory."""
        return self._sp is not None and self._translator is not None

    def load(self) -> None:
        """Load SentencePiece and CTranslate2 translator into memory (idempotent)."""
        if self.is_loaded:
            return
        with self._lock:
            if self.is_loaded:
                return
            if self._auto_download:
                ensure_model_downloaded(self.model_dir)

            sp_path = self.model_dir / "sentencepiece.model"
            ct2_dir = self.model_dir / "model"
            if not sp_path.exists() or not (ct2_dir / "model.bin").exists():
                raise FileNotFoundError(
                    f"English-to-Hindi model files not found under {self.model_dir}"
                )

            self._sp = spm.SentencePieceProcessor(model_file=str(sp_path))
            self._translator = ctranslate2.Translator(
                str(ct2_dir),
                device="cpu",
                inter_threads=2,
                intra_threads=4,
            )

    def translate(self, text: str) -> TranslationResult:
        """Translate English text into Hindi while preserving line breaks."""
        start = time.perf_counter()
        if not text or not text.strip():
            return TranslationResult(source=text, hindi="", romanized="", duration_ms=0.0)

        self.load()
        assert self._sp is not None and self._translator is not None

        lines = text.splitlines()
        line_sentences: list[list[str]] = [split_sentences(line) for line in lines]
        flat_sentences = [sent for sents in line_sentences for sent in sents]

        if not flat_sentences:
            return TranslationResult(source=text, hindi="", romanized="", duration_ms=0.0)

        tokenized = [self._sp.encode(sent, out_type=str) for sent in flat_sentences]
        results = self._translator.translate_batch(tokenized, beam_size=4)
        decoded = [self._sp.decode(res.hypotheses[0]).strip() for res in results]

        idx = 0
        translated_lines: list[str] = []
        for sents in line_sentences:
            if not sents:
                translated_lines.append("")
                continue
            count = len(sents)
            translated_lines.append(" ".join(decoded[idx : idx + count]))
            idx += count

        hindi_text = "\n".join(translated_lines)
        romanized = "\n".join(devanagari_to_roman(line) for line in translated_lines)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

        return TranslationResult(
            source=text,
            hindi=hindi_text,
            romanized=romanized,
            duration_ms=elapsed_ms,
        )
