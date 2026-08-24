from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import statistics
import sys
import time
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator


FIELDS = ("company", "date", "total")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")
MODEL_BY_ARM = {
    "QF": "baidu/Qianfan-OCR",
    "L": "google/gemini-3.7-flash",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(data_root: Path, *, expected_count: int = 1003) -> list[dict[str, Any]]:
    images_dir = data_root / "1_Images"
    annotations_dir = data_root / "2_Annotations_Json"
    images = {
        path.stem: path
        for path in images_dir.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    }
    annotations = {
        path.stem: path
        for path in annotations_dir.glob("*.txt")
        if path.is_file()
    }
    if set(images) != set(annotations):
        only_images = sorted(set(images) - set(annotations))[:5]
        only_annotations = sorted(set(annotations) - set(images))[:5]
        raise ValueError(
            "pareamento imagem/anotação divergente: "
            f"somente_imagem={only_images}, somente_anotação={only_annotations}"
        )
    if len(images) != expected_count:
        raise ValueError(f"contagem esperada={expected_count}, observada={len(images)}")

    rows: list[dict[str, Any]] = []
    for stem in sorted(images):
        image_path = images[stem].resolve()
        annotation_path = annotations[stem].resolve()
        annotation = json.loads(annotation_path.read_text(encoding="utf-8"))
        if not isinstance(annotation, Mapping):
            raise ValueError(f"anotação não é objeto JSON: {annotation_path}")
        gold = {field: str(annotation.get(field) or "") for field in FIELDS}
        image_sha256 = _sha256(image_path)
        rows.append({
            "document_id": f"invoices-receipts-pt:{stem}:{image_sha256}",
            "stem": stem,
            "image_path": str(image_path),
            "annotation_path": str(annotation_path),
            "image_sha256": image_sha256,
            "annotation_sha256": _sha256(annotation_path),
            "gold": gold,
        })
    return rows


def normalize_total(value: Any) -> str:
    if value is None:
        return ""
    candidate = str(value).strip().replace(" ", "")
    if not candidate:
        return ""
    candidate = re.sub(r"[^0-9,.-]", "", candidate)
    if "," in candidate and "." in candidate:
        if candidate.rfind(",") > candidate.rfind("."):
            candidate = candidate.replace(".", "").replace(",", ".")
        else:
            candidate = candidate.replace(",", "")
    elif "," in candidate:
        candidate = candidate.replace(".", "").replace(",", ".")
    try:
        return f"{Decimal(candidate):.2f}"
    except InvalidOperation:
        return ""


def normalize_date(value: Any) -> str:
    if value is None:
        return ""
    candidate = str(value).strip()
    if not candidate:
        return ""
    portuguese_months = {
        "jan": "01", "fev": "02", "mar": "03", "abr": "04",
        "mai": "05", "jun": "06", "jul": "07", "ago": "08",
        "set": "09", "out": "10", "nov": "11", "dez": "12",
    }
    textual = re.fullmatch(r"(\d{1,2})\s+([A-Za-zÀ-ÿ]+)\s+(\d{4})", candidate)
    if textual:
        month_name = unicodedata.normalize("NFKD", textual.group(2))
        month_name = "".join(char for char in month_name if not unicodedata.combining(char)).lower()
        month = portuguese_months.get(month_name[:3])
        if month:
            candidate = f"{textual.group(1)}/{month}/{textual.group(3)}"
    for pattern in (
        "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d",
        "%d-%m-%y", "%d/%m/%y", "%d.%m.%y", "%d.%m.%Y",
    ):
        try:
            return datetime.strptime(candidate, pattern).date().isoformat()
        except ValueError:
            continue
    return ""


def normalize_company(value: Any) -> str:
    if value is None:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(value).strip().lower())
    ascii_text = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", ascii_text).split())


def company_token_f1(predicted: Any, gold: Any) -> float:
    predicted_tokens = set(normalize_company(predicted).split())
    gold_tokens = set(normalize_company(gold).split())
    if not gold_tokens:
        return 0.0
    if not predicted_tokens:
        return 0.0
    overlap = len(predicted_tokens & gold_tokens)
    precision = overlap / len(predicted_tokens)
    recall = overlap / len(gold_tokens)
    return 2 * precision * recall / (precision + recall) if overlap else 0.0


