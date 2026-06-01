#!/usr/bin/env python3
"""F4.1 — Roteador / verificador da cascata (braço D).

Decide, para cada saída do SLM local, **aceitar** (resolver no perímetro, custo
~0) ou **escalar** para o LLM de fronteira barato (DeepSeek v4 flash). A decisão
combina três sinais, como em `claude.md` (seção 3) — inspirados em FrugalGPT,
RouteLLM (entropia) e R2V-Agent (risco):

  1. **schema válido** — a saída adere ao JSON Schema da tarefa? (gate duro)
  2. **confiança ≥ τ** — confiança do modelo (proxy por logprobs) acima do limiar
  3. **qualidade ≥ mínimo** — score de qualidade da tarefa (ex.: score SEO)

Aceita só quando os três passam; caso contrário, escala. O limiar τ é calibrado
no conjunto de validação (varredura na F4.4), nunca no teste.

Funções puras e determinísticas — testadas em `tests/test_router.py`.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Mapping, Sequence

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.metrics import is_schema_adherent  # noqa: E402

ACCEPT = "accept"
ESCALATE = "escalate"


def mean_token_confidence(logprobs: Sequence[float]) -> float:
    """Confiança proxy = média da probabilidade por token (exp do logprob).

    Sequência vazia -> 0.0 (sem evidência de confiança). É o sinal usado pelo
    roteador quando o serving expõe logprobs; sem eles, o chamador passa um
    proxy alternativo (ex.: 1.0 se schema válido) explicitamente.
    """
    lps = list(logprobs)
    if not lps:
        return 0.0
    return sum(math.exp(lp) for lp in lps) / len(lps)


def route(
    output: Any,
    *,
    schema: Mapping[str, Any] | None = None,
    confidence: float = 1.0,
    tau: float = 0.5,
    quality: float | None = None,
    min_quality: float = 0.0,
    quality_fn: Callable[[Any], float] | None = None,
) -> dict[str, Any]:
    """Decide aceitar a saída do SLM ou escalar ao LLM.

    Args:
        output: objeto já parseado (dict) da saída do SLM.
        schema: JSON Schema da tarefa; None desliga o gate de schema.
        confidence: confiança do SLM em [0, 1] (ver `mean_token_confidence`).
        tau: limiar de confiança (varrido na F4.4).
        quality: score de qualidade já calculado; ou use `quality_fn`.
        min_quality: piso de qualidade para aceitar.
        quality_fn: alternativa a `quality` — calcula o score a partir de `output`.

    Returns:
        dict com `decision` (accept|escalate) e os sinais individuais, para
        auditoria e para as figuras de ablação (% escalado vs τ).
    """
    schema_ok = is_schema_adherent(output, schema) if schema is not None else True

    if quality is None and quality_fn is not None:
        try:
            quality = float(quality_fn(output))
        except Exception:  # noqa: BLE001 — saída malformada não derruba o roteador
            quality = 0.0
    quality_ok = True if quality is None else (quality >= min_quality)

    conf_ok = confidence >= tau

    accept = schema_ok and conf_ok and quality_ok
    return {
        "decision": ACCEPT if accept else ESCALATE,
        "schema_ok": schema_ok,
        "conf_ok": conf_ok,
        "quality_ok": quality_ok,
        "confidence": confidence,
        "tau": tau,
        "quality": quality,
    }
