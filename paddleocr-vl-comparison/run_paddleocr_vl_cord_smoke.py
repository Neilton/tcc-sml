from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator


MODEL_ID = "PaddleOCR-VL-1.6"
ARM = "PO"
PARSER_VERSION = "deterministic_table_v2"


def _import_cord_modules(project_root: Path) -> tuple[Any, Any]:
    source_root = project_root / "ocr-routing-poc" / "cord_pilot" / "src"
    if not source_root.is_dir():
        raise FileNotFoundError(f"fonte CORD não encontrada: {source_root}")
    sys.path.insert(0, str(source_root))
    from cord_pilot.evaluate import evaluate_batch
    from cord_pilot.local_pilot import load_sample_documents

    return evaluate_batch, load_sample_documents


def _default_project_root() -> Path:
    return Path(__file__).resolve().parents[1] / "teste-sml"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Executa o pipeline completo PaddleOCR-VL 1.6 no CORD-v1 congelado."
    )
    parser.add_argument("--project-root", type=Path, default=_default_project_root())
    parser.add_argument("--size", type=int, choices=(5, 100), default=5)
    parser.add_argument("--run-id")
    parser.add_argument("--resume", action="store_true")
    return parser


def sample_source_for_size(cord_root: Path, size: int) -> Path:
    run_by_size = {
        5: "2026-08-23-cord-qwen3vl8b-base-diagnostic-n5",
        100: "2026-08-22-cord-all796-validation-n100",
    }
    try:
        run_id = run_by_size[size]
    except KeyError as exc:
        raise ValueError(f"sample congelado não definido para N={size}") from exc
    return cord_root / "runs" / run_id / "validation-sample.json"


def load_local_paddleocr_vl() -> Any:
    """Load PaddleOCR-VL's complete official layout plus recognition pipeline."""
    from paddleocr import PaddleOCRVL

    return PaddleOCRVL(
        pipeline_version="v1.6",
        device="gpu:0",
        use_layout_detection=True,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
    )


def predict_with_pipeline(pipeline: Any, image_path: Path) -> Any:
    """Run one complete pipeline prediction with the official default generation settings."""
    return next(iter(pipeline.predict(str(image_path))))


def _collect_text(value: Any) -> list[str]:
    if isinstance(value, Mapping):
        own = value.get("block_content")
        collected = [own.strip()] if isinstance(own, str) and own.strip() else []
        native_parsing = value.get("parsing_res_list")
        if native_parsing is not None:
            collected.extend(_collect_text(native_parsing))
        for key, nested in value.items():
            if key in {"block_content", "parsing_res_list"}:
                continue
            if isinstance(nested, (Mapping, list)):
                collected.extend(_collect_text(nested))
        return collected
    if isinstance(value, list):
        collected: list[str] = []
        for nested in value:
            if isinstance(nested, str) and nested.strip():
                collected.append(nested.strip())
            elif isinstance(nested, (Mapping, list)):
                collected.extend(_collect_text(nested))
        return collected
    return []


def _result_to_mapping(result: Any) -> Mapping[str, Any]:
    if isinstance(result, Mapping):
        return result
    json_value = getattr(result, "json", None)
    if callable(json_value):
        json_value = json_value()
    if isinstance(json_value, str):
        loaded = json.loads(json_value)
        if isinstance(loaded, Mapping):
            return loaded
    if isinstance(json_value, Mapping):
        return json_value
    to_dict = getattr(result, "to_dict", None)
    if callable(to_dict):
        loaded = to_dict()
        if isinstance(loaded, Mapping):
            return loaded
    raise TypeError("o resultado PaddleOCR-VL não expõe JSON serializável")


def extract_pipeline_text(result: Any) -> tuple[str, Mapping[str, Any]]:
    """Preserve native pipeline JSON and derive a visible-text view without rewriting it."""
    payload = _result_to_mapping(result)
    parts = _collect_text(payload)
    return "\n".join(dict.fromkeys(parts)), payload


_MONEY = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+[.,]\d{2}|\d+)"
_ITEM_LINE = re.compile(
    rf"^\s*(?P<description>.+?)\s+(?P<quantity>\d+)\s+(?P<amount>{_MONEY})\s*$",
    flags=re.IGNORECASE,
)
_TOTAL_LINE = re.compile(
    rf"\b(?:grand\s+)?total\b[^0-9]*(?P<total>{_MONEY})\b",
    flags=re.IGNORECASE,
)
_TABLE_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", flags=re.IGNORECASE | re.DOTALL)
_TABLE_CELL = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", flags=re.IGNORECASE | re.DOTALL)
_HTML_TAG = re.compile(r"<[^>]+>")
_LEADING_QUANTITY = re.compile(
    r"^(?P<quantity>\d+)\s*(?:x\s*)?(?P<description>.+)$",
    flags=re.IGNORECASE,
)
_NUMERIC_CELL = re.compile(rf"^{_MONEY}$")
_TOTAL_LABEL = re.compile(r"^(?:grand\s+)?total(?:\s+sales)?$", flags=re.IGNORECASE)
_NON_ITEM_LABEL = re.compile(
    r"^(?:sub\s*total|tax|total\s+items?|cash(?:\s+change)?|change|"
    r"debit(?:\s+\w+)?|credit(?:\s+\w+)?|card|payment)$",
    flags=re.IGNORECASE,
)


def _html_text(value: str) -> str:
    return " ".join(html.unescape(_HTML_TAG.sub("", value)).split())


def _is_money(value: str) -> bool:
    return bool(_NUMERIC_CELL.fullmatch(value.removeprefix("Rp ").strip()))


def _money_value(value: str) -> str:
    return value.removeprefix("Rp ").strip()


def _append_item(
    items: list[dict[str, str | None]],
    *,
    description: str,
    quantity: str | None,
    amount: str,
) -> None:
    if description and not _NON_ITEM_LABEL.fullmatch(description):
        items.append({"description": description, "quantity": quantity, "amount": amount})


def _extract_html_table_fields(visible_text: str) -> tuple[str | None, list[dict[str, str | None]]]:
    total: str | None = None
    items: list[dict[str, str | None]] = []
    pending_description: str | None = None
    for row in _TABLE_ROW.findall(visible_text):
        cells = [_html_text(cell) for cell in _TABLE_CELL.findall(row)]
        if not cells:
            continue
        if len(cells) == 1:
            candidate = cells[0]
            if candidate and not _NON_ITEM_LABEL.fullmatch(candidate):
                pending_description = candidate
            continue

        label, amount = cells[0], cells[-1]
        if _TOTAL_LABEL.fullmatch(label) and _is_money(amount):
            total = _money_value(amount)
            pending_description = None
            continue
        if _NON_ITEM_LABEL.fullmatch(label):
            pending_description = None
            continue

        if pending_description and _is_money(amount) and _NUMERIC_CELL.fullmatch(label):
            _append_item(
                items,
                description=pending_description,
                quantity=label,
                amount=_money_value(amount),
            )
            pending_description = None
            continue

        if not _is_money(amount):
            pending_description = label or pending_description
            continue

        quantity_match = _LEADING_QUANTITY.fullmatch(label)
        _append_item(
            items,
            description=(quantity_match.group("description") if quantity_match else label),
            quantity=quantity_match.group("quantity") if quantity_match else None,
            amount=_money_value(amount),
        )
        pending_description = None
    return total, items


