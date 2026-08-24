"""Testes da cascata (F4.3) com SLM/LLM simulados — sem rede."""

import json
from pathlib import Path

from src import cascade as C

ROOT = Path(__file__).resolve().parents[1]
OCR_SCHEMA = json.loads((ROOT / "schemas" / "ocr_record.schema.json").read_text())

_VALID = {"transcription": "RECIBO X TOTAL 1", "doc_type": "receipt", "merchant": "X", "date": "2026-01-01", "total": 1.0}


def _slm(output, cost=0.0, lat=10.0):
    return lambda prompt: {"output": output, "cost_usd": cost, "latency_ms": lat}


def _llm(output, cost=0.002, lat=500.0):
    return lambda prompt: {"output": output, "cost_usd": cost, "latency_ms": lat}


def test_accept_keeps_slm_no_escalation():
    r = C.run_cascade(
        "p", schema=OCR_SCHEMA, tau=0.5,
        slm_fn=_slm(json.dumps(_VALID)),
        llm_fn=_llm("should-not-run"),
    )
    assert r["escalated"] is False
    assert r["parsed"] == _VALID
    assert r["cost_usd"] == 0.0          # local, sem custo de LLM
    assert r["latency_ms"] == 10.0        # só o SLM
    assert r["llm"] is None


def test_escalate_on_invalid_slm_output():
    r = C.run_cascade(
        "p", schema=OCR_SCHEMA, tau=0.5,
        slm_fn=_slm("{lixo nao json"),
        llm_fn=_llm(json.dumps(_VALID)),
    )
    assert r["escalated"] is True
    assert r["parsed"] == _VALID          # saída final vem do LLM
    assert r["cost_usd"] == 0.002         # custo do LLM entra só ao escalar
    assert r["latency_ms"] == 510.0       # SLM + LLM


def test_escalate_on_low_quality():
    # schema válido mas qualidade abaixo do mínimo -> escala
    r = C.run_cascade(
        "p", schema=OCR_SCHEMA, tau=0.5, min_quality=0.9,
        quality_fn=lambda o: 0.1,
        slm_fn=_slm(json.dumps(_VALID)),
        llm_fn=_llm(json.dumps(_VALID)),
    )
    assert r["escalated"] is True


def test_confidence_fn_can_force_escalation():
    r = C.run_cascade(
        "p", schema=OCR_SCHEMA, tau=0.8,
        confidence_fn=lambda res: 0.3,    # abaixo de tau
        slm_fn=_slm(json.dumps(_VALID)),
        llm_fn=_llm(json.dumps(_VALID)),
    )
    assert r["escalated"] is True
    assert r["decision"]["conf_ok"] is False
