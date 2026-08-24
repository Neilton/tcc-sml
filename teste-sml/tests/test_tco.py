"""Testes do modelo de TCO / break-even (F5.2)."""

import pytest

from src import tco


def test_cost_functions():
    assert tco.cost_api(1000, 0.002) == pytest.approx(2.0)
    assert tco.cost_local(1000, 50.0, 0.0005) == pytest.approx(50.5)


def test_amortize_capex():
    assert tco.amortize_capex(3600.0, 36) == pytest.approx(100.0)
    with pytest.raises(ValueError):
        tco.amortize_capex(100.0, 0)


def test_breakeven_volume():
    # C_fixo=100, c_api=0.002, c_var=0.0005 -> V* = 100/0.0015
    v = tco.breakeven_volume(100.0, 0.002, 0.0005)
    assert v == pytest.approx(100.0 / 0.0015)
    # no break-even útil quando a variável local >= API
    assert tco.breakeven_volume(100.0, 0.001, 0.001) is None
    # sem custo fixo: local já é mais barato em qualquer volume
    assert tco.breakeven_volume(0.0, 0.002, 0.0005) == 0.0


def test_cheaper_at():
    kw = dict(c_fixo=100.0, c_api=0.002, c_var=0.0005)
    v_star = tco.breakeven_volume(**kw)
    assert tco.cheaper_at(v_star * 2, **kw) == "local"
    assert tco.cheaper_at(v_star / 2, **kw) == "api"
    assert tco.cheaper_at(v_star, **kw) == "tie"
