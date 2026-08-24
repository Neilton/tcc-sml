from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from .evaluate import evaluate_batch


_UNAMBIGUOUS_DECIMAL = re.compile(r"^-?\d+(?:\.\d{1,2})?$")


def _missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _strict_decimal(value: Any) -> Decimal | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    if not _UNAMBIGUOUS_DECIMAL.fullmatch(candidate):
        return None
    try:
        return Decimal(candidate)
    except InvalidOperation:
        return None


def _text_length(value: Any) -> int:
    return len(value.strip()) if isinstance(value, str) else 0


def build_features(prediction: Mapping[str, Any]) -> dict[str, float]:
    """Build routing signals without reading provenance gold."""
    parsed = prediction.get("parsed_output")
    parsed_mapping = parsed if isinstance(parsed, Mapping) else {}
    raw_items = parsed_mapping.get("items", [])
    items = [item for item in raw_items if isinstance(item, Mapping)] if isinstance(raw_items, list) else []
    total = parsed_mapping.get("total")

    description_missing = sum(1 for item in items if _missing(item.get("description")))
    quantity_missing = sum(1 for item in items if _missing(item.get("quantity")))
    amount_missing = sum(1 for item in items if _missing(item.get("amount")))
    description_lengths = [_text_length(item.get("description")) for item in items]
    quantity_lengths = [_text_length(item.get("quantity")) for item in items]
    amount_lengths = [_text_length(item.get("amount")) for item in items]

    parsed_total = _strict_decimal(total)
    parsed_lines: list[Decimal] = []
    for item in items:
        quantity = _strict_decimal(item.get("quantity"))
        amount = _strict_decimal(item.get("amount"))
        if quantity is None or amount is None:
            parsed_lines = []
            break
        parsed_lines.append(quantity * amount)
    consistency_available = parsed_total is not None and bool(items) and len(parsed_lines) == len(items)
    consistency_error = Decimal("0")
    if consistency_available:
        denominator = abs(parsed_total) if parsed_total else Decimal("1")
        consistency_error = abs(parsed_total - sum(parsed_lines, Decimal("0"))) / denominator

    preprocessing = prediction.get("image_preprocessing")
    preprocessing_mapping = preprocessing if isinstance(preprocessing, Mapping) else {}
    dimensions = preprocessing_mapping.get("after", {})
    dimension_mapping = dimensions if isinstance(dimensions, Mapping) else {}
    width = float(dimension_mapping.get("width") or 0.0)
    height = float(dimension_mapping.get("height") or 0.0)

    return {
        "status_success": float(prediction.get("status") == "success"),
        "parsed_output_present": float(bool(parsed_mapping)),
        "total_present": float(not _missing(total)),
        "predicted_item_count": float(len(items)),
        "description_missing_count": float(description_missing),
        "quantity_missing_count": float(quantity_missing),
        "amount_missing_count": float(amount_missing),
        "numeric_consistency_available": float(consistency_available),
        "numeric_consistency_error": float(consistency_error),
        "raw_output_char_count": float(_text_length(prediction.get("raw_output"))),
        "generation_seconds": float(prediction.get("generation_seconds") or 0.0),
        "total_char_count": float(_text_length(total)),
        "description_char_count": float(sum(description_lengths)),
        "description_mean_char_count": (
            float(sum(description_lengths) / len(items)) if items else 0.0
        ),
        "description_max_char_count": float(max(description_lengths, default=0)),
        "quantity_char_count": float(sum(quantity_lengths)),
        "amount_char_count": float(sum(amount_lengths)),
        "image_width": width,
        "image_height": height,
        "image_aspect_ratio": width / height if height > 0 else 0.0,
    }


def _document_complete(row: Mapping[str, Any]) -> bool:
    if "document_complete" in row:
        return bool(row["document_complete"])
    metrics = evaluate_batch([row])
    return int(metrics["document_complete"]["correct"]) == 1


def build_oracle_label(
    local_row: Mapping[str, Any], external_row: Mapping[str, Any],
) -> int:
    """Return 1 only when escalating local output to L fixes the document."""
    if str(local_row.get("document_id")) != str(external_row.get("document_id")):
        raise ValueError("document_id divergente entre S e L")
    return int(not _document_complete(local_row) and _document_complete(external_row))


def build_router_dataset(
    local_rows: list[Mapping[str, Any]],
    external_rows: list[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    external_by_id = {str(row.get("document_id")): row for row in external_rows}
    if len(external_by_id) != len(external_rows):
        raise ValueError("L contém document_id duplicado")
    local_ids = [str(row.get("document_id")) for row in local_rows]
    if len(set(local_ids)) != len(local_ids):
        raise ValueError("S contém document_id duplicado")
    if set(local_ids) != set(external_by_id):
        raise ValueError("S e L não contêm o mesmo conjunto de document_id")

    return [
        {
            "document_id": document_id,
            "features": build_features(local_row),
            "local_document_complete": _document_complete(local_row),
            "external_document_complete": _document_complete(external_by_id[document_id]),
            "external_cost_usd": float(
                (external_by_id[document_id].get("api") or {}).get("cost_usd") or 0.0
            ),
            "local_generation_seconds": float(local_row.get("generation_seconds") or 0.0),
            "external_generation_seconds": float(
                external_by_id[document_id].get("generation_seconds") or 0.0
            ),
            "oracle_escalate": build_oracle_label(
                local_row, external_by_id[document_id],
            ),
        }
        for document_id, local_row in zip(local_ids, local_rows, strict=True)
    ]
