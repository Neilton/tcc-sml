import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.evaluate import evaluate_batch


def test_evaluate_batch_uses_applicable_denominators_and_failures():
    gold = {
        "total": {"normalized_value": "8.00", "applicable": True},
        "items": [{"description": "Cafe", "quantity": None, "amount": {"normalized_value": "8.00", "applicable": True}}],
    }
    predictions = [
        {"document_id": "a", "status": "success", "parsed_output": {"total": "8.00", "items": [{"description": "Cafe", "quantity": "1", "amount": "8.00"}]}, "generation_seconds": 2.0, "provenance": {"gold": gold}},
        {"document_id": "b", "status": "invalid_json", "parsed_output": None, "generation_seconds": 4.0, "provenance": {"gold": gold}},
    ]

    result = evaluate_batch(predictions)

    assert result["n_documents"] == 2
    assert result["total_string_em"] == {"correct": 1, "applicable": 2, "rate": 0.5}
    assert result["item_description_em"] == {"correct": 1, "applicable": 2, "rate": 0.5}
    assert result["item_quantity_em"]["applicable"] == 0
    assert result["document_complete"] == {"correct": 1, "denominator": 2, "rate": 0.5}
    assert result["failure"] == {"count": 1, "denominator": 2, "rate": 0.5}
    assert result["generation_latency_seconds"] == {"median": 3.0, "min": 2.0, "max": 4.0}
