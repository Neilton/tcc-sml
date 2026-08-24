from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .evaluate import evaluate_batch


GROUP_ORDER = ["one_item", "two_to_three_items", "four_or_more_items"]


def complexity_group(row: Mapping[str, Any]) -> str:
    """Assign a pre-defined receipt-complexity group from gold item count."""
    if "provenance" in row and "gold" in row["provenance"]:
        item_count = len(row["provenance"]["gold"]["items"])
    else:
        item_count = len(row["output"]["items"])
    if item_count == 1:
        return "one_item"
    if item_count <= 3:
        return "two_to_three_items"
    if item_count >= 4:
        return "four_or_more_items"
    raise ValueError("CORD target must contain at least one item")


def evaluate_by_complexity(predictions: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Evaluate a prediction batch separately for fixed gold-complexity groups."""
    grouped: dict[str, list[Mapping[str, Any]]] = {name: [] for name in GROUP_ORDER}
    for row in predictions:
        grouped[complexity_group(row)].append(row)
    return {
        "group_order": list(GROUP_ORDER),
        "groups": {name: evaluate_batch(rows) for name, rows in grouped.items() if rows},
    }
