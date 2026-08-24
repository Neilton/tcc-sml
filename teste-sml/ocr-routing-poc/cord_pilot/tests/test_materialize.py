import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.materialize import build_manifest, normalize_ground_truth


RAW_ROOT = Path("data/raw/ocr/shaip/cord-v1")


def test_normalize_ground_truth_maps_total_and_menu():
    raw = json.dumps(
        {
            "gt_parse": {
                "menu": [
                    {"nm": "Cafe", "cnt": "2", "price": "3.50"},
                    {"nm": "Pao", "price": "1.00"},
                ],
                "total": {"total_price": "8.00"},
            }
        }
    )

    result = normalize_ground_truth(raw)

    assert result == {
        "gold_derivation": "cord-v1",
        "scope": "total+items/menu",
        "total": {"raw_value": "8.00", "normalized_value": "8.00", "numeric_value": "8.00", "normalization_error": None, "applicable": True, "numeric_applicable": True},
        "total_present": True,
        "items": [
            {"description": "Cafe", "quantity": "2", "amount": {"raw_value": "3.50", "normalized_value": "3.50", "numeric_value": "3.50", "normalization_error": None, "applicable": True, "numeric_applicable": True}},
            {"description": "Pao", "quantity": None, "amount": {"raw_value": "1.00", "normalized_value": "1.00", "numeric_value": "1.00", "normalization_error": None, "applicable": True, "numeric_applicable": True}},
        ],
        "items_present": True,
    }


def test_normalize_ground_truth_marks_missing_total_without_inventing_value():
    raw = json.dumps({"gt_parse": {"menu": [], "total": {}}})

    result = normalize_ground_truth(raw)

    assert result["total"] == {"raw_value": None, "normalized_value": None, "numeric_value": None, "normalization_error": "missing", "applicable": False, "numeric_applicable": False}
    assert result["total_present"] is False
    assert result["items"] == []
    assert result["items_present"] is True


def test_build_manifest_preserves_official_counts_and_excludes_all_conflicts(tmp_path):
    output = tmp_path / "manifest.jsonl"

    summary = build_manifest(RAW_ROOT, output)

    assert summary.original_counts == {"train": 800, "validation": 100, "test": 100}
    assert summary.eligible_counts == {"train": 796, "validation": 100, "test": 100}
    assert summary.excluded_counts == {"train": 4, "validation": 0, "test": 0}
    assert summary.missing_total_price_count == 26
    assert summary.unique_document_ids is True
    assert summary.cross_split_hash_overlap == ()

    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    excluded = [row for row in rows if row["exclusion_reason"]]
    assert len(rows) == 1000
    assert len(excluded) == 4
    assert {row["image_sha256"] for row in excluded} == {
        "1b33fb5d38247bba78c081bb89e85fab8a10e4f84531a63de8517478e7742110",
        "2aaa5b74a200cfc6802f77d85204790ff4c74ae252eaf94e50acf6ca02306c22",
    }
    assert all(row["exclusion_reason"] == "duplicate_image_conflicting_ground_truth" for row in excluded)
    assert all(row["document_id"].startswith("cord-v1:") for row in rows)
    assert all(len(row["image_sha256"]) == 64 for row in rows)
    assert all({"parquet_relpath", "row_group", "row_offset", "physical_split"} <= row.keys() for row in rows)
    assert all({"source_image_id", "physical_ordinal", "ground_truth_sha256", "parquet_sha256", "materializer_version", "materializer_sha256", "duplicate_group_id"} <= row.keys() for row in rows)
    assert all(row["source"] == "naver-clova-ix/cord-v1" for row in rows)
    assert all(row["license"] == "CC-BY-4.0" for row in rows)
    assert all(row["pilot_status"] == "exploratory_preliminary" for row in rows)
