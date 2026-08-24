from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from .output_parser import parse_model_json


def execute_arm(
    *, arm: str, config: Any, runtime: Any, image: bytes, prompt: str,
    schema: Mapping[str, Any], output_path: Path, document_id: str,
    provenance: Mapping[str, Any],
) -> dict[str, Any]:
    memory = [runtime.memory("before_load")]
    model = processor = tensors = None
    raw_output = ""
    load_seconds = generation_seconds = 0.0
    status = "failed"
    error = None
    device_audit = None
    parsed = None
    output_format = None
    try:
        model, processor, load_seconds = runtime.load(config)
        memory.append(runtime.memory("after_load"))
        tensors = runtime.prepare(processor, image, prompt)
        device_audit = runtime.audit(model, tensors)
        raw_output, generation_seconds, during = runtime.generate(
            model, processor, tensors, getattr(config, "generation", config.get("generation", {}) if isinstance(config, dict) else {})
        )
        memory.append(during)
        memory.append(runtime.memory("after_generation"))
        try:
            parsed, output_format = parse_model_json(raw_output)
            validation_errors = list(Draft202012Validator(schema).iter_errors(parsed))
            status = "success" if not validation_errors else "schema_invalid"
            if validation_errors:
                error = validation_errors[0].message
        except json.JSONDecodeError as exc:
            status = "invalid_json"
            error = str(exc)
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        status = "blocked"
    finally:
        runtime.release(model, processor, tensors)
        memory.append(runtime.memory("after_release"))

    result = {
        "pilot_status": "exploratory_preliminary",
        "flow": "imagem→VLM local multimodal",
        "not_evidence_for": "OCR textual→SLM",
        "document_id": document_id,
        "arm": arm,
        "status": status,
        "included_in_denominator": True,
        "load_seconds": load_seconds,
        "generation_seconds": generation_seconds,
        "raw_output": raw_output,
        "parsed_output": parsed,
        "output_format": output_format,
        "error": error,
        "device_audit": device_audit,
        "memory": memory,
        "provenance": dict(provenance),
        "execution_language": "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU",
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, output_path)
    return result
