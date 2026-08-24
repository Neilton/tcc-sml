"""Preparação do dataset SFT específico do contrato CORD-v1 total+items."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from .preflight import load_image_by_locator, validate_embedded_image


DEFAULT_PROMPT = (
    "Você recebe uma imagem de um recibo CORD-v1. Extraia somente o total final e os itens "
    "primários do menu.\n\n"
    "Retorne exatamente um objeto JSON com este formato:\n"
    '{"total": "texto exatamente como aparece ou null", "items": '
    '[{"description": "texto ou null", "quantity": "texto ou null", '
    '"amount": "texto ou null"}]}\n\n'
    "Preserve os valores como texto visível no documento, a ordem visual dos itens primários "
    "e use null quando um campo não estiver visível. Não invente valores nem escreva explicações."
)


def _raw_value(value: Any) -> str | None:
    if not isinstance(value, Mapping):
        return None
    raw = value.get("raw_value")
    if raw is None:
        return None
    text = str(raw)
    return text if text else None


def cord_target_from_gold(gold: Mapping[str, Any]) -> dict[str, Any]:
    """Converte normalized_gold para exatamente o schema usado no piloto B/L."""
    items = gold.get("items", [])
    if not isinstance(items, list):
        raise ValueError("normalized_gold.items deve ser uma lista")
    target_items = []
    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            raise ValueError(f"normalized_gold.items[{index}] deve ser objeto")
        amount = item.get("amount")
        target_items.append(
            {
                "description": item.get("description"),
                "quantity": item.get("quantity"),
                "amount": _raw_value(amount),
            }
        )
    return {"total": _raw_value(gold.get("total")), "items": target_items}


def split_training_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    seed: int = 42,
    validation_fraction: float = 0.2,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Divide somente o train elegível; os splits oficiais nunca entram no retorno."""
    if not 0 < validation_fraction < 1:
        raise ValueError("validation_fraction deve estar entre 0 e 1")
    eligible_train = [
        dict(row)
        for row in rows
        if bool(row.get("eligible")) and str(row.get("original_split")) == "train"
    ]
    if len(eligible_train) < 2:
        raise ValueError("são necessários ao menos dois exemplos train elegíveis")
    ordered = sorted(
        eligible_train,
        key=lambda row: hashlib.sha256(
            f"{seed}:{row['document_id']}".encode("utf-8")
        ).hexdigest(),
    )
    validation_size = min(len(ordered) - 1, max(1, math.ceil(len(ordered) * validation_fraction)))
    return ordered[validation_size:], ordered[:validation_size]


def build_sft_example(
    row: Mapping[str, Any],
    image_path: Path,
    prompt: str,
) -> dict[str, Any]:
    """Cria um registro compatível com o fluxo de mensagens do Qwen3-VL."""
    gold = row.get("normalized_gold")
    if not isinstance(gold, Mapping):
        raise ValueError("manifest row sem normalized_gold")
    target = cord_target_from_gold(gold)
    relative_image = image_path.as_posix()
    return {
        "task": "cord_total_items",
        "input": {"image": relative_image},
        "output": target,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": relative_image},
                    {"type": "text", "text": prompt},
                ],
            },
            {
                "role": "assistant",
                "content": [{"type": "text", "text": json.dumps(target, ensure_ascii=False)}],
            },
        ],
        "provenance": {
            "document_id": str(row["document_id"]),
            "original_split": str(row["original_split"]),
            "image_sha256": str(row["image_sha256"]),
            "gold_ref": row.get("gold_ref"),
            "gold_derivation": row.get("gold_derivation", "cord-v1"),
            "target_scope": row.get("target_scope", "total+items/menu"),
        },
    }


def _materialize_image(row: Mapping[str, Any], raw_root: Path, images_dir: Path) -> Path:
    image_bytes = load_image_by_locator(raw_root, row)
    digest = hashlib.sha256(image_bytes).hexdigest()
    expected = str(row["image_sha256"])
    if digest != expected:
        raise ValueError(f"hash da imagem divergente: {row['document_id']}")
    image_info = validate_embedded_image(image_bytes)
    suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp"}.get(
        str(image_info["format"]).upper(), ".img"
    )
    filename = f"{hashlib.sha256(str(row['document_id']).encode('utf-8')).hexdigest()}{suffix}"
    output = images_dir / filename
    if output.exists():
        if hashlib.sha256(output.read_bytes()).hexdigest() != digest:
            raise ValueError(f"arquivo materializado divergente: {output}")
        return output
    images_dir.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_bytes(image_bytes)
    os.replace(temporary, output)
    return output


def _write_jsonl(path: Path, examples: Sequence[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for example in examples:
            handle.write(json.dumps(example, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(temporary, path)


def prepare_cord_sft(
    manifest_path: Path,
    raw_root: Path,
    output_dir: Path,
    *,
    prompt_path: Path | None = None,
    seed: int = 42,
    validation_fraction: float = 0.2,
) -> dict[str, Any]:
    """Materializa imagens e grava train/model_val para o adapter CORD dedicado."""
    rows = [
        json.loads(line)
        for line in manifest_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    train_rows, val_rows = split_training_rows(
        rows, seed=seed, validation_fraction=validation_fraction
    )
    prompt = (
        prompt_path.read_text(encoding="utf-8") if prompt_path else DEFAULT_PROMPT
    ).strip()
    if not prompt:
        raise ValueError("prompt CORD vazio")

    images_dir = output_dir / "images"
    examples_by_split: dict[str, list[dict[str, Any]]] = {"train": [], "model_val": []}
    for split_name, split_rows in (("train", train_rows), ("model_val", val_rows)):
        for row in split_rows:
            materialized = _materialize_image(row, raw_root, images_dir)
            relative = materialized.relative_to(output_dir)
            examples_by_split[split_name].append(build_sft_example(row, relative, prompt))

    train_path = output_dir / "train.jsonl"
    val_path = output_dir / "model_val.jsonl"
    _write_jsonl(train_path, examples_by_split["train"])
    _write_jsonl(val_path, examples_by_split["model_val"])
    summary = {
        "dataset": "cord-v1",
        "task": "cord_total_items",
        "target_scope": "total+items/menu",
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "seed": seed,
        "validation_fraction": validation_fraction,
        "official_train_eligible": len(train_rows) + len(val_rows),
        "train_examples": len(train_rows),
        "model_val_examples": len(val_rows),
        "official_validation_used": False,
        "official_test_used": False,
        "files": {"train": str(train_path), "model_val": str(val_path)},
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "dataset_manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return summary


def _default_root() -> Path:
    return Path(__file__).resolve().parents[4]


def main(argv: Sequence[str] | None = None) -> int:
    root = _default_root()
    parser = argparse.ArgumentParser(description="Prepara SFT CORD-v1 para Qwen3-VL")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=root / "ocr-routing-poc/cord_pilot/runs/2026-08-12-manifest/manifest.jsonl",
    )
    parser.add_argument(
        "--raw-root",
        type=Path,
        default=root / "data/raw/ocr/shaip/cord-v1",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "ocr-routing-poc/cord_pilot/runs/cord-sft-v1",
    )
    parser.add_argument(
        "--prompt",
        type=Path,
        default=root / "ocr-routing-poc/cord_pilot/prompts/extract_total_items_v1.txt",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--validation-fraction", type=float, default=0.2)
    args = parser.parse_args(argv)
    summary = prepare_cord_sft(
        args.manifest,
        args.raw_root,
        args.output,
        prompt_path=args.prompt,
        seed=args.seed,
        validation_fraction=args.validation_fraction,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
