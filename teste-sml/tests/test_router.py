"""Testes do roteador (F4.1) — decisão accept/escalate sobre os três sinais."""

import json
import math
from pathlib import Path

from src import router as R

ROOT = Path(__file__).resolve().parents[1]
OCR_SCHEMA = json.loads((ROOT / "schemas" / "ocr_record.schema.json").read_text())


def _valid():
    return {"transcription": "RECIBO X TOTAL 1", "doc_type": "receipt", "merchant": "X", "date": "2026-01-01", "total": 1.0}


def test_accept_when_all_signals_pass():
    d = R.route(_valid(), schema=OCR_SCHEMA, confidence=0.9, tau=0.5,
                quality=0.8, min_quality=0.5)
    assert d["decision"] == R.ACCEPT
    assert d["schema_ok"] and d["conf_ok"] and d["quality_ok"]


def test_escalate_on_invalid_schema():
    d = R.route({"merchant": "X"}, schema=OCR_SCHEMA, confidence=0.9, tau=0.5)
    assert d["decision"] == R.ESCALATE
    assert d["schema_ok"] is False


def test_escalate_on_low_confidence():
    d = R.route(_valid(), schema=OCR_SCHEMA, confidence=0.2, tau=0.5)
    assert d["decision"] == R.ESCALATE
    assert d["conf_ok"] is False


def test_escalate_on_low_quality():
    d = R.route(_valid(), schema=OCR_SCHEMA, confidence=0.9, tau=0.5,
                quality=0.1, min_quality=0.5)
    assert d["decision"] == R.ESCALATE
    assert d["quality_ok"] is False


def test_quality_fn_used_when_quality_absent():
    d = R.route(_valid(), schema=OCR_SCHEMA, confidence=1.0, tau=0.5,
                quality_fn=lambda o: 0.9, min_quality=0.5)
    assert d["quality"] == 0.9 and d["decision"] == R.ACCEPT


def test_quality_fn_exception_is_zero():
    def boom(_):
        raise ValueError("x")
    d = R.route(_valid(), schema=OCR_SCHEMA, confidence=1.0, quality_fn=boom,
                min_quality=0.5)
    assert d["quality"] == 0.0 and d["decision"] == R.ESCALATE


def test_no_schema_skips_gate():
    d = R.route({"anything": 1}, schema=None, confidence=1.0, tau=0.5)
    assert d["schema_ok"] is True and d["decision"] == R.ACCEPT


def test_mean_token_confidence():
    # logprobs de prob ~1.0 -> confiança ~1.0
    assert R.mean_token_confidence([0.0, 0.0]) == 1.0
    assert R.mean_token_confidence([]) == 0.0
    # logprob ln(0.5) -> 0.5
    assert math.isclose(R.mean_token_confidence([math.log(0.5)]), 0.5)
