from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

CORD_ROOT = Path(__file__).resolve().parents[1]
SRC = CORD_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cord_pilot.router_model import (  # noqa: E402
    deployment_threshold_for_coverage,
    evaluate_threshold,
    fit_router,
    predict_escalation_probability,
    select_threshold,
)


def _atomic_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _quality(rows: list[dict], routed: set[int]) -> float:
    return sum(
        bool(row["external_document_complete"]) if index in routed
        else bool(row["local_document_complete"])
        for index, row in enumerate(rows)
    ) / len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibra e congela o roteador S-L.")
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--random-state", type=int, default=20260823)
    parser.add_argument("--q-min-ratio", type=float, default=0.95)
    parser.add_argument("--max-selective-risk", type=float, default=0.10)
    parser.add_argument(
        "--target", choices=("oracle_benefit", "local_incorrect"),
        default="oracle_benefit",
    )
    args = parser.parse_args()

    rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines()]
    if not rows:
        raise ValueError("dataset vazio")
    feature_names = sorted(rows[0]["features"])
    matrix = np.asarray([
        [float(row["features"][name]) for name in feature_names]
        for row in rows
    ], dtype=float)
    label_field = "oracle_escalate" if args.target == "oracle_benefit" else "local_incorrect"
    if args.target == "local_incorrect":
        for row in rows:
            row[label_field] = int(not bool(row["local_document_complete"]))
    labels = np.asarray([int(row[label_field]) for row in rows], dtype=int)
    if len(set(labels.tolist())) != 2:
        raise ValueError("dataset precisa conter as duas classes do alvo")

    folds = min(5, int(np.bincount(labels).min()))
    splitter = StratifiedKFold(
        n_splits=folds, shuffle=True, random_state=args.random_state,
    )
    estimator = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(
            random_state=args.random_state,
            class_weight="balanced",
            max_iter=1000,
        )),
    ])
    probabilities = cross_val_predict(
        estimator, matrix, labels, cv=splitter, method="predict_proba",
    )[:, 1].tolist()

    always_local_quality = sum(bool(row["local_document_complete"]) for row in rows) / len(rows)
    always_external_quality = sum(bool(row["external_document_complete"]) for row in rows) / len(rows)
    oracle_quality = sum(
        bool(row["local_document_complete"]) or bool(row["external_document_complete"])
        for row in rows
    ) / len(rows)
    q_min = math.floor(always_external_quality * args.q_min_ratio * 100) / 100
    selected, sweep = select_threshold(
        rows, probabilities, q_min=q_min,
        max_selective_risk=args.max_selective_risk,
    )
    routed_indices = {
        index for index, probability in enumerate(probabilities)
        if probability >= selected["threshold"]
    }
    selected_cost = sum(
        float(row["external_cost_usd"])
        for index, row in enumerate(rows) if index in routed_indices
    )
    always_external_cost = sum(float(row["external_cost_usd"]) for row in rows)
    oracle_indices = {index for index, row in enumerate(rows) if int(row["oracle_escalate"]) == 1}
    false_accepts = len(oracle_indices - routed_indices)
    unnecessary = len(routed_indices - oracle_indices)

    complexity_order = sorted(
        range(len(rows)),
        key=lambda index: (
            1.0 - float(rows[index]["features"]["status_success"]),
            1.0 - float(rows[index]["features"]["total_present"]),
            float(rows[index]["features"]["predicted_item_count"]),
            float(rows[index]["features"]["image_aspect_ratio"]),
        ),
        reverse=True,
    )
    complexity_routed = set(complexity_order[:len(routed_indices)])

    random_results = []
    for seed in (20260823, 20260824, 20260825):
        indices = list(range(len(rows)))
        random.Random(seed).shuffle(indices)
        routed = set(indices[:len(routed_indices)])
        random_results.append({"seed": seed, "quality": _quality(rows, routed)})

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    router = fit_router(
        rows, random_state=args.random_state, label_field=label_field,
    )
    final_model_scores = [
        predict_escalation_probability(router, row["features"]) for row in rows
    ]
    deployment_threshold = deployment_threshold_for_coverage(
        final_model_scores, selected["local_coverage"],
    )
    deployment_audit = evaluate_threshold(
        rows, final_model_scores, deployment_threshold,
    )
    router_path = output_dir / "router.joblib"
    joblib.dump(router, router_path)

    config = {
        "status": "frozen_before_final_test",
        "routing_rule": "route_to_L_when_probability_gte_threshold",
        "threshold": deployment_threshold,
        "oof_threshold": selected["threshold"],
        "threshold_mapping": "preserve selected OOF local coverage on final-model score scale",
        "q_min": q_min,
        "q_min_ratio": args.q_min_ratio,
        "max_selective_risk": args.max_selective_risk,
        "random_state": args.random_state,
        "feature_names": feature_names,
        "model_type": "StandardScaler+LogisticRegression(class_weight=balanced)",
        "target": args.target,
        "label_field": label_field,
        "probability_source": f"{folds}-fold stratified out-of-fold calibration",
        "final_model_fit": "all calibration rows after threshold selection",
    }
    metrics = {
        "n_documents": len(rows),
        "target_positive": int(labels.sum()),
        "oracle_positive": sum(int(row["oracle_escalate"]) for row in rows),
        "always_local_quality": always_local_quality,
        "always_external_quality": always_external_quality,
        "oracle_quality": oracle_quality,
        "selected_router": {
            **selected,
            "oof_threshold": selected["threshold"],
            "deployment_threshold": deployment_threshold,
            "deployment_resubstitution_audit": deployment_audit,
            "external_calls": len(routed_indices),
            "no_external_transfer_rate": selected["local_coverage"],
            "estimated_api_cost_usd_on_calibration": selected_cost,
            "cost_reduction_vs_always_external": (
                1.0 - selected_cost / always_external_cost if always_external_cost else 0.0
            ),
            "false_accept_count": false_accepts,
            "unnecessary_escalation_count": unnecessary,
            "quality_gain_recovered_vs_oracle": (
                (selected["hybrid_quality"] - always_local_quality)
                / (oracle_quality - always_local_quality)
                if oracle_quality > always_local_quality else 0.0
            ),
        },
        "baselines": {
            "always_local": {"quality": always_local_quality, "external_calls": 0},
            "always_external": {
                "quality": always_external_quality,
                "external_calls": len(rows),
                "api_cost_usd": always_external_cost,
            },
            "oracle": {"quality": oracle_quality, "external_calls": len(oracle_indices)},
            "complexity_same_budget": {
                "quality": _quality(rows, complexity_routed),
                "external_calls": len(complexity_routed),
            },
            "random_same_budget": random_results,
        },
    }
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": str(args.dataset.resolve()),
        "dataset_sha256": _sha256(args.dataset),
        "router_sha256": _sha256(router_path),
        "config_sha256": None,
        "uses_final_test": False,
        "features_use_gold": False,
        "labels_use_gold_in_calibration_only": True,
    }

    _atomic_json(output_dir / "router_config.json", config)
    manifest["config_sha256"] = _sha256(output_dir / "router_config.json")
    _atomic_json(output_dir / "threshold_sweep.json", sweep)
    _atomic_json(output_dir / "router_calibration_metrics.json", metrics)
    _atomic_json(output_dir / "router_manifest.json", manifest)
    _atomic_json(output_dir / "oof_probabilities.json", [
        {"document_id": row["document_id"], "probability": probability}
        for row, probability in zip(rows, probabilities, strict=True)
    ])
    _atomic_json(output_dir / "deployment_score_audit.json", [
        {"document_id": row["document_id"], "score": score}
        for row, score in zip(rows, final_model_scores, strict=True)
    ])
    print(json.dumps(metrics["selected_router"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
