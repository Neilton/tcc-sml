from __future__ import annotations

import io
from collections import defaultdict
from typing import Iterable, Mapping

from PIL import Image, UnidentifiedImageError
import pyarrow.parquet as pq


class PreflightError(RuntimeError):
    pass


def validate_manifest_rows(rows: Iterable[Mapping[str, object]]) -> dict[str, object]:
    materialized = list(rows)
    document_ids = [str(row["document_id"]) for row in materialized]
    if len(document_ids) != len(set(document_ids)):
        raise PreflightError("document_id duplicado")
    split_by_hash: dict[str, set[str]] = defaultdict(set)
    for row in materialized:
        if bool(row["eligible"]):
            split_by_hash[str(row["image_sha256"])].add(str(row["original_split"]))
    overlap = sorted(digest for digest, splits in split_by_hash.items() if len(splits) > 1)
    if overlap:
        raise PreflightError("hash overlap entre splits: " + ", ".join(overlap))
    return {
        "row_count": len(materialized),
        "unique_ids": True,
        "cross_split_hash_overlap": overlap,
    }


def validate_embedded_image(image_bytes: bytes) -> dict[str, object]:
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.load()
            return {"format": str(image.format), "width": image.width, "height": image.height}
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise PreflightError(f"imagem embutida inválida: {exc}") from exc


def load_image_by_locator(raw_root, row: Mapping[str, object]) -> bytes:
    relative = str(row["parquet_relpath"])
    path = (raw_root / relative).resolve()
    if raw_root.resolve() not in path.parents:
        raise PreflightError("parquet_relpath fora do raw_root")
    parquet = pq.ParquetFile(path)
    table = parquet.read_row_group(int(row["row_group"]), columns=["image"])
    offset = int(row["row_offset"])
    if offset < 0 or offset >= table.num_rows:
        raise PreflightError("row_offset fora do row_group")
    return table["image"][offset].as_py()["bytes"]
