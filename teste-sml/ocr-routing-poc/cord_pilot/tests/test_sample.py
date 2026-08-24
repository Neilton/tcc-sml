import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.sample import freeze_sample, freeze_validation_sample


def test_freeze_validation_sample_uses_seeded_hash_order_and_writes_hash(tmp_path):
    rows = []
    for index in range(8):
        split = "validation" if index < 7 else "test"
        rows.append({"document_id": f"cord-v1:{split}:{index}:{index:064x}", "original_split": split, "eligible": True})
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    output = tmp_path / "sample.json"

    report = freeze_validation_sample(manifest, output, size=5, seed=20260816)

    expected = sorted(
        rows[:7],
        key=lambda row: hashlib.sha256(f"20260816{row['document_id']}".encode()).hexdigest(),
    )[:5]
    assert report["document_ids"] == [row["document_id"] for row in expected]
    assert report["split"] == "validation"
    assert report["size"] == 5
    assert report["selection_algorithm"] == "sha256(str(seed)+document_id), ascending"
    assert report["sample_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()


def test_freeze_sample_selects_only_requested_test_split_in_seeded_order(tmp_path):
    rows = [
        {"document_id": "validation-0", "original_split": "validation", "eligible": True},
        {"document_id": "test-0", "original_split": "test", "eligible": True},
        {"document_id": "test-1", "original_split": "test", "eligible": False},
        {"document_id": "test-2", "original_split": "test", "eligible": True},
        {"document_id": "test-3", "original_split": "test", "eligible": True},
    ]
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    output = tmp_path / "test-sample.json"

    report = freeze_sample(manifest, output, size=2, seed=17, split="test")

    assert report["document_ids"] == ["test-0", "test-3"]
    assert report["split"] == "test"
    assert report["size"] == 2
    persisted = json.loads(output.read_text(encoding="utf-8"))
    assert persisted["document_ids"] == ["test-0", "test-3"]
    assert report["sample_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
