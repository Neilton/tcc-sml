import json

import pytest

from src import multitask_inference as I


def test_build_messages_routes_tasks():
    seo = I.build_messages("seo", {"article": "texto", "primary_keyword": "chave"})
    ocr = I.build_messages("ocr")
    assert "<TASK_SEO>" in seo[0]["content"][0]["text"]
    assert ocr[0]["content"][0]["type"] == "image"
    with pytest.raises(ValueError):
        I.build_messages("outra")


def test_parse_json_output_accepts_fence_and_rejects_text():
    assert I.parse_json_output('```json\n{"ok": true}\n```') == {"ok": True}
    assert json.loads(json.dumps(I.parse_json_output('antes {"x": 1} depois')))["x"] == 1
    with pytest.raises(ValueError):
        I.parse_json_output("sem json")


def test_generate_validated_saves_raw_response_on_schema_error(tmp_path, monkeypatch):
    monkeypatch.setattr(I, "_generate", lambda *args, **kwargs: '{"title": "curto"}')
    raw = tmp_path / "raw.txt"
    with pytest.raises(ValueError):
        I.generate_validated(None, None, "seo", source={
            "article": "texto", "primary_keyword": "chave"
        }, raw_output=raw)
    assert raw.read_text() == '--- attempt 1 ---\n{"title": "curto"}\n--- attempt 2 ---\n{"title": "curto"}\n'