def _normalizer(field: str):
    return {
        "company": normalize_company,
        "date": normalize_date,
        "total": normalize_total,
    }[field]


def parse_output(
    raw_output: str, schema: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, str, str | None, str | None]:
    stripped = raw_output.strip()
    output_format: str | None = None
    fence = re.fullmatch(r"```(?:json)?\s*\n?(.*?)\n?```", stripped, flags=re.DOTALL)
    thinking = re.fullmatch(r"<think>.*?</think>\s*(\{.*\})", stripped, flags=re.DOTALL)
    if fence:
        payload = fence.group(1).strip()
        output_format = "markdown_json_fence"
    elif thinking:
        payload = thinking.group(1).strip()
        output_format = "thinking_then_direct_json"
    elif stripped.startswith("{") and stripped.endswith("}"):
        payload = stripped
        output_format = "direct_json"
    else:
        return None, "invalid_json", "a saída não contém um JSON isolado", None
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError as exc:
        return None, "invalid_json", str(exc), output_format
    errors = sorted(
        Draft202012Validator(schema).iter_errors(parsed),
        key=lambda error: list(error.path),
    )
    if errors:
        return parsed, "schema_invalid", errors[0].message, output_format
    return parsed, "success", None, output_format


def build_prediction_record(
    *,
    document: Mapping[str, Any],
    arm: str,
    raw_output: str,
    schema: Mapping[str, Any],
    generation_seconds: float,
    api: Mapping[str, Any] | None,
) -> dict[str, Any]:
    parsed, status, error, output_format = parse_output(raw_output, schema)
    return {
        "document_id": str(document["document_id"]),
        "stem": str(document["stem"]),
        "arm": arm,
        "status": status,
        "included_in_denominator": True,
        "raw_output": raw_output,
        "parsed_output": parsed,
        "output_format": output_format,
        "generation_seconds": generation_seconds,
        "error": error,
        "api": dict(api or {}),
        "gold": dict(document["gold"]),
        "provenance": {
            "image_sha256": str(document["image_sha256"]),
            "annotation_sha256": str(document["annotation_sha256"]),
        },
    }


def validate_checkpoint(
    checkpoint: Mapping[str, Any], expected: Mapping[str, Any],
) -> list[dict[str, Any]]:
    for key, value in expected.items():
        if checkpoint.get(key) != value:
            raise ValueError(
                f"checkpoint incompatível em {key}: "
                f"esperado={value!r}, observado={checkpoint.get(key)!r}"
            )
    predictions = list(checkpoint.get("predictions", []))
    ids = [str(row.get("document_id")) for row in predictions]
    if len(ids) != len(set(ids)):
        raise ValueError("checkpoint contém document_id duplicado")
    # A falha de infraestrutura não é uma resposta do modelo. Mantemos saídas
    # válidas e inválidas congeladas, mas deixamos execution_error pendente para
    # uma nova tentativa quando a execução for retomada.
    return [row for row in predictions if row.get("status") != "execution_error"]


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _read_manifest(path: Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    ids = [str(row.get("document_id")) for row in rows]
    if not rows or len(ids) != len(set(ids)):
        raise ValueError("manifesto vazio ou com document_id duplicado")
    return rows


def _selection_sha256(rows: Sequence[Mapping[str, Any]]) -> str:
    content = "\n".join(str(row["document_id"]) for row in rows).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def _load_qianfan(model_path: Path):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA indisponível para o braço Qianfan")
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
    parameter_device = str(next(model.parameters()).device)
    if not parameter_device.startswith("cuda"):
        raise RuntimeError(f"Qianfan não foi carregado em CUDA: {parameter_device}")
    return model, processor, torch, {
        "cuda_device": torch.cuda.get_device_name(0),
        "parameter_device": parameter_device,
        "precision": "bfloat16",
    }


def _generate_qianfan(
    *, model: Any, processor: Any, torch_module: Any, image_bytes: bytes,
    prompt: str, max_tokens: int,
) -> str:
    from PIL import Image

    with Image.open(BytesIO(image_bytes)) as opened:
        image = opened.convert("RGB")
    messages = [{
        "role": "user",
        "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": prompt},
        ],
    }]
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
    generated = output_ids[:, inputs["input_ids"].shape[1]:]
    return processor.batch_decode(generated, skip_special_tokens=True)[0]


