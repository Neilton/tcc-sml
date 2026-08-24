from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from .money import normalize_cord_money


CONFLICT_HASHES = {
    "1b33fb5d38247bba78c081bb89e85fab8a10e4f84531a63de8517478e7742110",
    "2aaa5b74a200cfc6802f77d85204790ff4c74ae252eaf94e50acf6ca02306c22",
}
MATERIALIZER_VERSION = "cord-pilot-materializer/2"
SPLIT_ORDER = ("train", "validation", "test")


@dataclass(frozen=True)
class ManifestSummary:
    original_counts: dict[str, int]
    eligible_counts: dict[str, int]
    excluded_counts: dict[str, int]
    missing_total_price_count: int
    unique_document_ids: bool
    cross_split_hash_overlap: tuple[str, ...]


def _nullable(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _normalize_item(item: Any) -> dict[str, object]:
    if not isinstance(item, dict):
        return {
            "description": _nullable(item),
            "quantity": None,
            "amount": asdict(normalize_cord_money(None)),
        }
    return {
        "description": _nullable(item.get("nm")),
        "quantity": _nullable(item.get("cnt", item.get("num"))),
        "amount": asdict(normalize_cord_money(item.get("price"))),
    }


def normalize_ground_truth(raw: str) -> dict[str, object]:
    parsed = json.loads(raw)
    gt_parse = parsed.get("gt_parse") or {}
    raw_menu = gt_parse.get("menu")
    if isinstance(raw_menu, list):
        menu = raw_menu
        items_present = True
    elif isinstance(raw_menu, dict):
        menu = [raw_menu]
        items_present = True
    elif raw_menu is None:
        menu = []
        items_present = False
    else:
        menu = [raw_menu]
        items_present = True
    total_block = gt_parse.get("total")
    total_raw = total_block.get("total_price") if isinstance(total_block, dict) else None
    total = normalize_cord_money(total_raw)
    return {
        "gold_derivation": "cord-v1",
        "scope": "total+items/menu",
        "total": asdict(total),
        "total_present": total.raw_value is not None,
        "items": [_normalize_item(item) for item in menu],
        "items_present": items_present,
    }


def _split_for(path: Path) -> str:
    name = path.name
    if name.startswith("train-"):
        return "train"
    if name.startswith("validation-"):
        return "validation"
    if name.startswith("test-"):
        return "test"
    raise ValueError(f"split desconhecido: {name}")


def _parquet_paths(raw_root: Path, split: str) -> list[Path]:
    prefix = "validation" if split == "validation" else split
    return sorted((raw_root / "data").glob(f"{prefix}-*.parquet"))


def build_manifest(raw_root: Path, output_path: Path) -> ManifestSummary:
    original = {split: 0 for split in SPLIT_ORDER}
    eligible = {split: 0 for split in SPLIT_ORDER}
    excluded = {split: 0 for split in SPLIT_ORDER}
    hashes_by_split = {split: set() for split in SPLIT_ORDER}
    document_ids: set[str] = set()
    missing_total = 0
    rows: list[dict[str, object]] = []
    materializer_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    parquet_hashes = {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for split in SPLIT_ORDER
        for path in _parquet_paths(raw_root, split)
    }

    for split in SPLIT_ORDER:
        image_id = 0
        for parquet_path in _parquet_paths(raw_root, split):
            parquet = pq.ParquetFile(parquet_path)
            file_row_index = 0
            for row_group in range(parquet.num_row_groups):
                table = parquet.read_row_group(row_group, columns=["image", "ground_truth"])
                for row_offset, (image, raw_gt) in enumerate(
                    zip(table["image"].to_pylist(), table["ground_truth"].to_pylist(), strict=True)
                ):
                    image_bytes = image["bytes"]
                    digest = hashlib.sha256(image_bytes).hexdigest()
                    document_id = f"cord-v1:{split}:{image_id}:{digest}"
                    gold = normalize_ground_truth(raw_gt)
                    raw_gt_parsed = json.loads(raw_gt)
                    source_image_id = (raw_gt_parsed.get("meta") or {}).get("image_id")
                    exclusion_reason = (
                        "duplicate_image_conflicting_ground_truth"
                        if split == "train" and digest in CONFLICT_HASHES
                        else None
                    )
                    original[split] += 1
                    missing_total += int(not gold["total_present"])
                    if exclusion_reason:
                        excluded[split] += 1
                    else:
                        eligible[split] += 1
                    hashes_by_split[split].add(digest)
                    document_ids.add(document_id)
                    rows.append({
                        "document_id": document_id,
                        "source": "naver-clova-ix/cord-v1",
                        "source_homepage": "https://github.com/clovaai/cord",
                        "license": "CC-BY-4.0",
                        "original_split": split,
                        "image_id": image_id,
                        "source_image_id": source_image_id,
                        "physical_ordinal": image_id,
                        "image_sha256": digest,
                        "physical_split": split,
                        "parquet_relpath": f"data/{parquet_path.name}",
                        "parquet_file": parquet_path.name,
                        "parquet_sha256": parquet_hashes[parquet_path],
                        "parquet_row_index": file_row_index,
                        "row_group": row_group,
                        "row_offset": row_offset,
                        "gold_ref": f"{parquet_path.name}#row_group={row_group}&row_offset={row_offset}:ground_truth",
                        "ground_truth_sha256": hashlib.sha256(raw_gt.encode("utf-8")).hexdigest(),
                        "normalized_gold": gold,
                        "gold_derivation": "cord-v1",
                        "target_scope": "total+items/menu",
                        "pilot_status": "exploratory_preliminary",
                        "exclusion_reason": exclusion_reason,
                        "duplicate_group_id": f"sha256:{digest}" if digest in CONFLICT_HASHES else None,
                        "eligible": exclusion_reason is None,
                        "materializer_version": MATERIALIZER_VERSION,
                        "materializer_sha256": materializer_sha256,
                        "provenance": {
                            "raw_root": str(raw_root),
                            "original_parquet_unchanged": True,
                        },
                    })
                    image_id += 1
                    file_row_index += 1

    overlap = set()
    for index, first in enumerate(SPLIT_ORDER):
        for second in SPLIT_ORDER[index + 1 :]:
            overlap.update(hashes_by_split[first] & hashes_by_split[second])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(temporary, output_path)

    summary = ManifestSummary(
        original_counts=original,
        eligible_counts=eligible,
        excluded_counts=excluded,
        missing_total_price_count=missing_total,
        unique_document_ids=len(document_ids) == len(rows),
        cross_split_hash_overlap=tuple(sorted(overlap)),
    )
    summary_path = output_path.with_name("manifest_summary.json")
    summary_path.write_text(json.dumps(asdict(summary), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary
