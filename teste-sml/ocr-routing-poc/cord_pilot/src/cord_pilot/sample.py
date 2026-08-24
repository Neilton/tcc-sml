from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


ALLOWED_SPLITS = ("validation", "test")


def freeze_sample(
    manifest_path: Path,
    output_path: Path,
    size: int,
    seed: int,
    split: str,
) -> dict[str, object]:
    if split not in ALLOWED_SPLITS:
        raise ValueError(f"split inválido: {split}")
    rows = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines()]
    eligible = [row for row in rows if row["eligible"] and row["original_split"] == split]
    ordered = sorted(
        eligible,
        key=lambda row: hashlib.sha256(f"{seed}{row['document_id']}".encode("utf-8")).hexdigest(),
    )
    selected = ordered[:size]
    payload = {
        "pilot_status": "exploratory_preliminary",
        "flow": "imagem→Qwen3-VL multimodal",
        "not_evidence_for": "OCR textual→SLM",
        "split": split,
        "size": len(selected),
        "seed": seed,
        "selection_algorithm": "sha256(str(seed)+document_id), ascending",
        "document_ids": [row["document_id"] for row in selected],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, output_path)
    return {**payload, "sample_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest()}


def freeze_validation_sample(
    manifest_path: Path, output_path: Path, size: int, seed: int,
) -> dict[str, object]:
    return freeze_sample(
        manifest_path=manifest_path,
        output_path=output_path,
        size=size,
        seed=seed,
        split="validation",
    )
