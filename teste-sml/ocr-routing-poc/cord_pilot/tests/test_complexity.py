import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.complexity import complexity_group, evaluate_by_complexity


def _row(document_id, item_count, complete=True):
    items = [
        {
            "description": f"Item {index}",
            "quantity": "1",
            "amount": {"normalized_value": f"{index + 1},00", "applicable": True},
        }
        for index in range(item_count)
    ]
    gold = {"total": {"normalized_value": "10,00", "applicable": True}, "items": items}
    parsed = {
        "total": "10,00",
        "items": [
            {"description": item["description"], "quantity": item["quantity"], "amount": item["amount"]["normalized_value"]}
            for item in items
        ],
    }
    if not complete:
        parsed["items"][0]["description"] = "wrong"
    return {
        "document_id": document_id,
        "status": "success",
        "parsed_output": parsed,
        "generation_seconds": 1.0,
        "provenance": {"gold": gold},
    }


def test_complexity_group_uses_item_count_boundaries():
    assert complexity_group(_row("one", 1)) == "one_item"
    assert complexity_group(_row("two", 2)) == "two_to_three_items"
    assert complexity_group(_row("three", 3)) == "two_to_three_items"
    assert complexity_group(_row("four", 4)) == "four_or_more_items"


def test_complexity_group_accepts_sft_output_schema():
    assert complexity_group({"output": {"items": [{"description": "Item"}]}}) == "one_item"


def test_evaluate_by_complexity_reports_group_counts_and_metrics():
    result = evaluate_by_complexity([_row("one", 1), _row("two", 2), _row("four", 4, complete=False)])

    assert result["groups"]["one_item"]["n_documents"] == 1
    assert result["groups"]["two_to_three_items"]["document_complete"] == {"correct": 1, "denominator": 1, "rate": 1.0}
    assert result["groups"]["four_or_more_items"]["document_complete"] == {"correct": 0, "denominator": 1, "rate": 0.0}
    assert result["group_order"] == ["one_item", "two_to_three_items", "four_or_more_items"]
