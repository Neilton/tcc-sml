"""External Gemini arm for the same CORD-v1 sample used by local B/C.

This module intentionally lives outside the offline runner. It sends the
document image to OpenRouter, records the provider response metadata without
the API key, and evaluates the returned JSON locally against the pilot schema.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator

from .output_parser import parse_model_json

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import llm_api  # noqa: E402

from .evaluate import evaluate_batch  # noqa: E402
from .local_pilot import load_sample_documents  # noqa: E402
from .sample import ALLOWED_SPLITS  # noqa: E402

DEFAULT_MODEL = "google/gemini-3.7-flash"


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def parse_prediction(raw_output: str, schema: Mapping[str, Any]) -> tuple[Any, str, str | None, str | None]:
    try:
        parsed, output_format = parse_model_json(raw_output)
    except json.JSONDecodeError as exc:
        return None, "invalid_json", str(exc), None
    errors = sorted(Draft202012Validator(schema).iter_errors(parsed), key=lambda error: list(error.path))
    if errors:
        return parsed, "schema_invalid", errors[0].message, output_format
    return parsed, "success", None, output_format


def build_prediction(
    *, document: Mapping[str, Any], response: Mapping[str, Any], schema: Mapping[str, Any],
) -> dict[str, Any]:
    raw_output = str(response.get("output", ""))
    parsed_output, status, error, output_format = parse_prediction(raw_output, schema)
    return {
        "document_id": document["document_id"],
        "arm": "L",
        "status": status,
        "included_in_denominator": True,
        "raw_output": raw_output,
        "parsed_output": parsed_output,
        "output_format": output_format,
        "generation_seconds": float(response.get("latency_ms", 0.0)) / 1000.0,
        "error": error,
        "api": {
            "model": response.get("model"),
            "tokens": response.get("tokens", {}),
            "cost_usd": response.get("cost_usd", 0.0),
            "ttft_ms": response.get("ttft_ms"),
            "tpot_ms": response.get("tpot_ms"),
        },
        "provenance": dict(document["provenance"]),
    }


def generate_external_prediction(
    *, document: Mapping[str, Any], prompt: str, schema: Mapping[str, Any],
    model: str = DEFAULT_MODEL, max_tokens: int = 512,
) -> dict[str, Any]:
    response = llm_api.generate(
        prompt,
        role=llm_api.Roles.CEILING,
        model=model,
        image_bytes=document["image"],
        json_schema=schema,
        max_tokens=max_tokens,
        reasoning_effort=os.getenv("LLM_REASONING_EFFORT", "low"),
    )
    return build_prediction(document=document, response=response, schema=schema)


def _result_payload(
    *, run_id: str, model: str, sample_sha256: str, manifest_sha256: str,
    prompt_sha256: str, schema_sha256: str, predictions: Sequence[Mapping[str, Any]],
    run_status: str, started_at_utc: str,
) -> dict[str, Any]:
    return {
        "pilot_status": "exploratory_preliminary",
        "flow": f"imagem→OpenRouter→{model} multimodal",
        "not_evidence_for": "equivalência final SLM/LLM ou generalização fora do CORD-v1",
        "arm": "L",
        "model": model,
        "run_id": run_id,
        "sample_sha256": sample_sha256,
        "manifest_sha256": manifest_sha256,
        "prompt_sha256": prompt_sha256,
        "schema_sha256": schema_sha256,
        "started_at_utc": started_at_utc,
        "run_status": run_status,
        "external_egress": True,
        "predictions": list(predictions),
        "metrics": evaluate_batch(predictions) if predictions else None,
    }


def run_openrouter_arm(
    *, project_root: Path, run_id: str, sample_path: Path, model: str = DEFAULT_MODEL,
    max_tokens: int = 512, price_in: float | None = None, price_out: float | None = None,
    resume: bool = False, split: str = "validation",
) -> Path:
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    manifest_path = cord_root / "runs" / "2026-08-12-manifest" / "manifest.jsonl"
    raw_root = project_root / "data" / "raw" / "ocr" / "shaip" / "cord-v1"
    prompt_path = cord_root / "prompts" / "extract_total_items_v1.txt"
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    run_dir = cord_root / "runs" / run_id
    output_path = run_dir / "L-results.json"
    metadata_path = run_dir / "L-metadata.json"

    if output_path.exists() and not resume:
        raise FileExistsError(f"resultado já existe; use --resume: {output_path}")

    sample = json.loads(sample_path.read_text(encoding="utf-8"))
    documents = load_sample_documents(
        manifest_path, sample_path, raw_root, expected_split=split,
    )
    prompt = prompt_path.read_text(encoding="utf-8")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    sample_sha256 = hashlib.sha256(sample_path.read_bytes()).hexdigest()
    prompt_sha256 = hashlib.sha256(prompt_path.read_bytes()).hexdigest()
    schema_sha256 = hashlib.sha256(schema_path.read_bytes()).hexdigest()
    started_at_utc = datetime.now(timezone.utc).isoformat()

    if price_in is not None:
        os.environ["PRICE_CEILING_IN"] = str(price_in)
    if price_out is not None:
        os.environ["PRICE_CEILING_OUT"] = str(price_out)

    predictions: list[dict[str, Any]] = []
    if resume and output_path.exists():
        checkpoint = json.loads(output_path.read_text(encoding="utf-8"))
        if checkpoint.get("arm") != "L" or checkpoint.get("model") != model:
            raise ValueError("checkpoint incompatível com braço/modelo solicitado")
        if checkpoint.get("sample_sha256") != sample_sha256:
            raise ValueError("checkpoint usa outra amostra congelada")
        predictions = list(checkpoint.get("predictions", []))
    completed_ids = {str(row["document_id"]) for row in predictions}
    if len(completed_ids) != len(predictions):
        raise ValueError("checkpoint contém document_id duplicado")

    metadata = {
        "run_id": run_id,
        "arm": "L",
        "model": model,
        "status": "running",
        "started_at_utc": started_at_utc,
        "sample": sample,
        "sample_sha256": sample_sha256,
        "manifest_sha256": manifest_sha256,
        "prompt_sha256": prompt_sha256,
        "schema_sha256": schema_sha256,
        "external_egress": True,
        "api_key_recorded": False,
        "max_tokens": max_tokens,
    }
    _write_json(metadata_path, metadata)

    remaining = [document for document in documents if str(document["document_id"]) not in completed_ids]
    for index, document in enumerate(remaining, start=len(predictions) + 1):
        print(f"[L] {index}/{len(documents)} {document['document_id']}", flush=True)
        started = time.perf_counter()
        try:
            row = generate_external_prediction(
                document=document,
                prompt=prompt,
                schema=schema,
                model=model,
                max_tokens=max_tokens,
            )
        except Exception as exc:  # API failures remain visible in the denominator.
            row = {
                "document_id": document["document_id"], "arm": "L", "status": "api_error",
                "included_in_denominator": True, "raw_output": "", "parsed_output": None,
                "generation_seconds": time.perf_counter() - started,
                "error": f"{type(exc).__name__}: {exc}",
                "api": {"model": model, "tokens": {"in": 0, "out": 0}, "cost_usd": 0.0},
                "provenance": dict(document["provenance"]),
            }
        predictions.append(row)
        _write_json(output_path, _result_payload(
            run_id=run_id, model=model, sample_sha256=sample_sha256,
            manifest_sha256=manifest_sha256, prompt_sha256=prompt_sha256,
            schema_sha256=schema_sha256, predictions=predictions,
            run_status="running", started_at_utc=started_at_utc,
        ))

    _write_json(output_path, _result_payload(
        run_id=run_id, model=model, sample_sha256=sample_sha256,
        manifest_sha256=manifest_sha256, prompt_sha256=prompt_sha256,
        schema_sha256=schema_sha256, predictions=predictions,
        run_status="complete", started_at_utc=started_at_utc,
    ))
    metadata.update({
        "status": "complete",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
    })
    _write_json(metadata_path, metadata)
    return output_path


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Executa o braço L multimodal via OpenRouter.")
    parser.add_argument("--project-root", type=Path, default=ROOT)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--sample-path", type=Path, required=True)
    parser.add_argument("--split", choices=ALLOWED_SPLITS, default="validation")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--price-in", type=float)
    parser.add_argument("--price-out", type=float)
    parser.add_argument("--resume", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    output = run_openrouter_arm(
        project_root=args.project_root.resolve(), run_id=args.run_id,
        sample_path=args.sample_path.resolve(), model=args.model,
        max_tokens=args.max_tokens, price_in=args.price_in,
        price_out=args.price_out, resume=args.resume, split=args.split,
    )
    print(f"[L] complete results={output}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
