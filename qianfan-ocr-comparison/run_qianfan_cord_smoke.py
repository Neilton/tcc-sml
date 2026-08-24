from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator


MODEL_ID = "baidu/Qianfan-OCR"
ARM = "QF"
MAX_NEW_TOKENS = 512


def _import_cord_modules(project_root: Path) -> tuple[Any, Any]:
    source_root = project_root / "ocr-routing-poc" / "cord_pilot" / "src"
    if not source_root.is_dir():
        raise FileNotFoundError(f"fonte CORD não encontrada: {source_root}")
    sys.path.insert(0, str(source_root))
    from cord_pilot.evaluate import evaluate_batch
    from cord_pilot.local_pilot import load_sample_documents

    return evaluate_batch, load_sample_documents


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _default_project_root() -> Path:
    return Path(__file__).resolve().parents[1] / "teste-sml"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Executa Qianfan-OCR no smoke CORD-v1 congelado."
    )
    parser.add_argument("--project-root", type=Path, default=_default_project_root())
    parser.add_argument("--size", type=int, choices=(5, 100), default=5)
    parser.add_argument(
        "--split",
        choices=("validation", "test"),
        default="validation",
    )
    parser.add_argument("--run-id")
    parser.add_argument(
        "--model-path",
        type=Path,
        default=Path(__file__).resolve().parent / "models" / "Qianfan-OCR",
    )
    parser.add_argument("--resume", action="store_true")
    return parser


def sample_source_for_size(cord_root: Path, size: int) -> Path:
    """Return the pre-existing paired sample for the requested validation size."""
    run_by_size = {
        5: "2026-08-23-cord-qwen3vl8b-base-diagnostic-n5",
        100: "2026-08-22-cord-all796-validation-n100",
    }
    try:
        run_id = run_by_size[size]
    except KeyError as exc:
        raise ValueError(f"sample congelado não definido para N={size}") from exc
    return cord_root / "runs" / run_id / "validation-sample.json"


def sample_source_for_split(cord_root: Path, *, size: int, split: str) -> Path:
    """Resolve a frozen paired sample without creating or reshuffling it."""
    if split == "validation":
        return sample_source_for_size(cord_root, size)
    if split == "test" and size == 100:
        return (
            cord_root
            / "runs"
            / "2026-08-23-final-test-s-n100"
            / "test-sample.json"
        )
    raise ValueError(f"sample congelado não definido para split={split}, N={size}")


def build_transformers_messages(*, image: Any, prompt: str) -> list[dict[str, Any]]:
    """Build the official Qianfan-OCR multimodal chat message."""
    return [{
        "role": "user",
        "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": prompt},
        ],
    }]


def extract_json_payload(raw_output: str) -> tuple[str, str]:
    """Extract only model-native JSON wrappers; never repair or rewrite content."""
    stripped = raw_output.strip()
    fence = re.fullmatch(r"```(?:json)?\s*\n?(.*?)\n?```", stripped, flags=re.DOTALL)
    if fence:
        return fence.group(1).strip(), "markdown_json_fence"
    thinking = re.fullmatch(
        r"<think>.*?</think>\s*(\{.*\})",
        stripped,
        flags=re.DOTALL,
    )
    if thinking:
        return thinking.group(1).strip(), "thinking_then_direct_json"
    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped, "direct_json"
    raise ValueError("a saída não contém um JSON isolado")


def build_prediction(
    *,
    document: Mapping[str, Any],
    raw_output: str,
    schema: Mapping[str, Any],
    generation_seconds: float,
) -> dict[str, Any]:
    """Convert one raw model output into the frozen CORD prediction contract."""
    parsed: Any = None
    output_format: str | None = None
    status = "success"
    error: str | None = None
    try:
        json_output, output_format = extract_json_payload(raw_output)
        parsed = json.loads(json_output)
        schema_errors = list(Draft202012Validator(schema).iter_errors(parsed))
        if schema_errors:
            status = "schema_invalid"
            error = schema_errors[0].message
    except (json.JSONDecodeError, ValueError) as exc:
        status = "invalid_json"
        error = str(exc)
    return {
        "document_id": str(document["document_id"]),
        "arm": ARM,
        "status": status,
        "included_in_denominator": True,
        "raw_output": raw_output,
        "parsed_output": parsed,
        "output_format": output_format,
        "generation_seconds": generation_seconds,
        "error": error,
        "provenance": dict(document["provenance"]),
    }


def load_local_qianfan(model_path: Path) -> tuple[Any, Any, Any]:
    """Load Qianfan-OCR through the official BF16 Transformers path."""
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    processor = AutoProcessor.from_pretrained(
        model_path,
        local_files_only=True,
        fix_mistral_regex=True,
    )
    model = AutoModelForImageTextToText.from_pretrained(
        model_path,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        local_files_only=True,
    ).eval()
    return model, processor, torch


def generate_with_transformers(
    *,
    model: Any,
    processor: Any,
    torch_module: Any,
    image_bytes: bytes,
    prompt: str,
    max_tokens: int,
) -> str:
    """Generate once, deterministically, without a repair pass."""
    from PIL import Image

    with Image.open(BytesIO(image_bytes)) as opened:
        image = opened.convert("RGB")
    messages = build_transformers_messages(image=image, prompt=prompt)
    inputs = processor.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
        enable_thinking=False,
    ).to(model.device)
    inputs.pop("token_type_ids", None)
    with torch_module.inference_mode():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=False,
        )
    generated_ids = output_ids[:, inputs["input_ids"].shape[1]:]
    return processor.batch_decode(generated_ids, skip_special_tokens=True)[0]


