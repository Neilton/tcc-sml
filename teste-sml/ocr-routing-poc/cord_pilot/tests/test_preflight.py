import io
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.preflight import PreflightError, load_image_by_locator, validate_embedded_image, validate_manifest_rows


def make_row(split, image_id, digest):
    return {
        "document_id": f"cord-v1:{split}:{image_id}:{digest}",
        "original_split": split,
        "image_id": image_id,
        "image_sha256": digest,
        "eligible": True,
    }


def test_validate_manifest_rows_accepts_unique_ids_without_cross_split_overlap():
    rows = [make_row("train", 0, "a" * 64), make_row("validation", 0, "b" * 64)]

    report = validate_manifest_rows(rows)

    assert report == {"row_count": 2, "unique_ids": True, "cross_split_hash_overlap": []}


def test_validate_manifest_rows_rejects_cross_split_hash_overlap():
    rows = [make_row("train", 0, "a" * 64), make_row("test", 0, "a" * 64)]

    with pytest.raises(PreflightError, match="hash overlap entre splits"):
        validate_manifest_rows(rows)


def test_validate_embedded_image_decodes_real_pixels_and_rejects_invalid_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (3, 2), "white").save(buffer, format="PNG")
    assert validate_embedded_image(buffer.getvalue()) == {"format": "PNG", "width": 3, "height": 2}

    with pytest.raises(PreflightError, match="imagem embutida inválida"):
        validate_embedded_image(b"not-an-image")


def test_locator_recovers_exact_image_without_rescan():
    manifest = Path("ocr-routing-poc/cord_pilot/runs/2026-08-12-manifest/manifest.jsonl")
    row = json.loads(manifest.read_text(encoding="utf-8").splitlines()[0])

    image_bytes = load_image_by_locator(Path("data/raw/ocr/shaip/cord-v1"), row)

    import hashlib
    assert hashlib.sha256(image_bytes).hexdigest() == row["image_sha256"]
