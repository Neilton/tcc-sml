import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.sft import (  # noqa: E402
    build_sft_example,
    cord_target_from_gold,
    split_training_rows,
)


def _row(document_id: str, split: str = "train", *, eligible: bool = True) -> dict:
    return {
        "document_id": document_id,
        "original_split": split,
        "eligible": eligible,
        "image_sha256": f"{document_id}-sha",
        "normalized_gold": {
            "total": {"raw_value": "12.50"},
            "items": [
                {
                    "description": "Cafe",
                    "quantity": "2",
                    "amount": {"raw_value": "6.25"},
                },
                {
                    "description": "Pao",
                    "quantity": None,
                    "amount": {"raw_value": None},
                },
            ],
        },
    }


def test_cord_target_preserves_raw_values_and_nulls():
    assert cord_target_from_gold(_row("doc") ["normalized_gold"]) == {
        "total": "12.50",
        "items": [
            {"description": "Cafe", "quantity": "2", "amount": "6.25"},
            {"description": "Pao", "quantity": None, "amount": None},
        ],
    }


def test_split_training_rows_is_deterministic_and_keeps_official_splits_closed():
    rows = [
        _row("train-1"),
        _row("train-2"),
        _row("train-3"),
        _row("excluded", eligible=False),
        _row("validation-1", split="validation"),
        _row("test-1", split="test"),
    ]

    first = split_training_rows(rows, seed=7, validation_fraction=0.34)
    second = split_training_rows(rows, seed=7, validation_fraction=0.34)

    assert first == second
    assert {row["document_id"] for row in first[0] + first[1]} == {
        "train-1",
        "train-2",
        "train-3",
    }
    assert all(row["original_split"] == "train" for row in first[0] + first[1])
    assert first[0] and first[1]


def test_build_sft_example_uses_task_prompt_and_relative_image():
    row = _row("cord-v1:train:1:abc")
    example = build_sft_example(row, Path("images/cord-v1-train-1.png"), "PROMPT")

    assert example["task"] == "cord_total_items"
    assert example["input"] == {"image": "images/cord-v1-train-1.png"}
    assert example["output"] == cord_target_from_gold(row["normalized_gold"])
    assert example["messages"][0]["content"][1] == {"type": "text", "text": "PROMPT"}
    assert json.loads(example["messages"][1]["content"][0]["text"]) == example["output"]
    assert example["provenance"]["document_id"] == row["document_id"]
