from pathlib import Path

import pytest

from cord_pilot.clinocr_validation import (
    evaluate_clinocr_text,
    load_clinocr_documents,
    normalize_ocr_text,
    ocr_exact_match,
)


def test_normalize_ocr_text_only_normalizes_line_endings_and_edges() -> None:
    assert normalize_ocr_text("  A  \r\nB  ") == "A\nB"
    assert ocr_exact_match("A\r\nB", "A\nB") is True
    assert ocr_exact_match("a", "A") is False


def test_evaluate_clinocr_text_reports_exact_and_word_accuracy() -> None:
    rows = [
        {"document_id": "a", "status": "success", "parsed_output": {"text": "A B"}, "provenance": {"gold_text": "A B", "subset": "normal"}},
        {"document_id": "b", "status": "success", "parsed_output": {"text": "A"}, "provenance": {"gold_text": "A B", "subset": "poor"}},
    ]
    result = evaluate_clinocr_text(rows)
    assert result["n_documents"] == 2
    assert result["text_exact_match"] == {"correct": 1, "rate": 0.5}
    assert result["per_subset"]["poor"]["word_accuracy"] == 0.5


@pytest.mark.skipif(
    not (Path(__file__).parents[3] / "data/raw/clinocr_bench/huggingface").is_dir(),
    reason="ClinOCR-Bench ainda não foi baixado neste checkout",
)
def test_downloaded_clinocr_bench_has_expected_external_test_inventory() -> None:
    raw_root = Path(__file__).parents[3] / "data/raw"
    documents, inventory = load_clinocr_documents(raw_root, split="test")
    assert len(documents) == 328
    assert inventory["selected_records"] == 328
    assert {row["provenance"]["subset"] for row in documents} == {
        "normal", "handwriting", "poor", "rotated", "tables", "mixed",
    }
    assert all(row["provenance"]["gold_text"] for row in documents)
