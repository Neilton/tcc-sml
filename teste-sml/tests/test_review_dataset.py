import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from review_dataset import HTML, ReviewStore  # noqa: E402


def test_review_store_requires_valid_schema_before_approval(tmp_path):
    image = tmp_path / "doc.png"
    image.write_bytes(b"image")
    queue = tmp_path / "ocr.jsonl"
    row = {
        "id": "1",
        "review_status": "pending",
        "input": {"image": "doc.png"},
        "output": {"merchant": "X"},
    }
    queue.write_text(json.dumps(row) + "\n")
    store = ReviewStore(queue)
    with pytest.raises(ValueError, match="schema inválido"):
        store.update(0, "approved", row["output"])
    output = {
        "transcription": "LOJA TOTAL 10",
        "doc_type": "receipt",
        "merchant": "LOJA",
        "date": "2026-01-01",
        "total": 10.0,
    }
    store.update(0, "approved", output)
    saved = json.loads(queue.read_text())
    assert saved["review_status"] == "approved"
    assert store.image_path(0) == image


def test_reviewer_exposes_zoom_controls():
    assert "zoomBy" in HTML and "Ctrl + roda para zoom" in HTML
