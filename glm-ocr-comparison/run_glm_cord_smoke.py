from __future__ import annotations

import argparse
import base64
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
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from jsonschema import Draft202012Validator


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
    parser = argparse.ArgumentParser(description="Executa GLM-OCR no smoke CORD-v1 congelado.")
    parser.add_argument("--project-root", type=Path, default=_default_project_root())
    parser.add_argument("--run-id", default="2026-08-23-glm-ocr-cord-smoke-n5")
    parser.add_argument("--model", default="glm-ocr")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument(
        "--backend",
        choices=("transformers", "openai_server"),
        default="transformers",
        help="transformers executa o checkpoint local diretamente; openai_server usa um servidor local.",
    )
    parser.add_argument("--timeout-seconds", type=float, default=300.0)
    parser.add_argument("--resume", action="store_true")
    return parser


def extract_chat_content(payload: Mapping[str, Any]) -> str:
    """Return the text from the first OpenAI-compatible chat completion."""
    try:
        content = payload["choices"][0]["message"]["content"]
    except (IndexError, KeyError, TypeError) as error:
        raise ValueError("resposta OpenAI não contém choices[0].message.content") from error
    if not isinstance(content, str) or not content.strip():
        raise ValueError("resposta OpenAI não contém content textual")
    return content


def build_chat_request(*, model: str, image_bytes: bytes, prompt: str) -> dict[str, Any]:
    """Build a deterministic OpenAI-compatible multimodal request."""
    image_data = base64.b64encode(image_bytes).decode("ascii")
    return {
        "model": model,
        "temperature": 0.0,
        "top_p": 1.0,
        "max_tokens": 512,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_data}"}},
                {"type": "text", "text": prompt},
            ],
        }],
    }


def build_transformers_messages(*, image: Any, prompt: str) -> list[dict[str, Any]]:
    """Build the official GLM-OCR chat-template message for one local image."""
    return [{
        "role": "user",
        "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": prompt},
        ],
    }]


def load_local_glm(model_path: Path) -> tuple[Any, Any, Any]:
    """Load GLM-OCR once through the official Transformers inference path."""
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    processor = AutoProcessor.from_pretrained(model_path)
    model = AutoModelForImageTextToText.from_pretrained(
        model_path,
        dtype=torch.bfloat16,
        device_map="auto",
    ).eval()
    return model, processor, torch


def generate_with_transformers(
    *, model: Any, processor: Any, torch_module: Any, image_bytes: bytes, prompt: str, max_tokens: int,
) -> str:
    """Generate deterministically from the checkpoint without an HTTP serving stack."""
    from PIL import Image

    with Image.open(BytesIO(image_bytes)) as opened:
        image = opened.convert("RGB")
    messages = build_transformers_messages(image=image, prompt=prompt)
    inputs = processor.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)
    inputs.pop("token_type_ids", None)
    with torch_module.inference_mode():
        generated_ids = model.generate(**inputs, max_new_tokens=max_tokens, do_sample=False)
    generated = generated_ids[0][inputs["input_ids"].shape[1]:]
    return processor.decode(generated, skip_special_tokens=False)


def build_prediction(
    *, document: Mapping[str, Any], raw_output: str, schema: Mapping[str, Any],
    generation_seconds: float,
) -> dict[str, Any]:
    """Convert one raw model output into the CORD prediction contract."""
    parsed: Any = None
    output_format: str | None = None
    status = "success"
    error: str | None = None
    try:
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", raw_output, flags=re.DOTALL)
        json_output = match.group(1) if match else raw_output
        parsed = json.loads(json_output)
        output_format = "markdown_json_fence" if match else "direct_json"
        errors = list(Draft202012Validator(schema).iter_errors(parsed))
        if errors:
            status = "schema_invalid"
            error = errors[0].message
    except json.JSONDecodeError as exc:
        status = "invalid_json"
        error = str(exc)
    return {
        "document_id": str(document["document_id"]),
        "arm": "G",
        "status": status,
        "included_in_denominator": True,
        "raw_output": raw_output,
        "parsed_output": parsed,
        "output_format": output_format,
        "generation_seconds": generation_seconds,
        "error": error,
        "provenance": dict(document["provenance"]),
    }


def call_local_glm(*, base_url: str, payload: Mapping[str, Any], timeout_seconds: float) -> str:
    """Send one image/prompt pair to a local OpenAI-compatible GLM server."""
    endpoint = base_url.rstrip("/") + "/v1/chat/completions"
    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            response_payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GLM-OCR HTTP {error.code}: {body[:1000]}") from error
    except URLError as error:
        raise RuntimeError(f"GLM-OCR indisponível em {endpoint}: {error.reason}") from error
    return extract_chat_content(response_payload)