def _load_gemini_client(teste_sml_root: Path):
    from dotenv import load_dotenv

    load_dotenv(teste_sml_root / ".env", override=False)
    if str(teste_sml_root) not in sys.path:
        sys.path.insert(0, str(teste_sml_root))
    from src import llm_api

    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY ausente")
    return llm_api


def _run_arm(
    *,
    arm: str,
    manifest_path: Path,
    run_dir: Path,
    prompt_path: Path,
    schema_path: Path,
    model_path: Path,
    teste_sml_root: Path,
    limit: int | None,
    max_tokens: int,
    resume: bool,
) -> Path:
    if arm not in MODEL_BY_ARM:
        raise ValueError(f"braço desconhecido: {arm}")
    all_rows = _read_manifest(manifest_path)
    rows = all_rows[:limit] if limit is not None else all_rows
    prompt = prompt_path.read_text(encoding="utf-8")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    model_name = MODEL_BY_ARM[arm]
    result_path = run_dir / f"{arm}-results.json"
    metadata_path = run_dir / f"{arm}-metadata.json"
    if result_path.exists() and not resume:
        raise FileExistsError(f"resultado já existe; use --resume: {result_path}")

    expected = {
        "arm": arm,
        "model": model_name,
        "manifest_sha256": _sha256(manifest_path),
        "selection_sha256": _selection_sha256(rows),
        "prompt_sha256": _sha256(prompt_path),
        "schema_sha256": _sha256(schema_path),
    }
    predictions: list[dict[str, Any]] = []
    if resume and result_path.exists():
        predictions = validate_checkpoint(
            json.loads(result_path.read_text(encoding="utf-8")), expected,
        )
    completed_ids = {str(row["document_id"]) for row in predictions}

    runtime: dict[str, Any]
    qianfan_runtime = None
    gemini_client = None
    if arm == "QF":
        model, processor, torch_module, runtime = _load_qianfan(model_path)
        qianfan_runtime = (model, processor, torch_module)
    else:
        gemini_client = _load_gemini_client(teste_sml_root)
        runtime = {"provider": "OpenRouter", "external_egress": True}

    started_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        **expected,
        "status": "running",
        "started_at_utc": started_at,
        "n_documents": len(rows),
        "max_tokens": max_tokens,
        "generation": {"do_sample": False, "repair_attempts": 0},
        "runtime": runtime,
        "api_key_recorded": False,
    }
    _atomic_json(metadata_path, metadata)
    consecutive_failures = 0
    for index, document in enumerate(rows, start=1):
        document_id = str(document["document_id"])
        if document_id in completed_ids:
            continue
        image_path = Path(document["image_path"])
        if _sha256(image_path) != document["image_sha256"]:
            raise ValueError(f"hash da imagem divergente: {image_path}")
        image_bytes = image_path.read_bytes()
        started = time.perf_counter()
        try:
            if arm == "QF":
                assert qianfan_runtime is not None
                raw_output = _generate_qianfan(
                    model=qianfan_runtime[0],
                    processor=qianfan_runtime[1],
                    torch_module=qianfan_runtime[2],
                    image_bytes=image_bytes,
                    prompt=prompt,
                    max_tokens=max_tokens,
                )
                api: Mapping[str, Any] | None = None
            else:
                assert gemini_client is not None
                response = gemini_client.generate(
                    prompt,
                    role=gemini_client.Roles.CEILING,
                    model=model_name,
                    image_bytes=image_bytes,
                    image_media_type="image/jpeg",
                    json_schema=schema,
                    max_tokens=max_tokens,
                    reasoning_effort=os.getenv("LLM_REASONING_EFFORT", "low"),
                )
                raw_output = str(response.get("output") or "")
                api = {
                    "model": response.get("model"),
                    "tokens": response.get("tokens") or {},
                    "cost_usd": response.get("cost_usd") or 0.0,
                    "ttft_ms": response.get("ttft_ms"),
                    "tpot_ms": response.get("tpot_ms"),
                }
            prediction = build_prediction_record(
                document=document,
                arm=arm,
                raw_output=raw_output,
                schema=schema,
                generation_seconds=time.perf_counter() - started,
                api=api,
            )
            consecutive_failures = 0
        except Exception as exc:
            consecutive_failures += 1
            prediction = {
                "document_id": document_id,
                "stem": str(document["stem"]),
                "arm": arm,
                "status": "execution_error",
                "included_in_denominator": True,
                "raw_output": "",
                "parsed_output": None,
                "output_format": None,
                "generation_seconds": time.perf_counter() - started,
                "error": f"{type(exc).__name__}: {exc}",
                "api": {"model": model_name, "tokens": {"in": 0, "out": 0}, "cost_usd": 0.0},
                "gold": dict(document["gold"]),
                "provenance": {
                    "image_sha256": str(document["image_sha256"]),
                    "annotation_sha256": str(document["annotation_sha256"]),
                },
            }
        predictions.append(prediction)
        payload = {
            **expected,
            "run_status": "running",
            "started_at_utc": started_at,
            "predictions": predictions,
        }
        _atomic_json(result_path, payload)
        print(
            f"[{arm}] {index}/{len(rows)} {document['stem']} "
            f"status={prediction['status']} seconds={prediction['generation_seconds']:.3f}",
            flush=True,
        )
        if consecutive_failures >= 3:
            raise RuntimeError(
                f"{arm} interrompido após {consecutive_failures} falhas consecutivas; "
                "checkpoint preservado"
            )

    metrics = evaluate_predictions(predictions)
    payload = {
        **expected,
        "run_status": "complete",
        "started_at_utc": started_at,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "predictions": predictions,
        "metrics": {key: value for key, value in metrics.items() if key != "documents"},
    }
    _atomic_json(result_path, payload)
    metadata.update({
        "status": "complete",
        "completed_at_utc": payload["completed_at_utc"],
        "result_sha256": _sha256(result_path),
    })
    _atomic_json(metadata_path, metadata)
    return result_path


