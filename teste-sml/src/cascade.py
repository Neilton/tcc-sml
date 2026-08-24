#!/usr/bin/env python3
"""F4.3 — Cascata SLM → roteador → LLM (braço D, o coração da tese).

Pipeline completo de uma consulta:

    entrada → [SLM local (C) + decodificação restrita] → parse →
              [ROTEADOR] → aceita (saída do SLM)  |  escala (DeepSeek v4 flash)

Mede o que a H1 precisa: qualidade, **% escalado**, custo agregado (0 quando
aceito localmente; custo do LLM só nas consultas escaladas) e latência. A
decodificação restrita (Outlines/XGrammar) é plugada via `slm_fn` na F4.2; aqui
o pipeline é agnóstico à implementação do SLM/LLM (injeção de dependência), o
que mantém tudo testável sem rede.

Testado em `tests/test_cascade.py` com SLM/LLM simulados.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable, Mapping

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.router import route  # noqa: E402


def _try_parse(text: str) -> Any | None:
    """Parseia JSON da saída do SLM; None se inválido (conta como schema-falho)."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def default_slm_fn(schema: Mapping[str, Any] | None = None) -> Callable[[str], dict]:
    """Fábrica do gerador local (braço C/D). Liga `slm_local.generate`."""
    from src import slm_local

    def _fn(prompt: str) -> dict:
        return slm_local.generate(prompt, json_schema=schema)

    return _fn


def default_llm_fn(schema: Mapping[str, Any] | None = None) -> Callable[[str], dict]:
    """Fábrica do escalonamento. Liga `llm_api.generate` no topo da cascata."""
    from src import llm_api

    def _fn(prompt: str) -> dict:
        return llm_api.generate(prompt, role=llm_api.Roles.CASCADE, json_schema=schema)

    return _fn


def run_cascade(
    prompt: str,
    *,
    schema: Mapping[str, Any] | None = None,
    tau: float = 0.5,
    min_quality: float = 0.0,
    quality_fn: Callable[[Any], float] | None = None,
    confidence_fn: Callable[[dict], float] | None = None,
    slm_fn: Callable[[str], dict] | None = None,
    llm_fn: Callable[[str], dict] | None = None,
) -> dict[str, Any]:
    """Roda uma consulta pela cascata e retorna saída + instrumentação.

    `slm_fn`/`llm_fn` recebem o prompt e retornam o dict no formato de
    `slm_local.generate`/`llm_api.generate`. Se omitidos, usam os clientes reais.
    """
    slm_fn = slm_fn or default_slm_fn(schema)
    llm_fn = llm_fn or default_llm_fn(schema)

    r_slm = slm_fn(prompt)
    obj = _try_parse(r_slm.get("output", ""))

    # Confiança: proxy explícito via confidence_fn, ou 1.0 se parseou (o gate de
    # schema/qualidade faz o trabalho pesado quando não há logprobs). A varredura
    # de τ com logprobs reais é a ablação da F4.4.
    confidence = confidence_fn(r_slm) if confidence_fn else (1.0 if obj is not None else 0.0)
    quality = None
    if obj is not None and quality_fn is not None:
        try:
            quality = float(quality_fn(obj))
        except Exception:  # noqa: BLE001
            quality = 0.0

    decision = route(
        obj if obj is not None else {},
        schema=schema,
        confidence=confidence,
        tau=tau,
        quality=quality,
        min_quality=min_quality,
    )
    escalated = decision["decision"] != "accept"

    r_llm = llm_fn(prompt) if escalated else None
    chosen = r_llm if escalated else r_slm
    final_obj = _try_parse(chosen.get("output", "")) if escalated else obj

    slm_cost = float(r_slm.get("cost_usd", 0.0) or 0.0)
    slm_lat = float(r_slm.get("latency_ms", 0.0) or 0.0)
    llm_cost = float(r_llm.get("cost_usd", 0.0) or 0.0) if r_llm else 0.0
    llm_lat = float(r_llm.get("latency_ms", 0.0) or 0.0) if r_llm else 0.0

    return {
        "output": chosen.get("output", ""),
        "parsed": final_obj,
        "escalated": escalated,
        "decision": decision,
        "cost_usd": slm_cost + llm_cost,   # SLM ~0; LLM só quando escala
        "latency_ms": slm_lat + llm_lat,   # roteador + (LLM se escalado)
        "slm": r_slm,
        "llm": r_llm,
    }