def extract_receipt_fields(visible_text: str) -> dict[str, Any]:
    """Apply fixed, local receipt rules; never invent missing fields or repair OCR text."""
    total, items = _extract_html_table_fields(visible_text)
    for line in visible_text.splitlines():
        normalized = " ".join(line.strip().split())
        if not normalized:
            continue
        total_match = _TOTAL_LINE.search(normalized)
        if total_match:
            total = total_match.group("total")
            continue
        item_match = _ITEM_LINE.fullmatch(normalized)
        if item_match and not _TOTAL_LINE.search(normalized):
            items.append({
                "description": item_match.group("description"),
                "quantity": item_match.group("quantity"),
                "amount": item_match.group("amount"),
            })
    return {"total": total, "items": items}


def build_prediction(
    *,
    document: Mapping[str, Any],
    raw_pipeline_output: Mapping[str, Any],
    visible_text: str,
    schema: Mapping[str, Any],
    generation_seconds: float,
) -> dict[str, Any]:
    replayed_visible_text, _ = extract_pipeline_text(raw_pipeline_output)
    if visible_text != replayed_visible_text:
        raise ValueError("texto visível não corresponde à saída bruta do PaddleOCR-VL")
    parsed = extract_receipt_fields(visible_text)
    if parsed != extract_receipt_fields(replayed_visible_text):
        raise ValueError("transformação do parser não é reproduzível")
    schema_errors = list(Draft202012Validator(schema).iter_errors(parsed))
    return {
        "document_id": str(document["document_id"]),
        "arm": ARM,
        "status": "success" if not schema_errors else "schema_invalid",
        "included_in_denominator": True,
        "raw_output": json.dumps(raw_pipeline_output, ensure_ascii=False, default=str),
        "parsed_output": parsed,
        "output_format": "paddleocr_vl_pipeline_json_plus_fixed_receipt_parser",
        "parser_version": PARSER_VERSION,
        "transformation_verified": True,
        "generation_seconds": generation_seconds,
        "error": schema_errors[0].message if schema_errors else None,
        "provenance": dict(document["provenance"]),
    }


def _validate_persisted_transformations(predictions: Sequence[Mapping[str, Any]]) -> None:
    for prediction in predictions:
        if not prediction.get("transformation_verified"):
            continue
        raw_output = prediction.get("raw_output")
        parsed_output = prediction.get("parsed_output")
        if not isinstance(raw_output, str) or not isinstance(parsed_output, Mapping):
            raise ValueError("predição verificada não possui saída bruta e JSON estruturado")
        raw_pipeline_output = json.loads(raw_output)
        visible_text, _ = extract_pipeline_text(raw_pipeline_output)
        if extract_receipt_fields(visible_text) != dict(parsed_output):
            raise ValueError(
                f"transformação persistida não é reproduzível: {prediction.get('document_id')}"
            )


def _result_payload(*, predictions: list[dict[str, Any]], run_status: str) -> dict[str, Any]:
    return {
        "pilot_status": "exploratory_preliminary",
        "flow": "imagem→PaddleOCR-VL-1.6 layout+OCR local→parser determinístico local→JSON",
        "not_evidence_for": "PaddleOCR-VL-1.6 isolado como extrator JSON instruído",
        "arm": ARM,
        "run_status": run_status,
        "predictions": predictions,
        "execution_language": "inferência de layout/OCR em GPU; parser, I/O e avaliação em CPU",
    }


def _runtime_versions() -> dict[str, str]:
    import paddle
    import paddleocr

    return {
        "paddle": str(paddle.__version__),
        "paddleocr": str(paddleocr.__version__),
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    project_root = args.project_root.resolve()
    cord_root = project_root / "ocr-routing-poc" / "cord_pilot"
    run_id = args.run_id or (
        "2026-08-23-paddleocr-vl16-cord-smoke-n5"
        if args.size == 5
        else "2026-08-23-paddleocr-vl16-cord-validation-n100"
    )
    manifest_path = cord_root / "runs" / "2026-08-12-manifest" / "manifest.jsonl"
    raw_root = project_root / "data" / "raw" / "ocr" / "shaip" / "cord-v1"
    source_sample = sample_source_for_size(cord_root, args.size)
    schema_path = cord_root / "schemas" / "pilot_prediction.schema.json"
    run_dir = Path(__file__).resolve().parent / "runs" / run_id
    inputs_dir = run_dir / "inputs"
    result_path = run_dir / f"{ARM}-results.json"
    metrics_path = run_dir / f"{ARM}-metrics.json"
    metadata_path = run_dir / f"{ARM}-metadata.json"
    sample_path = run_dir / "validation-sample.json"
    for required in (manifest_path, raw_root, source_sample, schema_path):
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
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    predictions: list[dict[str, Any]] = []
    if args.resume and result_path.exists():
        predictions = list(json.loads(result_path.read_text(encoding="utf-8")).get("predictions", []))
    completed_ids = {str(row["document_id"]) for row in predictions}
    if len(completed_ids) != len(predictions):
        raise ValueError("checkpoint contém document_id duplicado")

    metadata = {
        "run_id": run_id,
        "arm": ARM,
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": {"model_id": MODEL_ID, "pipeline_version": "v1.6"},
        "backend": "paddleocr full pipeline",
        "offline_inference_after_model_download": True,
        "sample_source": str(source_sample),
        "sample_size": args.size,
        "sample_sha256": _sha256(sample_path),
        "manifest_sha256": _sha256(manifest_path),
        "schema_sha256": _sha256(schema_path),
        "pipeline": {
            "use_layout_detection": True,
            "use_doc_orientation_classify": False,
            "use_doc_unwarping": False,
            "device": "gpu:0",
            "receipt_parser": PARSER_VERSION,
            "adapter_source_sha256": _sha256(Path(__file__).resolve()),
        },
    }
    _write_json(metadata_path, metadata)

    print(f"[{ARM}] carregando pipeline local {MODEL_ID}", flush=True)
    pipeline = load_local_paddleocr_vl()
    metadata["runtime_versions"] = _runtime_versions()
    for index, document in enumerate(documents, start=1):
        document_id = str(document["document_id"])
        if document_id in completed_ids:
            continue
        image_path = inputs_dir / f"{document_id}.jpg"
        image_path.parent.mkdir(parents=True, exist_ok=True)
        image_path.write_bytes(document["image"])
        started = time.perf_counter()
        try:
            pipeline_result = predict_with_pipeline(pipeline, image_path)
            visible_text, raw_pipeline_output = extract_pipeline_text(pipeline_result)
            prediction = build_prediction(
                document=document,
                raw_pipeline_output=raw_pipeline_output,
                visible_text=visible_text,
                schema=schema,
                generation_seconds=time.perf_counter() - started,
            )
        except Exception as exc:
            prediction = {
                "document_id": document_id,
                "arm": ARM,
                "status": "blocked",
                "included_in_denominator": True,
                "raw_output": "",
                "parsed_output": None,
                "output_format": None,
                "generation_seconds": time.perf_counter() - started,
                "error": f"{type(exc).__name__}: {exc}",
                "provenance": dict(document["provenance"]),
            }
        predictions.append(prediction)
        _write_json(result_path, _result_payload(predictions=predictions, run_status="running"))
        persisted_predictions = json.loads(result_path.read_text(encoding="utf-8"))["predictions"]
        _validate_persisted_transformations(persisted_predictions)
        print(
            f"[{ARM}] {index}/{len(documents)} {document_id} status={prediction['status']} "
            f"generation_seconds={prediction['generation_seconds']:.3f}",
            flush=True,
        )

    _write_json(result_path, _result_payload(predictions=predictions, run_status="complete"))
    _write_json(metrics_path, evaluate_batch(predictions))
    metadata.update({
        "status": "complete",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": _sha256(result_path),
        "metrics_sha256": _sha256(metrics_path),
    })
    _write_json(metadata_path, metadata)
    print(f"[{ARM}] complete results={result_path} metrics={metrics_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
