import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.router_metrics import compare_routed_predictions, paired_bootstrap_difference


def test_compare_routed_predictions_calculates_quality_risk_cost_and_oracle():
    local = [
        {"document_id": "a", "document_complete": True},
        {"document_id": "b", "document_complete": True},
        {"document_id": "c", "document_complete": False},
        {"document_id": "d", "document_complete": False},
    ]
    external = [
        {"document_id": "a", "document_complete": True},
        {"document_id": "b", "document_complete": False},
        {"document_id": "c", "document_complete": True},
        {"document_id": "d", "document_complete": False},
    ]
    hybrid = [
        {"document_id": "a", "document_complete": True, "route": "local"},
        {"document_id": "b", "document_complete": False, "route": "L", "api": {"cost_usd": 0.01}},
        {"document_id": "c", "document_complete": True, "route": "L", "api": {"cost_usd": 0.01}},
        {"document_id": "d", "document_complete": False, "route": "local"},
    ]

    result = compare_routed_predictions(local, external, hybrid)

    assert result["n_documents"] == 4
    assert result["quality"] == {"S": 0.5, "L": 0.5, "H": 0.5, "oracle": 0.75}
    assert result["local_coverage"] == 0.5
    assert result["selective_risk"] == 0.5
    assert result["false_accept_rate"] == 0.5
    assert result["unnecessary_escalation_rate"] == 0.5
    assert result["quality_gain_recovered"] == 0.0
    assert result["api_cost_usd"] == 0.02
    assert result["api_cost_per_document_usd"] == 0.005
    assert result["api_cost_per_correct_document_usd"] == 0.01


def test_paired_bootstrap_difference_is_deterministic_and_zero_for_identical_pairs():
    result = paired_bootstrap_difference(
        [True, False, True, False],
        [True, False, True, False],
        n_resamples=500,
        random_state=20260823,
    )

    assert result == {"difference": 0.0, "ci95_low": 0.0, "ci95_high": 0.0}
