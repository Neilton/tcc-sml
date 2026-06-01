"""Testes dos helpers estatísticos (F5.1).

Verificação independente da Scheirer-Ray-Hare: com um único nível no fator B,
H('A') deve igualar a estatística de Kruskal-Wallis do scipy (sem empates).
"""

import numpy as np
import pytest
from scipy import stats as scistats

from src import stats as S


def test_srh_single_factor_matches_kruskal():
    # 3 grupos no fator A, valores distintos (sem empates), B com 1 nível.
    a = [0, 0, 0, 1, 1, 1, 2, 2, 2]
    b = [0] * 9
    y = [1.0, 2.0, 3.0, 7.0, 8.0, 9.0, 4.0, 5.0, 6.5]
    res = S.scheirer_ray_hare(a, b, y)
    kw = scistats.kruskal([1.0, 2.0, 3.0], [7.0, 8.0, 9.0], [4.0, 5.0, 6.5])
    assert res["A"]["H"] == pytest.approx(kw.statistic, rel=1e-9)
    assert res["A"]["df"] == 2
    assert 0.0 <= res["A"]["p"] <= 1.0


def test_srh_decomposition_and_shape():
    a = [0, 0, 1, 1, 0, 0, 1, 1]
    b = [0, 0, 0, 0, 1, 1, 1, 1]
    y = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    res = S.scheirer_ray_hare(a, b, y)
    for eff in ("A", "B", "AB"):
        assert res[eff]["H"] >= 0
        assert 0.0 <= res[eff]["p"] <= 1.0
    assert res["AB"]["df"] == 1  # (2-1)*(2-1)


def test_srh_length_mismatch_raises():
    with pytest.raises(ValueError):
        S.scheirer_ray_hare([0, 1], [0], [1.0, 2.0])


def test_tost_paired_equivalent():
    rng = np.random.default_rng(0)
    base = rng.normal(10, 0.1, 30)
    x = base
    y = base + rng.normal(0, 0.01, 30)  # praticamente idênticos
    r = S.tost_paired(x, y, -0.5, 0.5)
    assert r["equivalent"] is True
    assert 0.0 <= r["p"] <= 1.0


def test_wilcoxon_paired_runs():
    x = [120.0, 130.0, 110.0, 140.0, 125.0]
    y = [520.0, 510.0, 530.0, 540.0, 500.0]
    r = S.wilcoxon_paired(x, y)
    assert 0.0 <= r["p"] <= 1.0
