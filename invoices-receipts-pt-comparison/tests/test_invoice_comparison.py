import json
from pathlib import Path

import pytest

from invoice_comparison import (
    build_prediction_record,
    build_manifest,
    company_token_f1,
    compare_arms,
    evaluate_predictions,
    normalize_company,
    normalize_date,
    normalize_total,
    parse_output,
    validate_checkpoint,
)


def test_build_manifest_pairs_images_and_annotations_without_dropping_missing_gold(tmp_path: Path):
    images = tmp_path / "1_Images"
    annotations = tmp_path / "2_Annotations_Json"
    images.mkdir()
    annotations.mkdir()
    (images / "a.jpg").write_bytes(b"image-a")
    (images / "b.jpg").write_bytes(b"image-b")
    (annotations / "a.txt").write_text(
        json.dumps({"company": "Loja A", "date": "2026-08-23", "total": "12,30"}),
        encoding="utf-8",
    )
    (annotations / "b.txt").write_text(
        json.dumps({"company": "", "date": "", "total": ""}),
        encoding="utf-8",
    )

    rows = build_manifest(tmp_path, expected_count=2)

    assert [row["stem"] for row in rows] == ["a", "b"]
    assert rows[1]["gold"] == {"company": "", "date": "", "total": ""}
    assert rows[0]["image_sha256"] != rows[1]["image_sha256"]


def test_build_manifest_rejects_unpaired_files(tmp_path: Path):
    (tmp_path / "1_Images").mkdir()
    (tmp_path / "2_Annotations_Json").mkdir()
    (tmp_path / "1_Images" / "a.jpg").write_bytes(b"a")

    with pytest.raises(ValueError, match="pareamento"):
        build_manifest(tmp_path, expected_count=1)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("53,50", "53.50"), ("2.40", "2.40"), ("1.234,56", "1234.56"), ("", "")],
)
def test_normalize_total_handles_portuguese_decimal_formats(raw: str, expected: str):
    assert normalize_total(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2019-03-29", "2019-03-29"),
        ("29/03/2019", "2019-03-29"),
        ("29-03-2019", "2019-03-29"),
        ("31-10-19", "2019-10-31"),
        ("29.01.19", "2019-01-29"),
        ("06 abr 2018", "2018-04-06"),
        ("2020-11-1810", ""),
        ("", ""),
    ],
)
def test_normalize_date_is_deterministic(raw: str, expected: str):
    assert normalize_date(raw) == expected


def test_normalize_company_removes_only_formatting_variation():
    assert normalize_company("  Farmácia São João, S.A. ") == "farmacia sao joao s a"


def test_company_token_f1_credits_partial_name_overlap_without_changing_exact_match():
    assert company_token_f1("Maria da Glória Cabeleireiros Lda.", "Maria da Glória Cab.") == pytest.approx(2 / 3)


def test_parse_output_accepts_json_wrappers_but_does_not_repair_values():
    schema = {
        "type": "object",
        "required": ["company", "date", "total"],
        "additionalProperties": False,
        "properties": {name: {"type": "string"} for name in ("company", "date", "total")},
    }
    parsed, status, _, output_format = parse_output(
        '```json\n{"company":"Loja","date":"","total":"10,00"}\n```', schema
    )

    assert status == "success"
    assert output_format == "markdown_json_fence"
    assert parsed["date"] == ""
    parsed, status, error, _ = parse_output("resultado: {company: Loja}", schema)
    assert parsed is None
    assert status == "invalid_json"
    assert error


def _prediction(document_id: str, arm: str, gold: dict, parsed: dict | None, *, status="success"):
    return {
        "document_id": document_id,
        "arm": arm,
        "status": status,
        "gold": gold,
        "parsed_output": parsed,
        "generation_seconds": 1.0,
        "api": {"cost_usd": 0.01, "tokens": {"in": 10, "out": 5}},
    }


def test_evaluate_predictions_keeps_missing_gold_non_applicable_and_audits_prediction():
    predictions = [
        _prediction(
            "a",
            "QF",
            {"company": "", "date": "2019-03-29", "total": "53,50"},
            {"company": "Drogaria", "date": "2019-03-29", "total": "53.50"},
        )
    ]

    metrics = evaluate_predictions(predictions)

    assert metrics["fields"]["company"]["applicable"] == 0
    assert metrics["fields"]["company"]["predicted_when_gold_unannotated"] == 1
    assert metrics["document_complete"]["correct"] == 1


