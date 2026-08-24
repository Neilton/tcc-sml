from __future__ import annotations

from cord_pilot.external_validation import (
    choose_external_ids,
    normalize_total,
    total_exact_match,
)


def test_normalize_total_accepts_portuguese_and_english_separators() -> None:
    assert normalize_total("€ 1.234,56") == normalize_total("1234.56")
    assert normalize_total("12,20") == normalize_total("12.20")


def test_total_exact_match_rejects_different_amounts_and_invalid_values() -> None:
    assert total_exact_match("Total: 12,20", "12.20") is True
    assert total_exact_match("12,21", "12.20") is False
    assert total_exact_match("não identificado", "12.20") is False


def test_choose_external_ids_is_deterministic_and_without_duplicates() -> None:
    keys = ["doc-c", "doc-a", "doc-b", "doc-d"]
    first = choose_external_ids(keys, size=3, seed=42)
    second = choose_external_ids(keys, size=3, seed=42)
    assert first == second
    assert len(first) == len(set(first)) == 3
    assert set(first) <= set(keys)
