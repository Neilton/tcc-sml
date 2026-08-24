#!/usr/bin/env python3
"""F5.2 — Modelagem de TCO e ponto de break-even (Cap. 3, Eq. 2–4).

Compara o custo de operar via API de fronteira vs. localmente (SLM no perímetro):

    C_API(V)   = V · c_api                      (linear no volume)
    C_local(V) = C_fixo + V · c_var             (CapEx amortizado + energia/consulta)
    V*         = C_fixo / (c_api − c_var)        (break-even em consultas/mês)

Acima de V* consultas/mês, o local sai mais barato. Tudo em USD. Funções puras,
testadas em `tests/test_tco.py`. Os números entram só na F5, a partir de medições
reais (custo de API observado, energia/amortização medidas) — aqui é só o modelo.
"""

from __future__ import annotations


def cost_api(volume: float, c_api: float) -> float:
    """Custo total na nuvem para `volume` consultas, a `c_api` USD/consulta."""
    return volume * c_api


def cost_local(volume: float, c_fixo: float, c_var: float) -> float:
    """Custo local: fixo (amortização + setup) + variável (energia/consulta)."""
    return c_fixo + volume * c_var


def amortize_capex(capex_usd: float, lifetime_months: int) -> float:
    """CapEx (ex.: GPU) amortizado por mês. Compõe o C_fixo mensal."""
    if lifetime_months <= 0:
        raise ValueError("lifetime_months deve ser > 0")
    return capex_usd / lifetime_months


def breakeven_volume(c_fixo: float, c_api: float, c_var: float) -> float | None:
    """Volume mensal V* em que o local iguala a API.

    Retorna None quando não há break-even no sentido útil:
    - `c_api <= c_var`: o local nunca fica mais barato (variável local ≥ API);
    - `c_fixo <= 0`: sem custo fixo, o local já é mais barato em qualquer volume.
    """
    if c_fixo <= 0:
        return 0.0 if c_api > c_var else None
    if c_api <= c_var:
        return None
    return c_fixo / (c_api - c_var)


def cheaper_at(volume: float, *, c_fixo: float, c_api: float, c_var: float) -> str:
    """Quem é mais barato no volume dado: 'local', 'api' ou 'tie'."""
    delta = cost_local(volume, c_fixo, c_var) - cost_api(volume, c_api)
    if abs(delta) < 1e-9:
        return "tie"
    return "local" if delta < 0 else "api"
