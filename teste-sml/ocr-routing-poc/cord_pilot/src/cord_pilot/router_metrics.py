from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np

from .evaluate import evaluate_batch


def document_complete(row: Mapping[str, Any]) -> bool:
    if "document_complete" in row:
        return bool(row["document_complete"])
    return int(evaluate_batch([row])["document_complete"]["correct"]) == 1


def _index(rows: Sequence[Mapping[str, Any]], name: str) -> dict[str, Mapping[str, Any]]:
    indexed = {str(row["document_id"]): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"{name} contém document_id duplicado")
    return indexed


def compare_routed_predictions(
    local_rows: Sequence[Mapping[str, Any]],
    external_rows: Sequence[Mapping[str, Any]],
    hybrid_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    local = _index(local_rows, "S")
    external = _index(external_rows, "L")
    hybrid = _index(hybrid_rows, "H")
    if not local or set(local) != set(external) or set(local) != set(hybrid):
        raise ValueError("S, L e H devem conter o mesmo conjunto não vazio de documentos")

    document_ids = list(local)
    s_correct = [document_complete(local[document_id]) for document_id in document_ids]
    l_correct = [document_complete(external[document_id]) for document_id in document_ids]
    h_correct = [document_complete(hybrid[document_id]) for document_id in document_ids]
    local_routes = [
        index for index, document_id in enumerate(document_ids)
        if hybrid[document_id].get("route") == "local"
    ]
    external_routes = [
        index for index, document_id in enumerate(document_ids)
        if hybrid[document_id].get("route") == "L"
    ]
    n = len(document_ids)
    oracle_correct = [s or l for s, l in zip(s_correct, l_correct, strict=True)]
    api_cost = sum(
        float((hybrid[document_id].get("api") or {}).get("cost_usd") or 0.0)
        for document_id in document_ids
    )
    h_correct_count = sum(h_correct)
    s_quality = sum(s_correct) / n
    oracle_quality = sum(oracle_correct) / n
    h_quality = h_correct_count / n
    false_accepts = sum(not s_correct[index] for index in local_routes)
    unnecessary = sum(s_correct[index] for index in external_routes)

    return {
        "n_documents": n,
        "quality": {
            "S": s_quality,
            "L": sum(l_correct) / n,
            "H": h_quality,
            "oracle": oracle_quality,
        },
        "local_coverage": len(local_routes) / n,
        "selective_risk": false_accepts / len(local_routes) if local_routes else 0.0,
        "false_accept_rate": false_accepts / len(local_routes) if local_routes else 0.0,
        "unnecessary_escalation_rate": (
            unnecessary / len(external_routes) if external_routes else 0.0
        ),
        "quality_gain_recovered": (
            (h_quality - s_quality) / (oracle_quality - s_quality)
            if oracle_quality > s_quality else 0.0
        ),
        "api_cost_usd": api_cost,
        "api_cost_per_document_usd": api_cost / n,
        "api_cost_per_correct_document_usd": (
            api_cost / h_correct_count if h_correct_count else None
        ),
        "route_counts": {
            "local": len(local_routes),
            "L": len(external_routes),
            "other": n - len(local_routes) - len(external_routes),
        },
    }


def paired_bootstrap_difference(
    first: Sequence[bool],
    second: Sequence[bool],
    *,
    n_resamples: int = 10_000,
    random_state: int = 20260823,
) -> dict[str, float]:
    if len(first) != len(second) or not first:
        raise ValueError("pares devem ter o mesmo tamanho positivo")
    first_array = np.asarray(first, dtype=float)
    second_array = np.asarray(second, dtype=float)
    paired_difference = first_array - second_array
    rng = np.random.default_rng(random_state)
    indices = rng.integers(0, len(first), size=(n_resamples, len(first)))
    samples = paired_difference[indices].mean(axis=1)
    low, high = np.quantile(samples, [0.025, 0.975])
    return {
        "difference": float(paired_difference.mean()),
        "ci95_low": float(low),
        "ci95_high": float(high),
    }
