import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.router import build_features, build_oracle_label, build_router_dataset


def test_build_features_uses_only_prediction_and_image_metadata():
    prediction = {
        "document_id": "doc-1",
        "status": "success",
        "parsed_output": {
            "total": "12.00",
            "items": [
                {"description": "Cafe", "quantity": "2", "amount": "5.00"},
                {"description": "Pao", "quantity": "1", "amount": "2.00"},
            ],
        },
        "image_preprocessing": {
            "after": {"width": 600, "height": 900},
        },
        "raw_output": "abc",
        "generation_seconds": 4.5,
        "provenance": {
            "gold": {"total": {"normalized_value": "999.00"}, "items": []},
        },
    }

    features = build_features(prediction)

    assert features == {
        "status_success": 1.0,
        "parsed_output_present": 1.0,
        "total_present": 1.0,
        "predicted_item_count": 2.0,
        "description_missing_count": 0.0,
        "quantity_missing_count": 0.0,
        "amount_missing_count": 0.0,
        "numeric_consistency_available": 1.0,
        "numeric_consistency_error": 0.0,
        "raw_output_char_count": 3.0,
        "generation_seconds": 4.5,
        "total_char_count": 5.0,
        "description_char_count": 7.0,
        "description_mean_char_count": 3.5,
        "description_max_char_count": 4.0,
        "quantity_char_count": 2.0,
        "amount_char_count": 8.0,
        "image_width": 600.0,
        "image_height": 900.0,
        "image_aspect_ratio": pytest.approx(2 / 3),
    }
    assert "gold" not in features


def test_build_features_marks_missing_and_unparseable_values_without_repairing_them():
    features = build_features({
        "status": "schema_invalid",
        "parsed_output": {
            "total": "26,000",
            "items": [
                {"description": None, "quantity": None, "amount": "26,000"},
            ],
        },
    })

    assert features["status_success"] == 0.0
    assert features["description_missing_count"] == 1.0
    assert features["quantity_missing_count"] == 1.0
    assert features["numeric_consistency_available"] == 0.0
    assert features["numeric_consistency_error"] == 0.0
    assert features["image_width"] == 0.0


@pytest.mark.parametrize(
    ("local_complete", "external_complete", "expected"),
    [
        (False, True, 1),
        (True, True, 0),
        (True, False, 0),
        (False, False, 0),
    ],
)
def test_build_oracle_label_marks_only_useful_escalations(
    local_complete, external_complete, expected,
):
    local = {"document_id": "doc-1", "document_complete": local_complete}
    external = {"document_id": "doc-1", "document_complete": external_complete}

    assert build_oracle_label(local, external) == expected


def test_build_oracle_label_rejects_unpaired_documents():
    with pytest.raises(ValueError, match="document_id divergente"):
        build_oracle_label(
            {"document_id": "doc-1", "document_complete": False},
            {"document_id": "doc-2", "document_complete": True},
        )


def test_build_router_dataset_aligns_documents_and_excludes_gold_from_features():
    local_rows = [{
        "document_id": "doc-1",
        "document_complete": False,
        "status": "success",
        "parsed_output": {"total": "2.00", "items": []},
        "provenance": {"gold": {"secret": "label-only"}},
    }]
    external_rows = [{
        "document_id": "doc-1",
        "document_complete": True,
        "api": {"cost_usd": 0.01},
    }]

    dataset = build_router_dataset(local_rows, external_rows)

    assert dataset[0]["document_id"] == "doc-1"
    assert dataset[0]["local_document_complete"] is False
    assert dataset[0]["external_document_complete"] is True
    assert dataset[0]["external_cost_usd"] == 0.01
    assert dataset[0]["oracle_escalate"] == 1
    assert dataset[0]["features"]["total_present"] == 1.0
    assert "gold" not in dataset[0]["features"]