def _result_payload(
    *, predictions: list[dict[str, Any]], run_status: str,
) -> dict[str, Any]:
    return {
        "pilot_status": "exploratory_preliminary",
        "flow": "imagem→Qianfan-OCR local multimodal",
        "not_evidence_for": "OCR textual→SLM",
        "arm": ARM,
        "run_status": run_status,
        "predictions": predictions,
        "execution_language": (
            "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU"
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    project_root = args.project_root.resolve()
    model_path = args.model_path.resolve()
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    run_id = args.run_id or (
        "2026-08-23-qianfan-ocr-cord-test-n100-bf16"
        if args.split == "test"
        else (
            "2026-08-23-qianfan-ocr-cord-smoke-n5-bf16"
            if args.size == 5
            else "2026-08-23-qianfan-ocr-cord-validation-n100-bf16"
        )
    )
    manifest_path = cord_root / "runs" / "2026-08-12-manifest" / "manifest.jsonl"
    raw_root = project_root / "data" / "raw" / "ocr" / "shaip" / "cord-v1"
    source_sample = sample_source_for_split(
        cord_root,
        size=args.size,
        split=args.split,
    )
    prompt_path = cord_root / "prompts" / "extract_total_items_v1.txt"
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    run_dir = Path(__file__).resolve().parent / "runs" / run_id
    result_path = run_dir / f"{ARM}-results.json"
    metrics_path = run_dir / f"{ARM}-metrics.json"
    metadata_path = run_dir / f"{ARM}-metadata.json"
    sample_path = run_dir / source_sample.name
    for required in (
        manifest_path,
        raw_root,
        source_sample,
        prompt_path,
        schema_path,
        model_path,
    ):
        if not required.exists():
            raise FileNotFoundError(f"entrada necessária não encontrada: {required}")
    if result_path.exists() and not args.resume:
        raise FileExistsError(f"resultado já existe; use --resume: {result_path}")
    run_dir.mkdir(parents=True, exist_ok=True)
    if not sample_path.exists():
        shutil.copyfile(source_sample, sample_path)
    elif sample_path.read_bytes() != source_sample.read_bytes():
        raise ValueError("o sample do run não corresponde ao sample congelado")

    evaluate_batch, load_sample_documents = _import_cord_modules(project_root)
    documents = load_sample_documents(manifest_path, sample_path, raw_root)
    prompt = prompt_path.read_text(encoding="utf-8")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    predictions: list[dict[str, Any]] = []
    if args.resume and result_path.exists():
        checkpoint = json.loads(result_path.read_text(encoding="utf-8"))
        predictions = list(checkpoint.get("predictions", []))
    completed_ids = {str(row["document_id"]) for row in predictions}
    if len(completed_ids) != len(predictions):
        raise ValueError("checkpoint contém document_id duplicado")

    metadata = {
        "run_id": run_id,
        "arm": ARM,
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": {
            "model_id": MODEL_ID,
            "model_path": str(model_path),
            "precision": "BF16",
        },
        "backend": "transformers",
        "offline_inference": True,
        "sample_source": str(source_sample),
        "split": args.split,
        "sample_size": args.size,
        "sample_sha256": _sha256(sample_path),
        "manifest_sha256": _sha256(manifest_path),
        "prompt_path": str(prompt_path),
        "prompt_sha256": _sha256(prompt_path),
        "schema_sha256": _sha256(schema_path),
        "generation": {
            "do_sample": False,
            "max_new_tokens": MAX_NEW_TOKENS,
            "enable_thinking": False,
            "repair_attempts": 0,
        },
        "image_preprocessing": {"mode": "none"},
    }
    _write_json(metadata_path, metadata)

    print(f"[{ARM}] carregando Qianfan-OCR local de {model_path}", flush=True)
    model, processor, torch_module = load_local_qianfan(model_path)
    for index, document in enumerate(documents, start=1):
        if document["document_id"] in completed_ids:
            continue
        started = time.perf_counter()
        raw_output = ""
        try:
            raw_output = generate_with_transformers(
                model=model,
                processor=processor,
                torch_module=torch_module,
                image_bytes=document["image"],
                prompt=prompt,
                max_tokens=MAX_NEW_TOKENS,
            )
            prediction = build_prediction(
                document=document,
                raw_output=raw_output,
                schema=schema,
                generation_seconds=time.perf_counter() - started,
            )
        except Exception as exc:
            prediction = {
                "document_id": str(document["document_id"]),
                "arm": ARM,
                "status": "blocked",
                "included_in_denominator": True,
                "raw_output": raw_output,
                "parsed_output": None,
                "output_format": None,
                "generation_seconds": time.perf_counter() - started,
                "error": f"{type(exc).__name__}: {exc}",
                "provenance": dict(document["provenance"]),
            }
        predictions.append(prediction)
        _write_json(
            result_path,
            _result_payload(predictions=predictions, run_status="running"),
        )
        print(
            f"[{ARM}] {index}/{len(documents)} {prediction['document_id']} "
            f"status={prediction['status']} "
            f"generation_seconds={prediction['generation_seconds']:.3f}",
            flush=True,
        )

    _write_json(
        result_path,
        _result_payload(predictions=predictions, run_status="complete"),
    )
    _write_json(metrics_path, evaluate_batch(predictions))
    metadata.update({
        "status": "complete",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": _sha256(result_path),
        "metrics_sha256": _sha256(metrics_path),
    })
    _write_json(metadata_path, metadata)
    print(
        f"[{ARM}] complete results={result_path} metrics={metrics_path}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
