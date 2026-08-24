import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.router_model import (
    deployment_threshold_for_coverage,
    fit_router,
    predict_escalation_probability,
    select_threshold,
)


def _rows():
    return [
        {"features": {"a": 0.0, "b": 0.0}, "oracle_escalate": 0},
        {"features": {"a": 0.2, "b": 1.0}, "oracle_escalate": 0},
        {"features": {"a": 0.8, "b": 0.0}, "oracle_escalate": 1},
        {"features": {"a": 1.0, "b": 1.0}, "oracle_escalate": 1},
    ]


def test_fit_router_is_deterministic_and_returns_bounded_probability():
    first = fit_router(_rows(), random_state=20260823)
    second = fit_router(_rows(), random_state=20260823)

    first_probability = predict_escalation_probability(first, {"a": 0.7, "b": 0.5})
    second_probability = predict_escalation_probability(second, {"a": 0.7, "b": 0.5})

    assert 0.0 <= first_probability <= 1.0
    assert first_probability == pytest.approx(second_probability)
    assert first["feature_names"] == ["a", "b"]


def test_fit_router_rejects_dataset_without_both_oracle_classes():
    with pytest.raises(ValueError, match="duas classes"):
        fit_router([
            {"features": {"a": 0.0}, "oracle_escalate": 0},
            {"features": {"a": 1.0}, "oracle_escalate": 0},
        ])


def test_fit_router_can_train_a_named_acceptor_label():
    rows = [
        {"features": {"a": 0.0}, "local_incorrect": 0},
        {"features": {"a": 0.2}, "local_incorrect": 0},
        {"features": {"a": 0.8}, "local_incorrect": 1},
        {"features": {"a": 1.0}, "local_incorrect": 1},
    ]

    router = fit_router(rows, random_state=20260823, label_field="local_incorrect")

    assert router["label_field"] == "local_incorrect"
    assert predict_escalation_probability(router, {"a": 0.9}) > 0.5


def test_select_threshold_minimizes_escalation_under_quality_and_risk_guards():
    rows = [
        {"local_document_complete": True, "external_document_complete": True},
        {"local_document_complete": True, "external_document_complete": True},
        {"local_document_complete": False, "external_document_complete": True},
        {"local_document_complete": False, "external_document_complete": True},
    ]

    selected, sweep = select_threshold(
        rows,
        probabilities=[0.1, 0.2, 0.8, 0.9],
        q_min=0.75,
        max_selective_risk=0.0,
    )

    assert selected["threshold"] == pytest.approx(0.8)
    assert selected["hybrid_quality"] == 1.0
    assert selected["escalation_rate"] == 0.5
    assert selected["local_coverage"] == 0.5
    assert selected["selective_risk"] == 0.0
    assert len(sweep) == 101


def test_deployment_threshold_preserves_selected_local_coverage_on_final_score_scale():
    threshold = deployment_threshold_for_coverage(
        scores=[0.2, 0.3, 0.8, 0.9], local_coverage=0.5,
    )

    assert threshold == pytest.approx(0.55)
    assert sum(score < threshold for score in [0.2, 0.3, 0.8, 0.9]) == 2
