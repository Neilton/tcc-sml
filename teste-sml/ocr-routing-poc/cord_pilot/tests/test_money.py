import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.money import normalize_cord_money


def test_cord_money_normalizes_documented_separator_patterns():
    expected = {
        "45,500": None,
        "23.000": None,
        "Rp 39.600": None,
        "100,000.00": "100000.00",
        "118.000,00": "118000.00",
        "8.50": "8.50",
    }
    for raw, numeric in expected.items():
        result = normalize_cord_money(raw)
        assert result.normalized_value == raw
        assert result.numeric_value == numeric
        assert result.numeric_applicable is (numeric is not None)


def test_cord_money_preserves_raw_and_rejects_missing_or_anomalous_values():
    missing = normalize_cord_money(None)
    assert missing.raw_value is None
    assert missing.applicable is False
    assert missing.normalization_error == "missing"

    anomalous = normalize_cord_money("TOTAL ???")
    assert anomalous.raw_value == "TOTAL ???"
    assert anomalous.normalized_value == "TOTAL ???"
    assert anomalous.numeric_applicable is False
    assert anomalous.normalization_error == "invalid_characters"
