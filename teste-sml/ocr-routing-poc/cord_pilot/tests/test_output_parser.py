import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.output_parser import parse_model_json


def test_parse_model_json_accepts_a_single_json_markdown_fence():
    parsed, output_format = parse_model_json("```json\n{\"total\":\"26,000\",\"items\":[]}\n```")

    assert parsed == {"total": "26,000", "items": []}
    assert output_format == "markdown_json_fence"


def test_parse_model_json_rejects_free_text_around_json():
    with pytest.raises(json.JSONDecodeError):
        parse_model_json("Aqui est\u00e1 o resultado: {\"total\":\"26,000\",\"items\":[]}")
