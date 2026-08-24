from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import pyarrow.parquet as pq

from .batch import execute_batch_arm
from .evaluate import evaluate_batch
from .model_contract import build_arm_configs
from .preflight import PreflightError, validate_embedded_image
from .real_runtime import RealCudaRuntime
from .sample import ALLOWED_SPLITS, freeze_sample


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _safe_parquet_path(raw_root: Path, relative: str) -> Path:
    root = raw_root.resolve()
    path = (root / relative).resolve()
    if root not in path.parents:
        raise PreflightError("parquet_relpath fora do raw_root")
    return path


def load_sample_documents(
    manifest_path: Path, sample_path: Path, raw_root: Path,
    expected_split: str | None = None,
) -> list[dict[str, Any]]:
    sample = json.loads(sample_path.read_text(encoding="utf-8"))
    sample_split = str(sample.get("split", expected_split or "validation"))
    if sample_split not in ALLOWED_SPLITS:
        raise PreflightError(f"sample contém split inválido: {sample_split}")
    if expected_split is not None and sample_split != expected_split:
        raise PreflightError(
            f"sample usa split {sample_split}, esperado {expected_split}"
        )
    selected_ids = [str(value) for value in sample["document_ids"]]
    if len(selected_ids) != len(set(selected_ids)):
        raise PreflightError("sample contém document_id duplicado")

    selected = set(selected_ids)
    rows_by_id: dict[str, Mapping[str, Any]] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        document_id = str(row["document_id"])
        if document_id in selected:
            rows_by_id[document_id] = row
    missing = [document_id for document_id in selected_ids if document_id not in rows_by_id]
    if missing:
        raise PreflightError("document_id fora do manifesto: " + ", ".join(missing))

    grouped: dict[tuple[Path, int], list[tuple[int, Mapping[str, Any]]]] = defaultdict(list)
    for position, document_id in enumerate(selected_ids):
        row = rows_by_id[document_id]
        if not bool(row["eligible"]) or str(row["original_split"]) != sample_split:
            raise PreflightError(f"documento fora do split {sample_split} elegível: {document_id}")
        path = _safe_parquet_path(raw_root, str(row["parquet_relpath"]))
        grouped[(path, int(row["row_group"]))].append((position, row))

    documents: list[dict[str, Any] | None] = [None] * len(selected_ids)
    for (path, row_group), entries in grouped.items():
        table = pq.ParquetFile(path).read_row_group(row_group, columns=["image"])
        for position, row in entries:
            offset = int(row["row_offset"])
            if offset < 0 or offset >= table.num_rows:
                raise PreflightError("row_offset fora do row_group")
            image = table["image"][offset].as_py()["bytes"]
            if not isinstance(image, bytes):
                raise PreflightError(f"imagem embutida ausente: {row['document_id']}")
            digest = hashlib.sha256(image).hexdigest()
            if digest != str(row["image_sha256"]):
                raise PreflightError(f"hash da imagem divergente: {row['document_id']}")
            validate_embedded_image(image)
            documents[position] = {
                "document_id": str(row["document_id"]),
                "image": image,
                "provenance": {
                    "image_sha256": digest,
                    "gold": row["normalized_gold"],
                    "gold_ref": row["gold_ref"],
                    "source": row["source"],
                    "split": row["original_split"],
                    "parquet_relpath": row["parquet_relpath"],
                    "row_group": row["row_group"],
                    "row_offset": row["row_offset"],
                },
            }
    return [document for document in documents if document is not None]


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("deve ser positivo")
    return parsed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Executa o piloto local B/C/D do CORD-v1 com checkpoint.")
    parser.add_argument("--arm", choices=("B", "C", "D"), required=True)
    parser.add_argument("--size", type=int, default=1)
    parser.add_argument("--seed", type=int, default=20260816)
    parser.add_argument("--split", choices=ALLOWED_SPLITS, default="validation")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--base-path", type=Path)
    parser.add_argument("--adapter-path", type=Path)
    parser.add_argument(
        "--prompt-path", type=Path,
        help="caminho para o prompt; caminhos relativos são resolvidos a partir de --project-root",
    )
    parser.add_argument(
        "--resize-width", type=_positive_int,
        help="reduz imagens mais largas que este limite, preservando proporção",
    )
    parser.add_argument("--resume", action="store_true")
    return parser