def _evaluate_document(prediction: Mapping[str, Any]) -> dict[str, Any]:
    parsed = prediction.get("parsed_output")
    parsed_mapping = parsed if isinstance(parsed, Mapping) else {}
    gold = prediction.get("gold")
    gold_mapping = gold if isinstance(gold, Mapping) else {}
    field_results: dict[str, dict[str, Any]] = {}
    applicable_results: list[bool] = []
    for field in FIELDS:
        normalize = _normalizer(field)
        gold_raw = gold_mapping.get(field)
        gold_annotated = gold_raw is not None and bool(str(gold_raw).strip())
        gold_normalized = normalize(gold_raw)
        predicted_normalized = normalize(parsed_mapping.get(field))
        gold_unnormalizable = gold_annotated and not bool(gold_normalized)
        applicable = gold_annotated and not gold_unnormalizable
        correct = applicable and predicted_normalized == gold_normalized
        if applicable:
            applicable_results.append(correct)
        field_results[field] = {
            "applicable": applicable,
            "gold_annotated": gold_annotated,
            "gold_unnormalizable": gold_unnormalizable,
            "correct": correct,
            "gold_normalized": gold_normalized,
            "predicted_normalized": predicted_normalized,
            "predicted_when_gold_unannotated": (
                not gold_annotated and bool(predicted_normalized)
            ),
            "token_f1": (
                company_token_f1(parsed_mapping.get(field), gold_mapping.get(field))
                if field == "company" and applicable else None
            ),
        }
    return {
        "document_id": str(prediction.get("document_id")),
        "complete": (
            prediction.get("status") == "success"
            and bool(applicable_results)
            and all(applicable_results)
        ),
        "fields": field_results,
    }


