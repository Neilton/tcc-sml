from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_qianfan_cord_smoke as runner

from run_qianfan_cord_smoke import (
    build_prediction,
    build_transformers_messages,
    extract_json_payload,
    load_local_qianfan,
    sample_source_for_size,
)


def test_sample_source_for_split_selects_frozen_final_test_sample(
    tmp_path: Path,
) -> None:
    resolver = getattr(runner, "sample_source_for_split", None)

    assert callable(resolver), "runner precisa expor resolução por split"
    source = resolver(tmp_path, size=100, split="test")

    assert source == (
        tmp_path
        / "runs"
        / "2026-08-23-final-test-s-n100"
        / "test-sample.json"
    )


def test_build_transformers_messages_preserves_image_and_canonical_prompt() -> None:
    marker = object()

    messages = build_transformers_messages(
        image=marker,
        prompt="Extract receipt fields as JSON.",
    )

    assert messages == [{
        "role": "user",
        "content": [
            {"type": "image", "image": marker},
            {"type": "text", "text": "Extract receipt fields as JSON."},
        ],
    }]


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


def test_load_local_qianfan_enables_transformers_tokenizer_regex_fix(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    processor_kwargs: dict[str, object] = {}

    class FakeProcessor:
        @classmethod
        def from_pretrained(cls, model_path: Path, **kwargs: object) -> object:
            processor_kwargs.update(kwargs)
            return object()

    class FakeModel:
        @classmethod
        def from_pretrained(cls, model_path: Path, **kwargs: object) -> "FakeModel":
            return cls()

        def eval(self) -> "FakeModel":
            return self

    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoProcessor=FakeProcessor,
            AutoModelForImageTextToText=FakeModel,
        ),
    )

    load_local_qianfan(tmp_path)

    assert processor_kwargs["fix_mistral_regex"] is True


def test_extract_json_payload_accepts_direct_json() -> None:
    raw = '{"total": "12.00", "items": []}'

    payload, output_format = extract_json_payload(raw)

    assert payload == raw
    assert output_format == "direct_json"


def test_extract_json_payload_accepts_markdown_fence() -> None:
    payload, output_format = extract_json_payload(
        '```json\n{"total": "12.00", "items": []}\n```'
    )

    assert payload == '{"total": "12.00", "items": []}'
    assert output_format == "markdown_json_fence"


def test_extract_json_payload_accepts_thinking_prefix_without_repair() -> None:
    payload, output_format = extract_json_payload(
        '<think>layout analysis</think>\n{"total": "12.00", "items": []}'
    )

    assert payload == '{"total": "12.00", "items": []}'
    assert output_format == "thinking_then_direct_json"


def test_extract_json_payload_rejects_prose_around_json() -> None:
    with pytest.raises(ValueError, match="JSON isolado"):
        extract_json_payload('Resultado: {"total": "12.00", "items": []}')


def test_build_prediction_marks_schema_valid_json_as_success() -> None:
    document = {"document_id": "doc-1", "provenance": {"gold": {}}}
    schema = {
        "type": "object",
        "required": ["total", "items"],
        "properties": {
            "total": {"type": ["string", "null"]},
            "items": {"type": "array"},
        },
    }

    result = build_prediction(
        document=document,
        raw_output='{"total": "12.00", "items": []}',
        schema=schema,
        generation_seconds=1.25,
    )

    assert result["arm"] == "QF"
    assert result["status"] == "success"
    assert result["parsed_output"] == {"total": "12.00", "items": []}
    assert result["generation_seconds"] == 1.25


def test_build_prediction_marks_schema_invalid_json() -> None:
    document = {"document_id": "doc-1", "provenance": {"gold": {}}}

    result = build_prediction(
        document=document,
        raw_output='{"total": "12.00", "items": [], "tax": "1.00"}',
        schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["total", "items"],
            "properties": {
                "total": {"type": ["string", "null"]},
                "items": {"type": "array"},
            },
        },
        generation_seconds=0.5,
    )

    assert result["status"] == "schema_invalid"
    assert "tax" in result["error"]


def test_build_prediction_marks_invalid_json() -> None:
    document = {"document_id": "doc-1", "provenance": {"gold": {}}}

    result = build_prediction(
        document=document,
        raw_output="not json",
        schema={"type": "object"},
        generation_seconds=0.5,
    )

    assert result["status"] == "invalid_json"
    assert result["parsed_output"] is None
