"""Testes do OCR local (F2.B1) — dispatch e normalização, engine mockada."""

import pytest

from src import ocr_local as O


def test_normalize_text():
    raw = "  PADARIA SOL  \n\n  TOTAL 24,90 \n   \n"
    assert O.normalize_text(raw) == "PADARIA SOL\nTOTAL 24,90"
    assert O.normalize_text("") == ""


def test_engine_name_default_and_env(monkeypatch):
    monkeypatch.delenv("OCR_ENGINE", raising=False)
    assert O.engine_name() == O.TESSERACT
    monkeypatch.setenv("OCR_ENGINE", "PADDLE")
    assert O.engine_name() == O.PADDLE


def test_extract_text_dispatches_tesseract(tmp_path, monkeypatch):
    img = tmp_path / "x.png"
    img.write_bytes(b"fake")
    monkeypatch.setattr(O, "_ocr_tesseract", lambda p, lang: "Linha 1\n\n Linha 2 ")
    out = O.extract_text(img, engine="tesseract")
    assert out == "Linha 1\nLinha 2"


def test_extract_text_missing_file():
    with pytest.raises(FileNotFoundError):
        O.extract_text("/nao/existe/img.png")


def test_extract_text_unknown_engine(tmp_path):
    img = tmp_path / "x.png"
    img.write_bytes(b"fake")
    with pytest.raises(ValueError):
        O.extract_text(img, engine="ocrmagic")