def test_evaluate_predictions_separates_missing_from_unnormalizable_gold():
    predictions = [
        _prediction(
            "bad-gold",
            "QF",
            {"company": "Loja", "date": "2020-11-1810", "total": "10,00"},
            {"company": "Loja", "date": "2020-11-18", "total": "10.00"},
        ),
        _prediction(
            "missing-gold",
            "QF",
            {"company": "Loja", "date": "", "total": "10,00"},
            {"company": "Loja", "date": "2020-11-18", "total": "10.00"},
        ),
    ]

    metrics = evaluate_predictions(predictions)

    assert metrics["fields"]["date"]["applicable"] == 0
    assert metrics["fields"]["date"]["gold_unannotated"] == 1
    assert metrics["fields"]["date"]["gold_unnormalizable"] == 1
    assert metrics["fields"]["date"]["predicted_when_gold_unannotated"] == 1


def test_compare_arms_builds_four_way_contingency():
    gold = {"company": "A", "date": "2020-01-01", "total": "1,00"}
    right = {"company": "A", "date": "2020-01-01", "total": "1.00"}
    wrong = {"company": "B", "date": "2020-01-01", "total": "1.00"}
    local = [
        _prediction("both", "QF", gold, right),
        _prediction("local", "QF", gold, right),
        _prediction("external", "QF", gold, wrong),
        _prediction("neither", "QF", gold, wrong),
    ]
    external = [
        _prediction("both", "L", gold, right),
        _prediction("local", "L", gold, wrong),
        _prediction("external", "L", gold, right),
        _prediction("neither", "L", gold, wrong),
    ]

    comparison = compare_arms(local, external, bootstrap_iterations=100, seed=7)

    assert comparison["n_documents"] == 4
    assert comparison["contingency"] == {
        "both_correct": 1,
        "local_only_correct": 1,
        "external_only_correct": 1,
        "both_incorrect": 1,
    }
    assert comparison["candidate_minus_external"]["difference"] == 0.0


def test_build_prediction_record_preserves_raw_values_without_repair():
    schema = {
        "type": "object",
        "required": ["company", "date", "total"],
        "additionalProperties": False,
        "properties": {name: {"type": "string"} for name in ("company", "date", "total")},
    }
    document = {
        "document_id": "doc-1",
        "stem": "doc-1",
        "image_sha256": "abc",
        "annotation_sha256": "def",
        "gold": {"company": "Loja", "date": "", "total": "1,00"},
    }

    row = build_prediction_record(
        document=document,
        arm="QF",
        raw_output='{"company":"Loja","date":"","total":"1,0"}',
        schema=schema,
        generation_seconds=1.25,
        api=None,
    )

    assert row["status"] == "success"
    assert row["parsed_output"]["total"] == "1,0"
    assert row["gold"]["date"] == ""
    assert "image_path" not in row


def test_validate_checkpoint_rejects_incompatible_or_duplicate_resume():
    expected = {
        "arm": "QF",
        "model": "baidu/Qianfan-OCR",
        "manifest_sha256": "manifest",
        "prompt_sha256": "prompt",
        "schema_sha256": "schema",
    }
    compatible = {
        **expected,
        "predictions": [{"document_id": "a"}],
    }
    assert validate_checkpoint(compatible, expected) == compatible["predictions"]

    with pytest.raises(ValueError, match="incompatível"):
        validate_checkpoint({**compatible, "model": "other"}, expected)
    with pytest.raises(ValueError, match="duplicado"):
        validate_checkpoint(
            {**compatible, "predictions": [{"document_id": "a"}, {"document_id": "a"}]},
            expected,
        )


def test_validate_checkpoint_retries_only_execution_errors():
    expected = {
        "arm": "L",
        "model": "google/gemini-3.7-flash",
        "manifest_sha256": "manifest",
        "prompt_sha256": "prompt",
        "schema_sha256": "schema",
    }
    checkpoint = {
        **expected,
        "predictions": [
            {"document_id": "success", "status": "success"},
            {"document_id": "model-invalid", "status": "invalid_json"},
            {"document_id": "infra-failure", "status": "execution_error"},
        ],
    }

    resumed = validate_checkpoint(checkpoint, expected)

    assert [row["document_id"] for row in resumed] == ["success", "model-invalid"]
