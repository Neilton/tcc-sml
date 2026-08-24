import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import cord_pilot.openrouter_pilot as openrouter_pilot
from cord_pilot.openrouter_pilot import (
    _parser,
    _result_payload,
    build_prediction,
    generate_external_prediction,
    parse_prediction,
)


SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["total", "items"],
    "properties": {
        "total": {"type": ["string", "null"]},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["description", "quantity", "amount"],
                "properties": {
                    "description": {"type": ["string", "null"]},
                    "quantity": {"type": ["string", "null"]},
                    "amount": {"type": ["string", "null"]},
                },
            },
        },
    },
}


def test_parse_prediction_accepts_valid_json_and_schema():
    parsed, status, error, output_format = parse_prediction('{"total": null, "items": []}', SCHEMA)

    assert parsed == {"total": None, "items": []}
    assert status == "success"
    assert error is None
    assert output_format == "direct_json"


def test_parse_prediction_rejects_invalid_json_without_raising():
    parsed, status, error, output_format = parse_prediction("not json", SCHEMA)

    assert parsed is None
    assert status == "invalid_json"
    assert error
    assert output_format is None


def test_parse_prediction_accepts_a_single_json_markdown_fence():
    parsed, status, error, output_format = parse_prediction(
        """```json
{"total": null, "items": []}
```""", SCHEMA
    )

    assert parsed == {"total": None, "items": []}
    assert status == "success"
    assert error is None
    assert output_format == "markdown_json_fence"


def test_build_prediction_preserves_external_telemetry_without_secret():
    row = build_prediction(
        document={
            "document_id": "doc-1",
            "provenance": {"gold": {"total": {"applicable": False}, "items": []}},
        },
        response={
            "output": '{"total": null, "items": []}',
            "model": "google/gemini-3.7-flash",
            "tokens": {"in": 10, "out": 5},
            "cost_usd": 0.001,
            "latency_ms": 123.4,
            "ttft_ms": 50.0,
            "tpot_ms": 10.0,
        },
        schema=SCHEMA,
    )

    assert row["arm"] == "L"
    assert row["status"] == "success"
    assert row["output_format"] == "direct_json"
    assert row["api"]["tokens"] == {"in": 10, "out": 5}
    assert "api_key" not in json.dumps(row).lower()


def test_result_payload_names_the_requested_openrouter_model():
    payload = _result_payload(
        run_id="run-1",
        model="google/gemini-2.5-flash",
        sample_sha256="sample",
        manifest_sha256="manifest",
        prompt_sha256="prompt",
        schema_sha256="schema",
        predictions=[],
        run_status="completed",
        started_at_utc="2026-08-22T00:00:00Z",
    )

    assert payload["flow"] == "imagem→OpenRouter→google/gemini-2.5-flash multimodal"


def test_parser_accepts_official_test_split():
    args = _parser().parse_args([
        "--run-id", "final-test",
        "--sample-path", "test-sample.json",
        "--split", "test",
    ])

    assert args.split == "test"


def test_generate_external_prediction_returns_validated_real_row(monkeypatch):
    monkeypatch.setattr(openrouter_pilot.llm_api, "generate", lambda *args, **kwargs: {
        "output": '{"total": null, "items": []}',
        "model": "google/gemini-3.7-flash",
        "tokens": {"in": 12, "out": 4},
        "cost_usd": 0.0002,
        "latency_ms": 250.0,
    })

    row = generate_external_prediction(
        document={"document_id": "doc-1", "image": b"png", "provenance": {}},
        prompt="extract",
        schema=SCHEMA,
        model="google/gemini-3.7-flash",
        max_tokens=512,
    )

    assert row["status"] == "success"
    assert row["parsed_output"] == {"total": None, "items": []}
    assert row["api"]["cost_usd"] == 0.0002
