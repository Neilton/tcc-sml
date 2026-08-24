from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib

CORD_ROOT = Path(__file__).resolve().parents[1]
SRC = CORD_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cord_pilot.dynamic_router import decide_route, make_hybrid_prediction  # noqa: E402
from cord_pilot.evaluate import evaluate_batch  # noqa: E402
from cord_pilot.local_pilot import load_sample_documents  # noqa: E402
from cord_pilot.openrouter_pilot import DEFAULT_MODEL, generate_external_prediction  # noqa: E402
from cord_pilot.router import build_features  # noqa: E402
from cord_pilot.router_model import predict_escalation_probability  # noqa: E402


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _atomic_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Executa H com roteador S-L congelado.")
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--local-results", type=Path, required=True)
    parser.add_argument("--sample-path", type=Path, required=True)
    parser.add_argument("--router", type=Path, required=True)
    parser.add_argument("--router-config", type=Path, required=True)
    parser.add_argument(
        "--external-results-cache", type=Path,
        help="replay pareado de saídas L reais; evita chamadas duplicadas",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--egress-allowed", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    project_root = args.project_root.resolve()
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    manifest_path = cord_root / "runs" / "2026-08-12-manifest" / "manifest.jsonl"
    raw_root = project_root / "data" / "raw" / "ocr" / "shaip" / "cord-v1"
    prompt_path = cord_root / "prompts" / "extract_total_items_v1.txt"
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    run_dir = cord_root / "runs" / args.run_id
    result_path = run_dir / "H-results.json"
    metrics_path = run_dir / "H-metrics.json"
    decisions_path = run_dir / "routing_decisions.jsonl"
    metadata_path = run_dir / "H-metadata.json"
    if result_path.exists() and not args.resume:
        raise FileExistsError(f"resultado já existe; use --resume: {result_path}")

    sample = json.loads(args.sample_path.read_text(encoding="utf-8"))
    split = str(sample["split"])
    documents = load_sample_documents(
        manifest_path, args.sample_path, raw_root, expected_split=split,
    )
    local_payload = json.loads(args.local_results.read_text(encoding="utf-8"))
    local_by_id = {
        str(row["document_id"]): row for row in local_payload["predictions"]
    }
    if len(local_by_id) != len(local_payload["predictions"]):
        raise ValueError("S contém document_id duplicado")
    expected_ids = [str(document["document_id"]) for document in documents]
    if set(expected_ids) != set(local_by_id):
        raise ValueError("S e sample não contêm o mesmo conjunto de document_id")
    external_by_id: dict[str, dict[str, Any]] = {}
    if args.external_results_cache is not None:
        external_payload = json.loads(args.external_results_cache.read_text(encoding="utf-8"))
        external_by_id = {
            str(row["document_id"]): row for row in external_payload["predictions"]
        }
        if len(external_by_id) != len(external_payload["predictions"]):
            raise ValueError("cache L contém document_id duplicado")
        if set(expected_ids) != set(external_by_id):
            raise ValueError("cache L e sample não contêm o mesmo conjunto de document_id")

    router = joblib.load(args.router)
    config = json.loads(args.router_config.read_text(encoding="utf-8"))
    threshold = float(config["threshold"])
    prompt = prompt_path.read_text(encoding="utf-8")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    predictions: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []
    if args.resume and result_path.exists():
        checkpoint = json.loads(result_path.read_text(encoding="utf-8"))
        predictions = list(checkpoint.get("predictions", []))
        if decisions_path.exists():
            decisions = [
                json.loads(line) for line in decisions_path.read_text(encoding="utf-8").splitlines()
            ]
    completed_ids = {str(row["document_id"]) for row in predictions}
    if len(completed_ids) != len(predictions):
        raise ValueError("checkpoint H contém document_id duplicado")

    started_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "run_id": args.run_id,
        "arm": "H",
        "status": "running",
        "started_at_utc": started_at,
        "split": split,
        "sample_sha256": _sha256(args.sample_path),
        "local_results_sha256": _sha256(args.local_results),
        "router_sha256": _sha256(args.router),
        "router_config_sha256": _sha256(args.router_config),
        "threshold": threshold,
        "model": args.model,
        "max_tokens": args.max_tokens,
        "egress_allowed": args.egress_allowed,
        "api_key_recorded": False,
        "routing_uses_gold": False,
        "execution_mode": "offline_replay" if external_by_id else "live_selective_calls",
        "external_results_cache_sha256": (
            _sha256(args.external_results_cache) if args.external_results_cache else None
        ),
    }
    _atomic_json(metadata_path, metadata)

    for index, document in enumerate(documents, start=1):
        document_id = str(document["document_id"])
        if document_id in completed_ids:
            continue
        local = local_by_id[document_id]
        features = build_features(local)
        score = predict_escalation_probability(router, features)
        gate_passed = local.get("status") == "success" and isinstance(local.get("parsed_output"), dict)
        decision = decide_route(
            score=score,
            threshold=threshold,
            gate_passed=gate_passed,
            egress_allowed=args.egress_allowed,
        )
        started = time.perf_counter()
        api_cost = 0.0
        if decision["route"] == "local":
            prediction = make_hybrid_prediction(local, route="local")
        elif decision["route"] == "L":
            if external_by_id:
                external = external_by_id[document_id]
            else:
                try:
                    external = generate_external_prediction(
                        document=document,
                        prompt=prompt,
                        schema=schema,
                        model=args.model,
                        max_tokens=args.max_tokens,
                    )
                except Exception as exc:
                    external = {
                        "document_id": document_id,
                        "arm": "L",
                        "status": "api_error",
                        "included_in_denominator": True,
                        "raw_output": "",
                        "parsed_output": None,
                        "generation_seconds": time.perf_counter() - started,
                        "error": f"{type(exc).__name__}: {exc}",
                        "api": {"model": args.model, "tokens": {"in": 0, "out": 0}, "cost_usd": 0.0},
                        "provenance": dict(document["provenance"]),
                    }
            prediction = make_hybrid_prediction(external, route="L")
            api_cost = float((external.get("api") or {}).get("cost_usd") or 0.0)
        else:
            prediction = make_hybrid_prediction(local, route="human")
            prediction["status"] = "human_review_required"
            prediction["included_in_denominator"] = True

        predictions.append(prediction)
        decisions.append({
            "document_id": document_id,
            "score": score,
            "threshold": threshold,
            "features": features,
            "route": decision["route"],
            "reason": decision["reason"],
            "api_cost_usd": api_cost,
            "external_execution": (
                "replay" if decision["route"] == "L" and external_by_id
                else "live" if decision["route"] == "L" else "none"
            ),
            "decision_seconds": time.perf_counter() - started,
            "router_sha256": metadata["router_sha256"],
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        })
        payload = {
            "run_id": args.run_id,
            "arm": "H",
            "run_status": "running",
            "sample_sha256": metadata["sample_sha256"],
            "router_sha256": metadata["router_sha256"],
            "predictions": predictions,
        }
        _atomic_json(result_path, payload)
        _atomic_jsonl(decisions_path, decisions)
        print(
            f"[H] {index}/{len(documents)} {document_id} route={decision['route']} "
            f"score={score:.4f} status={prediction['status']}",
            flush=True,
        )

    metrics = evaluate_batch(predictions)
    metrics["routing"] = {
        "local": sum(row["route"] == "local" for row in decisions),
        "L": sum(row["route"] == "L" for row in decisions),
        "human": sum(row["route"] == "human" for row in decisions),
        "api_cost_usd": sum(float(row["api_cost_usd"]) for row in decisions),
    }
    _atomic_json(metrics_path, metrics)
    _atomic_json(result_path, {
        "run_id": args.run_id,
        "arm": "H",
        "run_status": "complete",
        "sample_sha256": metadata["sample_sha256"],
        "router_sha256": metadata["router_sha256"],
        "predictions": predictions,
        "metrics": metrics,
    })
    metadata.update({
        "status": "complete",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": _sha256(result_path),
        "metrics_sha256": _sha256(metrics_path),
        "decisions_sha256": _sha256(decisions_path),
    })
    _atomic_json(metadata_path, metadata)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
