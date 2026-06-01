#!/usr/bin/env python3
"""F5.1 — Testes estatísticos para "sem degradação mensurável".

Três testes, alinhados a `claude.md` (seção 8):
- **TOST** (equivalência) entre a cascata D e o LLM A — confirma a H1;
- **Scheirer-Ray-Hare** (ANOVA não-paramétrica 2 fatores) — efeito arquitetura×tarefa,
  com precedente em Zadenoori et al. (2025);
- **Wilcoxon** (pareado) para latência (distribuições assimétricas).

A SRH não existe no scipy, então é implementada aqui (e validada contra o
Kruskal-Wallis do scipy no caso de 1 fator). Demais testes são wrappers finos
sobre scipy/statsmodels. Testado em `tests/test_stats.py`.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy import stats


def scheirer_ray_hare(
    factor_a: Sequence,
    factor_b: Sequence,
    values: Sequence[float],
) -> dict[str, dict[str, float]]:
    """Scheirer-Ray-Hare: ANOVA não-paramétrica de dois fatores sobre postos.

    Ranqueia todas as N observações juntas e decompõe a soma de quadrados dos
    postos entre os fatores A, B e a interação A×B. Cada H = SS / MS_total, com
    MS_total = N(N+1)/12, comparado a uma qui-quadrado com os df do efeito.

    Retorna, por efeito ('A', 'B', 'AB'), um dict {H, df, p}. Identidade útil:
    com um único nível em B, H('A') == estatística de Kruskal-Wallis (sem
    correção de empate) — usada como teste de sanidade.
    """
    a = np.asarray(factor_a)
    b = np.asarray(factor_b)
    y = np.asarray(values, dtype=float)
    if not (len(a) == len(b) == len(y)):
        raise ValueError("factor_a, factor_b e values devem ter o mesmo tamanho")
    n = len(y)
    if n < 2:
        raise ValueError("são necessárias ao menos 2 observações")

    ranks = stats.rankdata(y)
    grand = ranks.sum()
    correction = grand**2 / n
    ms_total = n * (n + 1) / 12.0

    levels_a = np.unique(a)
    levels_b = np.unique(b)

    def ss_factor(labels, levels) -> float:
        total = 0.0
        for lv in levels:
            r = ranks[labels == lv]
            total += r.sum() ** 2 / len(r)
        return total - correction

    ss_a = ss_factor(a, levels_a)
    ss_b = ss_factor(b, levels_b)

    # SS das células (combinação A×B) para isolar a interação.
    ss_cells = 0.0
    for la in levels_a:
        for lb in levels_b:
            mask = (a == la) & (b == lb)
            cnt = int(mask.sum())
            if cnt:
                ss_cells += ranks[mask].sum() ** 2 / cnt
    ss_cells -= correction
    ss_ab = ss_cells - ss_a - ss_b

    df_a = len(levels_a) - 1
    df_b = len(levels_b) - 1
    df_ab = df_a * df_b

    def effect(ss: float, df: int) -> dict[str, float]:
        h = ss / ms_total
        p = float(stats.chi2.sf(h, df)) if df > 0 else float("nan")
        return {"H": float(h), "df": int(df), "p": p}

    return {"A": effect(ss_a, df_a), "B": effect(ss_b, df_b), "AB": effect(ss_ab, df_ab)}


def tost_paired(
    x: Sequence[float],
    y: Sequence[float],
    low: float,
    upp: float,
) -> dict[str, float]:
    """TOST pareado (equivalência) entre x e y na margem [low, upp] (escala da diferença).

    Equivalência declarada quando p < 0.05. Wrapper sobre statsmodels.
    Retorna {p, equivalent} (p é o maior dos dois testes unilaterais).
    """
    from statsmodels.stats.weightstats import ttost_paired

    p, lower, upper = ttost_paired(np.asarray(x, float), np.asarray(y, float), low, upp)
    return {"p": float(p), "equivalent": bool(p < 0.05)}


def wilcoxon_paired(x: Sequence[float], y: Sequence[float]) -> dict[str, float]:
    """Wilcoxon signed-rank pareado (ex.: latência D vs A). Wrapper sobre scipy."""
    res = stats.wilcoxon(np.asarray(x, float), np.asarray(y, float))
    return {"statistic": float(res.statistic), "p": float(res.pvalue)}
