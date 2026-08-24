from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from cord_pilot.batch import execute_batch_arm
from cord_pilot.external_validation import evaluate_external_total, load_external_documents
from cord_pilot.model_contract import build_arm_configs
from cord_pilot.real_runtime import RealCudaRuntime


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    temporary.replace(path)


def _positive(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("deve ser positivo")
    return parsed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validação externa do total no SROIE/InvoicesReceiptsPT.")
    parser.add_argument("--dataset", choices=("sroie", "invoices_receipts_pt"), required=True)
    parser.add_argument("--size", type=_positive, default=100)
    parser.add_argument("--seed", type=int, default=20260822)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--base-path", type=Path)
    parser.add_argument("--adapter-path", type=Path)
    parser.add_argument("--prompt-path", type=Path)
    parser.add_argument("--resize-width", type=_positive)
    parser.add_argument("--resume", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    project_root = args.project_root.resolve()
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    raw_root = project_root / "data" / "raw"
    run_dir = cord_root / "runs" / args.run_id
    sample_path = run_dir / "validation-sample.json"
    result_path = run_dir / "D-results.json"
    metrics_path = run_dir / "D-metrics.json"
    metadata_path = run_dir / "D-metadata.json"
    prompt_path = (args.prompt_path or cord_root / "prompts" / "extract_total_items_v1.txt").resolve()
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    base_path = args.base_path or Path.home() / ".cache" / "huggingface" / "hub" / "models--unsloth--Qwen3-VL-4B-Instruct-unsloth-bnb-4bit" / "snapshots" / "24b9da6f9f8fddac102e2240fa0d073f98c65b75"
    adapter_path = args.adapter_path or project_root / "adapters" / "qwen3-vl-cord-v1-total-items"
    if result_path.exists() and not args.resume:
        raise FileExistsError(f"resultado já existe; use --resume: {result_path}")
    if not base_path.is_dir() or not adapter_path.is_dir():
        raise FileNotFoundError(f"base/adapter ausente: {base_path} / {adapter_path}")
    if sample_path.exists():
        saved = json.loads(sample_path.read_text(encoding="utf-8"))
        if saved.get("dataset") != args.dataset or int(saved.get("size")) != args.size or int(saved.get("seed")) != args.seed:
            raise ValueError("amostra existente tem dataset/size/seed diferentes")
    documents, inventory = load_external_documents(args.dataset, raw_root=raw_root, size=args.size, seed=args.seed)
    sample = {"dataset": args.dataset, "split": inventory["split"], "size": args.size, "seed": args.seed, "document_ids": [doc["document_id"] for doc in documents], "source_records": inventory["source_records"]}
    _write_json(sample_path, sample)
    sample["sample_sha256"] = hashlib.sha256(sample_path.read_bytes()).hexdigest()
    prompt = prompt_path.read_text(encoding="utf-8")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    config = build_arm_configs(base_path, adapter_path, prompt_path)["D"]
    manifest_path = project_root / "data" / "raw" / "MANIFEST.json"
    metadata = {
        "run_id": args.run_id, "dataset": args.dataset, "arm": "D", "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(), "protocol": "external_total_only_v1",
        "inventory": inventory, "sample": sample,
        "raw_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest() if manifest_path.is_file() else None,
        "prompt_path": str(prompt_path), "prompt_sha256": hashlib.sha256(prompt_path.read_bytes()).hexdigest(),
        "schema_sha256": hashlib.sha256(schema_path.read_bytes()).hexdigest(), "model": asdict(config),
        "image_preprocessing": {"mode": "max_width_lanczos" if args.resize_width is not None else "none", "max_width": args.resize_width},
        "offline_only": True, "external_data_used_for_training": False,
        "comparability_note": "métrica externa de total; não é comparação direta com os itens/menu do CORD-v1",
    }
    _write_json(metadata_path, metadata)
    runtime = RealCudaRuntime("D", resize_width=args.resize_width)

    def report(completed: int, total: int, prediction: Mapping[str, Any]) -> None:
        print(f"[D/{args.dataset}] {completed}/{total} {prediction['document_id']} status={prediction['status']} generation_seconds={prediction['generation_seconds']:.3f}", flush=True)

    result = execute_batch_arm(
        arm="D", config=config, runtime=runtime, documents=documents, prompt=prompt,
        schema=schema, output_path=result_path, resume=args.resume, progress=report,
    )
    metrics = evaluate_external_total(result["predictions"])
    _write_json(metrics_path, metrics)
    metadata.update({"status": "complete", "completed_at_utc": datetime.now(timezone.utc).isoformat(), "result_sha256": hashlib.sha256(result_path.read_bytes()).hexdigest(), "metrics_sha256": hashlib.sha256(metrics_path.read_bytes()).hexdigest()})
    _write_json(metadata_path, metadata)
    print(f"[D/{args.dataset}] complete results={result_path} metrics={metrics_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
