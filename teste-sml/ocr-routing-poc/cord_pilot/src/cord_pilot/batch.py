from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from jsonschema import Draft202012Validator

from .output_parser import parse_model_json


def _write_result(output_path: Path, result: Mapping[str, Any]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, output_path)


def _result_payload(
    *, arm: str, load_seconds: float, predictions: list[dict[str, Any]],
    memory: list[dict[str, Any]], run_status: str,
) -> dict[str, Any]:
    return {
        "pilot_status": "exploratory_preliminary", "flow": "imagem→VLM local multimodal",
        "not_evidence_for": "OCR textual→SLM", "arm": arm, "load_seconds": load_seconds,
        "run_status": run_status, "predictions": predictions, "memory": memory,
        "execution_language": "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU",
    }


def execute_batch_arm(
    *, arm: str, config: Any, runtime: Any, documents: Iterable[Mapping[str, Any]],
    prompt: str, schema: Mapping[str, Any], output_path: Path, resume: bool = False,
    progress: Callable[[int, int, Mapping[str, Any]], None] | None = None,
) -> dict[str, Any]:
    documents = list(documents)
    memory = [runtime.memory("before_load")]
    predictions: list[dict[str, Any]] = []
    if resume and output_path.exists():
        checkpoint = json.loads(output_path.read_text(encoding="utf-8"))
        if checkpoint.get("arm") != arm:
            raise ValueError(f"checkpoint do braço {checkpoint.get('arm')!r}, esperado {arm!r}")
        predictions = list(checkpoint.get("predictions", []))
    completed_ids = {str(row["document_id"]) for row in predictions}
    if len(completed_ids) != len(predictions):
        raise ValueError("checkpoint contém document_id duplicado")
    remaining = [document for document in documents if str(document["document_id"]) not in completed_ids]
    model = processor = None
    load_seconds = 0.0
    try:
        model, processor, load_seconds = runtime.load(config)
        memory.append(runtime.memory("after_load"))
        for document in remaining:
            tensors = None
            raw = ""
            parsed = None
            status = "blocked"
            error = None
            generation_seconds = 0.0
            device_audit = None
            output_format = None
            try:
                tensors = runtime.prepare(processor, document["image"], prompt)
                device_audit = runtime.audit(model, tensors)
                generation = config.generation if hasattr(config, "generation") else config.get("generation", {})
                raw, generation_seconds, during = runtime.generate(model, processor, tensors, generation)
                try:
                    parsed, output_format = parse_model_json(raw)
                    errors = list(Draft202012Validator(schema).iter_errors(parsed))
                    status = "success" if not errors else "schema_invalid"
                    error = errors[0].message if errors else None
                except json.JSONDecodeError as exc:
                    status, error = "invalid_json", str(exc)
            except Exception as exc:
                during = runtime.memory("during_generation_failed")
                error = f"{type(exc).__name__}: {exc}"
            prediction = {
                "document_id": document["document_id"], "arm": arm, "status": status,
                "included_in_denominator": True, "raw_output": raw, "parsed_output": parsed,
                "output_format": output_format,
                "generation_seconds": generation_seconds, "error": error,
                "device_audit": device_audit, "memory_during_generation": during,
                "image_preprocessing": getattr(runtime, "last_preprocessing", None),
                "provenance": dict(document["provenance"]),
            }
            predictions.append(prediction)
            memory.append(runtime.memory(f"after_generation:{document['document_id']}"))
            _write_result(output_path, _result_payload(
                arm=arm, load_seconds=load_seconds, predictions=predictions,
                memory=memory, run_status="running",
            ))
            if progress is not None:
                progress(len(predictions), len(documents), prediction)
    finally:
        runtime.release(model, processor, None)
        memory.append(runtime.memory("after_release"))
    result = _result_payload(
        arm=arm, load_seconds=load_seconds, predictions=predictions,
        memory=memory, run_status="complete",
    )
    _write_result(output_path, result)
    return result