def _sample_for_run(
    manifest: Path, sample_path: Path, size: int, seed: int, split: str,
) -> dict[str, Any]:
    if size < 1:
        raise ValueError("--size deve ser positivo")
    if sample_path.exists():
        sample = json.loads(sample_path.read_text(encoding="utf-8"))
        if (
            int(sample["seed"]) != seed
            or int(sample["size"]) != size
            or str(sample.get("split", "validation")) != split
        ):
            raise ValueError("sample existente tem split/size/seed diferentes")
        sample["sample_sha256"] = hashlib.sha256(sample_path.read_bytes()).hexdigest()
        return sample
    sample = freeze_sample(manifest, sample_path, size=size, seed=seed, split=split)
    if int(sample["size"]) != size:
        raise ValueError(
            f"split {split} elegível insuficiente: solicitado {size}, obtido {sample['size']}"
        )
    return sample


def _resolve_prompt_path(project_root: Path, explicit_path: Path | None) -> Path:
    default_path = project_root / "ocr-routing-poc" / "cord_pilot" / "prompts" / "extract_total_items_v1.txt"
    candidate = explicit_path or default_path
    if not candidate.is_absolute():
        candidate = project_root / candidate
    candidate = candidate.resolve()
    if not candidate.is_file():
        raise FileNotFoundError(f"prompt não encontrado: {candidate}")
    return candidate


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    project_root = args.project_root.resolve()
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    manifest = cord_root / "runs" / "2026-08-12-manifest" / "manifest.jsonl"
    raw_root = project_root / "data" / "raw" / "ocr" / "shaip" / "cord-v1"
    prompt_path = _resolve_prompt_path(project_root, args.prompt_path)
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    run_dir = cord_root / "runs" / args.run_id
    sample_path = run_dir / f"{args.split}-sample.json"
    result_path = run_dir / f"{args.arm}-results.json"
    metrics_path = run_dir / f"{args.arm}-metrics.json"
    metadata_path = run_dir / f"{args.arm}-metadata.json"
    if result_path.exists() and not args.resume:
        raise FileExistsError(f"resultado já existe; use --resume: {result_path}")

    base_path = args.base_path or (
        Path.home() / ".cache" / "huggingface" / "hub"
        / "models--unsloth--Qwen3-VL-4B-Instruct-unsloth-bnb-4bit"
        / "snapshots" / "24b9da6f9f8fddac102e2240fa0d073f98c65b75"
    )
    adapter_path = args.adapter_path or (
        project_root / "adapters" / (
            "qwen3-vl-cord-v1-total-items" if args.arm == "D" else "qwen3-vl-tcc-4b"
        )
    )
    if not base_path.is_dir():
        raise FileNotFoundError(f"snapshot base não encontrado: {base_path}")
    if args.arm in {"C", "D"} and not adapter_path.is_dir():
        raise FileNotFoundError(f"adapter não encontrado: {adapter_path}")

    sample = _sample_for_run(manifest, sample_path, args.size, args.seed, args.split)
    documents = load_sample_documents(
        manifest, sample_path, raw_root, expected_split=args.split,
    )
    prompt = prompt_path.read_text(encoding="utf-8")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    config = build_arm_configs(base_path, adapter_path, prompt_path)[args.arm]
    metadata = {
        "run_id": args.run_id,
        "arm": args.arm,
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": [sys.executable, "-m", "cord_pilot.local_pilot", *(argv or sys.argv[1:])],
        "sample": sample,
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "prompt_path": str(prompt_path),
        "prompt_sha256": hashlib.sha256(prompt_path.read_bytes()).hexdigest(),
        "schema_sha256": hashlib.sha256(schema_path.read_bytes()).hexdigest(),
        "model": asdict(config),
        "image_preprocessing": {
            "mode": "max_width_lanczos" if args.resize_width is not None else "none",
            "max_width": args.resize_width,
        },
        "offline_only": True,
    }
    _write_json(metadata_path, metadata)

    runtime = RealCudaRuntime(args.arm, resize_width=args.resize_width)

    def report(completed: int, total: int, prediction: Mapping[str, Any]) -> None:
        print(
            f"[{args.arm}] {completed}/{total} {prediction['document_id']} "
            f"status={prediction['status']} generation_seconds={prediction['generation_seconds']:.3f}",
            flush=True,
        )

    result = execute_batch_arm(
        arm=args.arm, config=config, runtime=runtime, documents=documents,
        prompt=prompt, schema=schema, output_path=result_path,
        resume=args.resume, progress=report,
    )
    metrics = evaluate_batch(result["predictions"])
    _write_json(metrics_path, metrics)
    metadata.update({
        "status": "complete",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": hashlib.sha256(result_path.read_bytes()).hexdigest(),
        "metrics_sha256": hashlib.sha256(metrics_path.read_bytes()).hexdigest(),
    })
    _write_json(metadata_path, metadata)
    print(f"[{args.arm}] complete results={result_path} metrics={metrics_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
