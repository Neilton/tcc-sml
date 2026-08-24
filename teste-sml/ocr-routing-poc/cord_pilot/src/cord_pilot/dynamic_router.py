from __future__ import annotations

from typing import Any, Mapping


def decide_route(
    *, score: float, threshold: float, gate_passed: bool, egress_allowed: bool,
) -> dict[str, str]:
    if not gate_passed:
        return {"route": "human", "reason": "structural_gate_failed"}
    if score < threshold:
        return {"route": "local", "reason": "score_below_threshold"}
    if not egress_allowed:
        return {"route": "human", "reason": "egress_forbidden"}
    return {"route": "L", "reason": "score_at_or_above_threshold"}


def make_hybrid_prediction(
    source: Mapping[str, Any], *, route: str,
) -> dict[str, Any]:
    prediction = dict(source)
    prediction["arm"] = "H"
    prediction["source_arm"] = "L" if route == "L" else "S"
    prediction["route"] = route
    return prediction