def _result_payload(*, predictions: list[dict[str, Any]], run_status: str) -> dict[str, Any]:
    return {
        "pilot_status": "exploratory_preliminary",
        "flow": "imagem→GLM-OCR local multimodal",
        "not_evidence_for": "OCR textual→SLM",
        "arm": "G",
        "run_status": run_status,
        "predictions": predictions,
        "execution_language": "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU",
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    project_root = args.project_root.resolve()
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    manifest_path = cord_root / "runs" / "2026-08-12-manifest" / "manifest.jsonl"
    raw_root = project_root / "data" / "raw" / "ocr" / "shaip" / "cord-v1"
    source_sample = cord_root / "runs" / "2026-08-23-cord-qwen3vl8b-base-diagnostic-n5" / "validation-sample.json"
    prompt_path = cord_root / "prompts" / "extract_total_items_v1.txt"
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    run_dir = Path(__file__).resolve().parent / "runs" / args.run_id
    result_path = run_dir / "G-results.json"
    metrics_path = run_dir / "G-metrics.json"
    metadata_path = run_dir / "G-metadata.json"
    sample_path = run_dir / "validation-sample.json"
    for required in (manifest_path, raw_root, source_sample, prompt_path, schema_path):
        if not required.exists():
            raise FileNotFoundError(f"entrada necessária não encontrada: {required}")
    if result_path.exists() and not args.resume:
        raise FileExistsError(f"resultado já existe; use --resume: {result_path}")
    run_dir.mkdir(parents=True, exist_ok=True)
    if not sample_path.exists():
        shutil.copyfile(source_sample, sample_path)
    elif sample_path.read_bytes() != source_sample.read_bytes():
        raise ValueError("o sample do run não corresponde ao sample GLM congelado")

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

    model_path = Path(__file__).resolve().parent / "models" / "GLM-OCR"
    if args.backend == "transformers" and not model_path.exists():
        raise FileNotFoundError(f"pesos GLM-OCR não encontrados: {model_path}")
    metadata = {
        "run_id": args.run_id,
        "arm": "G",
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": {"model_id": "zai-org/GLM-OCR", "served_model_name": args.model, "precision": "BF16"},
        "backend": args.backend,
        "endpoint": args.base_url if args.backend == "openai_server" else None,
        "offline_inference": True,
        "sample_source": str(source_sample),
        "sample_sha256": _sha256(sample_path),
        "manifest_sha256": _sha256(manifest_path),
        "prompt_path": str(prompt_path),
        "prompt_sha256": _sha256(prompt_path),
        "schema_sha256": _sha256(schema_path),
        "generation": {"temperature": 0.0, "top_p": 1.0, "max_tokens": 512},
    }
    _write_json(metadata_path, metadata)
    local_model: Any = None
    local_processor: Any = None
    local_torch: Any = None
    if args.backend == "transformers":
        print(f"[G] carregando GLM-OCR local de {model_path}", flush=True)
        local_model, local_processor, local_torch = load_local_glm(model_path)
    for index, document in enumerate(documents, start=1):
        if document["document_id"] in completed_ids:
            continue
        started = time.perf_counter()
        raw_output = ""
        try:
            if args.backend == "transformers":
                raw_output = generate_with_transformers(
                    model=local_model,
                    processor=local_processor,
                    torch_module=local_torch,
                    image_bytes=document["image"],
                    prompt=prompt,
                    max_tokens=512,
                )
            else:
                request_payload = build_chat_request(model=args.model, image_bytes=document["image"], prompt=prompt)
                raw_output = call_local_glm(
                    base_url=args.base_url, payload=request_payload, timeout_seconds=args.timeout_seconds,
                )
            prediction = build_prediction(
                document=document, raw_output=raw_output, schema=schema,
                generation_seconds=time.perf_counter() - started,
            )
        except Exception as error:
            prediction = {
                "document_id": str(document["document_id"]), "arm": "G", "status": "blocked",
                "included_in_denominator": True, "raw_output": raw_output, "parsed_output": None,
                "output_format": None, "generation_seconds": time.perf_counter() - started,
                "error": f"{type(error).__name__}: {error}", "provenance": dict(document["provenance"]),
            }
        predictions.append(prediction)
        _write_json(result_path, _result_payload(predictions=predictions, run_status="running"))
        print(
            f"[G] {index}/{len(documents)} {prediction['document_id']} "
            f"status={prediction['status']} generation_seconds={prediction['generation_seconds']:.3f}",
            flush=True,
        )
    result = _result_payload(predictions=predictions, run_status="complete")
    _write_json(result_path, result)
    _write_json(metrics_path, evaluate_batch(predictions))
    metadata.update({
        "status": "complete",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": _sha256(result_path),
        "metrics_sha256": _sha256(metrics_path),
    })
    _write_json(metadata_path, metadata)
    print(f"[G] complete results={result_path} metrics={metrics_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