def _nearest_rank(values: Sequence[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(percentile * len(ordered)))
    return float(ordered[rank - 1])


def evaluate_predictions(predictions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    if not predictions:
        raise ValueError("predictions vazio")
    documents = [_evaluate_document(row) for row in predictions]
    fields: dict[str, dict[str, Any]] = {}
    for field in FIELDS:
        applicable = sum(int(row["fields"][field]["applicable"]) for row in documents)
        correct = sum(int(row["fields"][field]["correct"]) for row in documents)
        unannotated = sum(
            int(not row["fields"][field]["gold_annotated"])
            for row in documents
        )
        unnormalizable = sum(
            int(row["fields"][field]["gold_unnormalizable"])
            for row in documents
        )
        predicted_unannotated = sum(
            int(row["fields"][field]["predicted_when_gold_unannotated"])
            for row in documents
        )
        fields[field] = {
            "correct": correct,
            "applicable": applicable,
            "rate": correct / applicable if applicable else None,
            "gold_unannotated": unannotated,
            "gold_unnormalizable": unnormalizable,
            "predicted_when_gold_unannotated": predicted_unannotated,
            "predicted_when_gold_unannotated_rate": (
                predicted_unannotated / unannotated if unannotated else None
            ),
        }
        if field == "company":
            token_f1_values = [
                float(row["fields"][field]["token_f1"])
                for row in documents
                if row["fields"][field]["applicable"]
            ]
            fields[field]["token_f1_mean"] = (
                statistics.fmean(token_f1_values) if token_f1_values else None
            )
    latencies = [float(row.get("generation_seconds") or 0.0) for row in predictions]
    costs = [float((row.get("api") or {}).get("cost_usd") or 0.0) for row in predictions]
    tokens_in = sum(int(((row.get("api") or {}).get("tokens") or {}).get("in") or 0) for row in predictions)
    tokens_out = sum(int(((row.get("api") or {}).get("tokens") or {}).get("out") or 0) for row in predictions)
    complete = sum(int(row["complete"]) for row in documents)
    return {
        "n_documents": len(documents),
        "document_complete": {
            "correct": complete,
            "denominator": len(documents),
            "rate": complete / len(documents),
        },
        "fields": fields,
        "failures": {
            "count": sum(row.get("status") != "success" for row in predictions),
            "by_status": {
                status: sum(row.get("status") == status for row in predictions)
                for status in sorted({str(row.get("status")) for row in predictions})
            },
        },
        "latency_seconds": {
            "mean": statistics.fmean(latencies),
            "median": statistics.median(latencies),
            "p95_nearest_rank": _nearest_rank(latencies, 0.95),
            "min": min(latencies),
            "max": max(latencies),
        },
        "api": {
            "cost_usd": sum(costs),
            "tokens": {"in": tokens_in, "out": tokens_out},
        },
        "documents": documents,
    }


def _mcnemar_exact(local_only: int, external_only: int) -> float:
    discordant = local_only + external_only
    if discordant == 0:
        return 1.0
    smaller = min(local_only, external_only)
    tail = sum(math.comb(discordant, k) for k in range(smaller + 1)) / (2**discordant)
    return min(1.0, 2.0 * tail)


def compare_arms(
    local_predictions: Sequence[Mapping[str, Any]],
    external_predictions: Sequence[Mapping[str, Any]],
    *,
    bootstrap_iterations: int = 10_000,
    seed: int = 20260823,
) -> dict[str, Any]:
    local_metrics = evaluate_predictions(local_predictions)
    external_metrics = evaluate_predictions(external_predictions)
    local_by_id = {row["document_id"]: row for row in local_metrics["documents"]}
    external_by_id = {row["document_id"]: row for row in external_metrics["documents"]}
    if len(local_by_id) != len(local_predictions) or len(external_by_id) != len(external_predictions):
        raise ValueError("document_id duplicado")
    if set(local_by_id) != set(external_by_id):
        raise ValueError("braços não contêm os mesmos document_id")
    ids = [str(row["document_id"]) for row in local_predictions]
    pairs = [
        (bool(local_by_id[document_id]["complete"]), bool(external_by_id[document_id]["complete"]))
        for document_id in ids
    ]
    contingency = {
        "both_correct": sum(local and external for local, external in pairs),
        "local_only_correct": sum(local and not external for local, external in pairs),
        "external_only_correct": sum(not local and external for local, external in pairs),
        "both_incorrect": sum(not local and not external for local, external in pairs),
    }
    differences = [int(local) - int(external) for local, external in pairs]
    difference = sum(differences) / len(differences)
    rng = random.Random(seed)
    bootstrap = sorted(
        sum(differences[rng.randrange(len(differences))] for _ in differences) / len(differences)
        for _ in range(bootstrap_iterations)
    )
    low_index = int(0.025 * (bootstrap_iterations - 1))
    high_index = int(0.975 * (bootstrap_iterations - 1))
    return {
        "n_documents": len(ids),
        "local_metrics": {key: value for key, value in local_metrics.items() if key != "documents"},
        "external_metrics": {key: value for key, value in external_metrics.items() if key != "documents"},
        "contingency": contingency,
        "candidate_minus_external": {
            "difference": difference,
            "ci95_low": bootstrap[low_index],
            "ci95_high": bootstrap[high_index],
        },
        "mcnemar_exact_two_sided_pvalue": _mcnemar_exact(
            contingency["local_only_correct"],
            contingency["external_only_correct"],
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="InvoicesReceiptsPT paired comparison")
    subparsers = parser.add_subparsers(dest="command", required=True)

    manifest_parser = subparsers.add_parser("manifest")
    manifest_parser.add_argument("--data-root", type=Path, required=True)
    manifest_parser.add_argument("--output", type=Path, required=True)
    manifest_parser.add_argument("--expected-count", type=int, default=1003)

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--arm", choices=tuple(MODEL_BY_ARM), required=True)
    run_parser.add_argument("--manifest", type=Path, required=True)
    run_parser.add_argument("--run-dir", type=Path, required=True)
    run_parser.add_argument("--limit", type=int)
    run_parser.add_argument("--max-tokens", type=int, default=512)
    run_parser.add_argument("--resume", action="store_true")
    run_parser.add_argument(
        "--model-path", type=Path,
        default=root.parent / "qianfan-ocr-comparison" / "models" / "Qianfan-OCR",
    )
    run_parser.add_argument(
        "--teste-sml-root", type=Path, default=root.parent / "teste-sml",
    )

    evaluate_parser = subparsers.add_parser("evaluate")
    evaluate_parser.add_argument("--results", type=Path, required=True)
    evaluate_parser.add_argument("--output", type=Path, required=True)

    compare_parser = subparsers.add_parser("compare")
    compare_parser.add_argument("--local-results", type=Path, required=True)
    compare_parser.add_argument("--external-results", type=Path, required=True)
    compare_parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.command == "manifest":
        rows = build_manifest(args.data_root.resolve(), expected_count=args.expected_count)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        content = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
        temporary = args.output.with_suffix(args.output.suffix + ".tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, args.output)
        _atomic_json(args.output.with_suffix(".summary.json"), {
            "n_documents": len(rows),
            "manifest_sha256": _sha256(args.output),
            "fields": list(FIELDS),
            "missing_gold": {
                field: sum(not str(row["gold"][field]).strip() for row in rows)
                for field in FIELDS
            },
        })
        print(f"manifest={args.output} documents={len(rows)} sha256={_sha256(args.output)}")
    elif args.command == "run":
        output = _run_arm(
            arm=args.arm,
            manifest_path=args.manifest.resolve(),
            run_dir=args.run_dir.resolve(),
            prompt_path=root / "prompts" / "extract_company_date_total.txt",
            schema_path=root / "schemas" / "invoice_common.schema.json",
            model_path=args.model_path.resolve(),
            teste_sml_root=args.teste_sml_root.resolve(),
            limit=args.limit,
            max_tokens=args.max_tokens,
            resume=args.resume,
        )
        print(f"complete={output}")
    elif args.command == "evaluate":
        payload = json.loads(args.results.read_text(encoding="utf-8"))
        metrics = evaluate_predictions(payload["predictions"])
        _atomic_json(args.output, {key: value for key, value in metrics.items() if key != "documents"})
        print(f"metrics={args.output}")
    elif args.command == "compare":
        local = json.loads(args.local_results.read_text(encoding="utf-8"))["predictions"]
        external = json.loads(args.external_results.read_text(encoding="utf-8"))["predictions"]
        comparison = compare_arms(local, external)
        _atomic_json(args.output, comparison)
        print(f"comparison={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
