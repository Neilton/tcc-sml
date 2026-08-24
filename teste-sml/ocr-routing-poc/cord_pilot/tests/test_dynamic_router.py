import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.dynamic_router import decide_route, make_hybrid_prediction


def test_decide_route_keeps_low_risk_prediction_local():
    decision = decide_route(
        score=0.10, threshold=0.22, gate_passed=True, egress_allowed=True,
    )

    assert decision == {"route": "local", "reason": "score_below_threshold"}


def test_decide_route_escalates_high_risk_prediction_when_egress_is_allowed():
    decision = decide_route(
        score=0.30, threshold=0.22, gate_passed=True, egress_allowed=True,
    )

    assert decision == {"route": "L", "reason": "score_at_or_above_threshold"}


def test_decide_route_sends_to_human_when_required_egress_is_forbidden():
    decision = decide_route(
        score=0.30, threshold=0.22, gate_passed=True, egress_allowed=False,
    )

    assert decision == {"route": "human", "reason": "egress_forbidden"}


def test_decide_route_sends_failed_structural_gate_to_human_without_egress():
    decision = decide_route(
        score=0.10, threshold=0.22, gate_passed=False, egress_allowed=False,
    )

    assert decision == {"route": "human", "reason": "structural_gate_failed"}


def test_make_hybrid_prediction_records_source_without_changing_extracted_values():
    local = {
        "document_id": "doc-1",
        "arm": "D",
        "status": "success",
        "parsed_output": {"total": "2.00", "items": []},
        "provenance": {"gold": {"total": {"applicable": False}, "items": []}},
    }

    hybrid = make_hybrid_prediction(local, route="local")

    assert hybrid["arm"] == "H"
    assert hybrid["source_arm"] == "S"
    assert hybrid["parsed_output"] == {"total": "2.00", "items": []}
    assert hybrid["route"] == "local"
