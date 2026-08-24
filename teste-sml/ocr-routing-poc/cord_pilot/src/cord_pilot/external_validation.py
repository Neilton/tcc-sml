from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable, Mapping

import pyarrow.parquet as pq

from .preflight import validate_embedded_image


_NUMBER = re.compile(r"[-+]?\d[\d\s.,]*")


def normalize_total(value: Any) -> Decimal | None:
    """Extract and normalize a receipt total without changing its numeric value."""
    if value is None:
        return None
    matches = _NUMBER.findall(str(value))
    if not matches:
        return None
    token = matches[-1].replace(" ", "")
    if "," in token and "." in token:
        if token.rfind(",") > token.rfind("."):
            token = token.replace(".", "").replace(",", ".")
        else:
            token = token.replace(",", "")
    elif "," in token:
        token = token.replace(",", ".")
    elif token.count(".") > 1:
        head, tail = token.rsplit(".", 1)
        token = head.replace(".", "") + "." + tail
    try:
        return Decimal(token).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def total_exact_match(predicted: Any, gold: Any) -> bool:
    predicted_value = normalize_total(predicted)
    gold_value = normalize_total(gold)
    return predicted_value is not None and predicted_value == gold_value


def choose_external_ids(keys: Iterable[str], *, size: int, seed: int) -> list[str]:
    values = [str(key) for key in keys]
    if size < 1 or size > len(values):
        raise ValueError(f"size deve estar entre 1 e {len(values)}")
    ranked = sorted(values, key=lambda key: (hashlib.sha256(f"{seed}:{key}".encode()).hexdigest(), key))
    return ranked[:size]


def _gold(raw: Any, *, field_source: str) -> dict[str, Any]:
    normalized = normalize_total(raw)
    return {
        "total": {
            "raw_value": raw,
            "normalized_value": str(normalized) if normalized is not None else None,
            "applicable": normalized is not None,
            "field_source": field_source,
        }
    }


def _document(document_id: str, image: bytes, gold: Mapping[str, Any], **provenance: Any) -> dict[str, Any]:
    validate_embedded_image(image)
    return {
        "document_id": document_id,
        "image": image,
        "provenance": {
            "image_sha256": hashlib.sha256(image).hexdigest(),
            "gold": dict(gold),
            **provenance,
        },
    }


def load_external_documents(
    dataset: str, *, raw_root: Path, size: int, seed: int, split: str = "test",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if dataset == "sroie":
        parquet_path = raw_root / "sroie" / "data" / f"{split}-00000-of-00001.parquet"
        rows = pq.ParquetFile(parquet_path).read().to_pylist()
        by_key = {str(row["key"]): row for row in rows}
        selected_keys = choose_external_ids(by_key, size=size, seed=seed)
        documents = []
        for key in selected_keys:
            row = by_key[key]
            image = row["image"]["bytes"]
            entities = row.get("entities") or {}
            documents.append(_document(
                f"sroie:{key}", image, _gold(entities.get("total"), field_source="entities.total"),
                source="jsdnrs/ICDAR2019-SROIE", source_key=key, split=split,
                source_path=str(parquet_path.relative_to(raw_root)), image_size=row.get("image_size"),
            ))
        inventory = {
            "dataset": dataset, "split": split, "source_path": str(parquet_path.relative_to(raw_root)),
            "source_records": len(rows), "selected_keys": selected_keys,
        }
        return documents, inventory

    if dataset == "invoices_receipts_pt":
        annotation_root = raw_root / "invoices_receipts_pt" / "2_Annotations_Json"
        image_root = raw_root / "invoices_receipts_pt" / "1_Images"
        annotations = sorted(annotation_root.glob("*.txt"))
        by_key = {path.stem: path for path in annotations}
        selected_keys = choose_external_ids(by_key, size=size, seed=seed)
        documents = []
        for key in selected_keys:
            annotation_path = by_key[key]
            payload = json.loads(annotation_path.read_text(encoding="utf-8"))
            image_path = image_root / f"{key}.jpg"
            if not image_path.is_file():
                raise FileNotFoundError(f"imagem ausente para anotação {key}: {image_path}")
            documents.append(_document(
                f"invoices_receipts_pt:{key}", image_path.read_bytes(),
                _gold(payload.get("total"), field_source="annotation.total"),
                source="Francisco-Cruz/InvoicesReceiptsPT", source_key=key, split="unspecified",
                source_path=str(annotation_path.relative_to(raw_root)), image_path=str(image_path.relative_to(raw_root)),
            ))
        inventory = {
            "dataset": dataset, "split": "unspecified", "source_path": "invoices_receipts_pt",
            "source_records": len(annotations), "selected_keys": selected_keys,
        }
        return documents, inventory

    raise ValueError(f"dataset externo desconhecido: {dataset}")


def evaluate_external_total(predictions: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = list(predictions)
    applicable = 0
    correct = 0
    failures = 0
    missing_prediction = 0
    per_document = []
    latencies = []
    for row in rows:
        gold = row["provenance"]["gold"]["total"]
        predicted = None
        parsed = row.get("parsed_output") if row.get("status") == "success" else None
        if isinstance(parsed, Mapping):
            predicted = parsed.get("total")
        gold_value = gold.get("normalized_value")
        ok = bool(gold.get("applicable")) and total_exact_match(predicted, gold.get("raw_value"))
        applicable += int(bool(gold.get("applicable")))
        correct += int(ok)
        failures += int(row.get("status") != "success")
        missing_prediction += int(bool(gold.get("applicable")) and predicted is None)
        latency = float(row.get("generation_seconds", 0.0))
        latencies.append(latency)
        per_document.append({
            "document_id": row["document_id"], "status": row.get("status"),
            "gold_total_normalized": gold_value, "predicted_total": predicted,
            "total_numeric_em": ok, "generation_seconds": latency,
        })
    latencies_sorted = sorted(latencies)
    return {
        "protocol": "external_total_only_v1",
        "n_documents": len(rows),
        "total_numeric_em": {"correct": correct, "applicable": applicable, "rate": correct / applicable if applicable else None},
        "failure": {"count": failures, "denominator": len(rows), "rate": failures / len(rows) if rows else None},
        "missing_predicted_total": {"count": missing_prediction, "denominator": applicable, "rate": missing_prediction / applicable if applicable else None},
        "generation_latency_seconds": {
            "median": latencies_sorted[len(latencies_sorted) // 2] if latencies_sorted else None,
            "min": min(latencies) if latencies else None, "max": max(latencies) if latencies else None,
        },
        "per_document": per_document,
    }
