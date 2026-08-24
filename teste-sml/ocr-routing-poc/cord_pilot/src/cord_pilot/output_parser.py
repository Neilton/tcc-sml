from __future__ import annotations

import json
import re
from typing import Any


_JSON_FENCE = re.compile(r"\A\s*```json[ \t]*\r?\n(?P<body>.*?)\r?\n```\s*\Z", re.DOTALL)


def parse_model_json(raw_output: str) -> tuple[Any, str]:
    """Parse JSON puro ou um único bloco Markdown marcado como ``json``."""
    fenced = _JSON_FENCE.match(raw_output)
    if fenced is not None:
        return json.loads(fenced.group("body")), "markdown_json_fence"
    return json.loads(raw_output), "direct_json"
