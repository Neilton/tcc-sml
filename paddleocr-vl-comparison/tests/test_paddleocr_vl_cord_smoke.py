from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_paddleocr_vl_cord_smoke import (
    build_prediction,
    extract_pipeline_text,
    extract_receipt_fields,
    load_local_paddleocr_vl,
    predict_with_pipeline,
    sample_source_for_size,
)


def test_load_local_paddleocr_vl_uses_full_v16_pipeline_on_gpu(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    sentinel = object()

    class FakePaddleOCRVL:
        def __new__(cls, **kwargs: object) -> object:
            captured.update(kwargs)
            return sentinel

    monkeypatch.setitem(
        sys.modules,
        "paddleocr",
        SimpleNamespace(PaddleOCRVL=FakePaddleOCRVL),
    )

    assert load_local_paddleocr_vl() is sentinel
    assert captured == {
        "pipeline_version": "v1.6",
        "device": "gpu:0",
        "use_layout_detection": True,
        "use_doc_orientation_classify": False,
        "use_doc_unwarping": False,
    }


def test_predict_with_pipeline_uses_official_default_generation(tmp_path: Path) -> None:
    captured: dict[str, object] = {}
    expected = object()

    class FakePipeline:
        def predict(self, input_path: str, **kwargs: object) -> list[object]:
            captured["input_path"] = input_path
            captured.update(kwargs)
            return [expected]

    assert predict_with_pipeline(FakePipeline(), tmp_path / "receipt.jpg") is expected
    assert captured == {
        "input_path": str(tmp_path / "receipt.jpg"),
    }


@pytest.mark.parametrize(
    ("size", "expected_run"),
    [
        (5, "2026-08-23-cord-qwen3vl8b-base-diagnostic-n5"),
        (100, "2026-08-22-cord-all796-validation-n100"),
    ],
)
def test_sample_source_for_size_reuses_frozen_paired_sample(
    tmp_path: Path,
    size: int,
    expected_run: str,
) -> None:
    source = sample_source_for_size(tmp_path, size)

    assert source == tmp_path / "runs" / expected_run / "validation-sample.json"


def test_extract_receipt_fields_keeps_visible_values_and_item_order() -> None:
    parsed = extract_receipt_fields(
        "NASI GORENG 1 15.000\nES TEH 2 4.000\nTOTAL 23.000"
    )

    assert parsed == {
        "total": "23.000",
        "items": [
            {"description": "NASI GORENG", "quantity": "1", "amount": "15.000"},
            {"description": "ES TEH", "quantity": "2", "amount": "4.000"},
        ],
    }


def test_extract_pipeline_text_keeps_native_parsing_result_strings() -> None:
    raw = {
        "parsing_res_list": [
            "label:\ttable\ncontent:\t<table><tr><td>2 CHOCOLATE ECLAIR</td><td>26,000</td></tr></table>"
        ]
    }

    visible_text, preserved = extract_pipeline_text(raw)

    assert visible_text == raw["parsing_res_list"][0]
    assert preserved == raw


def test_extract_receipt_fields_reads_paddle_native_html_table() -> None:
    parsed = extract_receipt_fields(
        "<table><tr><td>2 CHOCOLATE ECLAIR</td><td>26,000</td></tr>"
        "<tr><td>TOTAL</td><td>26,000</td></tr></table>"
    )

    assert parsed == {
        "total": "26,000",
        "items": [
            {
                "description": "CHOCOLATE ECLAIR",
                "quantity": "2",
                "amount": "26,000",
            }
        ],
    }


def test_extract_receipt_fields_pairs_description_with_following_numeric_row() -> None:
    parsed = extract_receipt_fields(
        "<table>"
        "<tr><td colspan=\"3\">Arem Arem</td></tr>"
        "<tr><td>2</td><td>12.000</td><td>24.000</td></tr>"
        "<tr><td colspan=\"3\">Pepenero Pastel</td></tr>"
        "<tr><td>2</td><td>15.000</td><td>30.000</td></tr>"
        "<tr><td colspan=\"2\">Subtotal</td><td>Rp 54.000</td></tr>"
        "<tr><td colspan=\"2\">Total</td><td>Rp 59.400</td></tr>"
        "<tr><td colspan=\"2\">Cash Change</td><td>Rp 100.000</td></tr>"
        "</table>"
    )

    assert parsed == {
        "total": "59.400",
        "items": [
            {"description": "Arem Arem", "quantity": "2", "amount": "24.000"},
            {"description": "Pepenero Pastel", "quantity": "2", "amount": "30.000"},
        ],
    }


def test_extract_receipt_fields_excludes_summary_and_payment_rows() -> None:
    parsed = extract_receipt_fields(
        "<table>"
        "<tr><td>1 x HAZELNUT CHOCO MT (R)</td><td>24,000</td></tr>"
        "<tr><td>PEARL (R)</td><td>4,000</td></tr>"
        "<tr><td>1 x HAZELNUT CHOCO MT (R)</td><td>24,000</td></tr>"
        "<tr><td>SUB TOTAL</td><td>52,000</td></tr>"
        "<tr><td>TOTAL SALES</td><td>52,000</td></tr>"
        "<tr><td>TOTAL ITEMS</td><td>2</td></tr>"
        "<tr><td>DEBIT BCA</td><td>52,000</td></tr>"
        "</table>"
    )

    assert parsed == {
        "total": "52,000",
        "items": [
            {
                "description": "HAZELNUT CHOCO MT (R)",
                "quantity": "1",
                "amount": "24,000",
            },
            {"description": "PEARL (R)", "quantity": None, "amount": "4,000"},
            {
                "description": "HAZELNUT CHOCO MT (R)",
                "quantity": "1",
                "amount": "24,000",
            },
        ],
    }


def test_build_prediction_marks_only_reproducible_transformation_as_verified() -> None:
    raw = {
        "parsing_res_list": [
            "<table><tr><td>2 CHOCOLATE ECLAIR</td><td>26,000</td></tr>"
            "<tr><td>TOTAL</td><td>26,000</td></tr></table>"
        ]
    }
    prediction = build_prediction(
        document={"document_id": "receipt-1", "provenance": {}},
        raw_pipeline_output=raw,
        visible_text=raw["parsing_res_list"][0],
        schema={"type": "object"},
        generation_seconds=0.0,
    )

    assert prediction.get("transformation_verified") is True


def test_extract_receipt_fields_returns_null_and_no_items_when_text_has_no_receipt_pattern() -> None:
    assert extract_receipt_fields("WELCOME\nTHANK YOU") == {
        "total": None,
        "items": [],
    }
