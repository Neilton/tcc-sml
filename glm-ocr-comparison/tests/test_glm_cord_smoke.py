from __future__ import annotations

import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_glm_cord_smoke import (
    build_chat_request,
    build_prediction,
    build_transformers_messages,
    extract_chat_content,
)


def test_extract_chat_content_returns_first_choice_text() -> None:
    payload = {"choices": [{"message": {"content": '{"total": "12.00", "items": []}'}}]}

    assert extract_chat_content(payload) == '{"total": "12.00", "items": []}'


def test_extract_chat_content_rejects_missing_content() -> None:
    with pytest.raises(ValueError, match="content"):
        extract_chat_content({"choices": [{"message": {}}]})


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

    assert result["status"] == "success"
    assert result["parsed_output"] == {"total": "12.00", "items": []}
    assert result["generation_seconds"] == 1.25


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


def test_build_prediction_accepts_markdown_json_fence() -> None:
    document = {"document_id": "doc-1", "provenance": {"gold": {}}}

    result = build_prediction(
        document=document,
        raw_output='```json\n{"total": "12.00", "items": []}\n```',
        schema={"type": "object"},
        generation_seconds=0.5,
    )

    assert result["status"] == "success"
    assert result["output_format"] == "markdown_json_fence"
    assert result["parsed_output"] == {"total": "12.00", "items": []}


def test_build_prediction_accepts_json_fence_followed_by_chat_token() -> None:
    document = {"document_id": "doc-1", "provenance": {"gold": {}}}

    result = build_prediction(
        document=document,
        raw_output='```json\n{"total": "12.00", "items": []}\n```<|user|>',
        schema={"type": "object"},
        generation_seconds=0.5,
    )

    assert result["status"] == "success"
    assert result["output_format"] == "markdown_json_fence"


def test_build_chat_request_uses_local_image_and_canonical_prompt() -> None:
    payload = build_chat_request(
        model="glm-ocr",
        image_bytes=b"png-bytes",
        prompt="Extract receipt fields as JSON.",
    )

    content = payload["messages"][0]["content"]
    assert payload["model"] == "glm-ocr"
    assert payload["temperature"] == 0.0
    assert content[0]["type"] == "image_url"
    assert content[0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert content[1] == {"type": "text", "text": "Extract receipt fields as JSON."}


def test_build_transformers_messages_preserves_image_and_prompt() -> None:
    marker = object()

    messages = build_transformers_messages(image=marker, prompt="Extract receipt fields as JSON.")

    assert messages == [{
        "role": "user",
        "content": [
            {"type": "image", "image": marker},
            {"type": "text", "text": "Extract receipt fields as JSON."},
        ],
    }]
