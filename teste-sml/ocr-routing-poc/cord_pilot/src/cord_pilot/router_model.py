from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def _feature_matrix(
    rows: Sequence[Mapping[str, Any]], feature_names: Sequence[str],
) -> np.ndarray:
    return np.asarray([
        [float(row["features"][name]) for name in feature_names]
        for row in rows
    ], dtype=float)


def fit_router(
    rows: Sequence[Mapping[str, Any]], random_state: int = 20260823,
    label_field: str = "oracle_escalate",
) -> dict[str, Any]:
    if not rows:
        raise ValueError("dataset vazio")
    feature_names = sorted(str(name) for name in rows[0]["features"])
    if not feature_names:
        raise ValueError("dataset sem features")
    if any(sorted(str(name) for name in row["features"]) != feature_names for row in rows):
        raise ValueError("feature schema divergente")
    labels = np.asarray([int(row[label_field]) for row in rows], dtype=int)
    if len(set(labels.tolist())) != 2:
        raise ValueError("dataset precisa conter as duas classes do oracle")
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(
            random_state=random_state,
            class_weight="balanced",
            max_iter=1000,
        )),
    ])
    model.fit(_feature_matrix(rows, feature_names), labels)
    return {
        "pipeline": model,
        "feature_names": feature_names,
        "random_state": random_state,
        "label_field": label_field,
    }


def predict_escalation_probability(
    router: Mapping[str, Any], features: Mapping[str, Any],
) -> float:
    feature_names = list(router["feature_names"])
    missing = [name for name in feature_names if name not in features]
    if missing:
        raise ValueError("features ausentes: " + ", ".join(missing))
    matrix = np.asarray([[float(features[name]) for name in feature_names]], dtype=float)
    return float(router["pipeline"].predict_proba(matrix)[0, 1])


def evaluate_threshold(
    rows: Sequence[Mapping[str, Any]],
    probabilities: Sequence[float],
    threshold: float,
) -> dict[str, float]:
    if len(rows) != len(probabilities) or not rows:
        raise ValueError("rows e probabilities devem ter o mesmo tamanho positivo")
    routes_external = [float(probability) >= threshold for probability in probabilities]
    hybrid_correct = [
        bool(row["external_document_complete"])
        if route_external else bool(row["local_document_complete"])
        for row, route_external in zip(rows, routes_external, strict=True)
    ]
    accepted_local = [
        bool(row["local_document_complete"])
        for row, route_external in zip(rows, routes_external, strict=True)
        if not route_external
    ]
    local_errors = sum(not correct for correct in accepted_local)
    n = len(rows)
    escalations = sum(routes_external)
    return {
        "threshold": round(float(threshold), 2),
        "hybrid_quality": sum(hybrid_correct) / n,
        "escalation_rate": escalations / n,
        "local_coverage": len(accepted_local) / n,
        "selective_risk": local_errors / len(accepted_local) if accepted_local else 0.0,
    }


def select_threshold(
    rows: Sequence[Mapping[str, Any]],
    probabilities: Sequence[float],
    q_min: float,
    max_selective_risk: float,
) -> tuple[dict[str, float], list[dict[str, float]]]:
    sweep = [
        evaluate_threshold(rows, probabilities, step / 100)
        for step in range(101)
    ]
    feasible = [
        point for point in sweep
        if point["hybrid_quality"] >= q_min
        and point["selective_risk"] <= max_selective_risk
    ]
    if not feasible:
        raise ValueError("nenhum threshold satisfaz qualidade e risco")
    selected = min(
        feasible,
        key=lambda point: (point["escalation_rate"], -point["threshold"]),
    )
    return selected, sweep


def deployment_threshold_for_coverage(
    scores: Sequence[float], local_coverage: float,
) -> float:
    if not scores or not 0.0 <= local_coverage <= 1.0:
        raise ValueError("scores não vazio e cobertura entre zero e um são obrigatórios")
    ordered = sorted(float(score) for score in scores)
    local_count = round(local_coverage * len(ordered))
    if local_count <= 0:
        return ordered[0]
    if local_count >= len(ordered):
        return float(np.nextafter(ordered[-1], np.inf))
    lower = ordered[local_count - 1]
    upper = ordered[local_count]
    return (lower + upper) / 2 if lower < upper else upper
