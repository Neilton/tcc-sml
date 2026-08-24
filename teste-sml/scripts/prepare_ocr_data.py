#!/usr/bin/env python3
"""Prepara fila OCR visual e promove apenas gold revisado por humano."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.ocr_local import extract_text  # noqa: E402
from scripts.distill_seo import split_by_group  # noqa: E402


def parse_total(value: Any) -> float:
    text = str(value).strip().replace(" ", "")
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    return float(text)


def prepare_queue(
    source_root: str | Path,
    review_path: str | Path,
    *,
    limit: int = 100,
    engine: str = "tesseract",
) -> tuple[list[dict[str, Any]], int]:
    """Pré-anota imagens; a transcrição automática nunca sai como aprovada."""
    source_root, review_path = Path(source_root), Path(review_path)
    images = source_root / "1_Images"
    annotations = source_root / "2_Annotations_Json"
    rows: list[dict[str, Any]] = []
    skipped = 0
    for annotation_path in sorted(annotations.glob("*.txt")):
        if len(rows) >= limit:
            break
        image_path = next(
            (images / f"{annotation_path.stem}{suffix}" for suffix in (".jpg", ".png", ".jpeg")
             if (images / f"{annotation_path.stem}{suffix}").is_file()),
            None,
        )
        try:
            annotation = json.loads(annotation_path.read_text(encoding="utf-8"))
            if image_path is None or not all(annotation.get(k) for k in ("company", "date", "total")):
                raise ValueError("par incompleto")
            transcription = extract_text(image_path, engine=engine)
            if not transcription:
                raise ValueError("OCR vazio")
            output = {
                "transcription": transcription,
                "doc_type": "invoice" if annotation.get("invoice_number") else "receipt",
                "merchant": str(annotation["company"]).strip(),
                "date": str(annotation["date"]).strip(),
                "currency": "EUR",
                "total": parse_total(annotation["total"]),
            }
            if annotation.get("address"):
                output["address"] = str(annotation["address"]).strip()
            relative_image = os.path.relpath(image_path.resolve(), review_path.parent.resolve())
            rows.append({
                "id": annotation_path.stem,
                "source": "InvoicesReceiptsPT",
                "review_status": "pending",
                "input": {"image": relative_image},
                "output": output,
            })
        except Exception as exc:
            skipped += 1
            print(f"[aviso] {annotation_path.name}: {exc}", file=sys.stderr)
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    return rows, skipped


def promote(review_path: str | Path, out_root: str | Path = "data/ocr") -> int:
    """Valida e divide somente exemplos explicitamente aprovados."""
    from jsonschema import Draft202012Validator

    review_path, out_root = Path(review_path), Path(out_root)
    schema = json.loads((_ROOT / "schemas" / "ocr_record.schema.json").read_text())
    rows = [json.loads(line) for line in review_path.read_text().splitlines() if line.strip()]
    approved = []
    for row in rows:
        if row.get("review_status") != "approved":
            continue
        errors = list(Draft202012Validator(schema).iter_errors(row.get("output", {})))
        if errors:
            raise ValueError(f"{row.get('id')}: gold inválido: {errors[0].message}")
        image = (review_path.parent / row["input"]["image"]).resolve()
        if not image.is_file():
            raise FileNotFoundError(image)
        row["_image_abs"] = image
        approved.append(row)
    if not approved:
        raise ValueError("nenhum OCR com review_status=approved")

    # ponytail: merchant é o proxy disponível; use template_id quando o corpus o fornecer.
    splits = split_by_group(
        approved,
        group_fn=lambda row: str(row["output"]["merchant"]).strip().casefold(),
    )
    for name, items in splits.items():
        target = out_root / name / "ocr.jsonl"
        target.parent.mkdir(parents=True, exist_ok=True)
        clean = []
        for row in items:
            image = row.pop("_image_abs")
            row["input"]["image"] = os.path.relpath(image, target.parent.resolve())
            clean.append(row)
        target.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in clean),
            encoding="utf-8",
        )
    return len(approved)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="data/raw/invoices_receipts_pt")
    parser.add_argument("--review-out", default="data/ocr/review/ocr.jsonl")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--engine", default="tesseract", choices=["tesseract", "paddle"])
    parser.add_argument("--promote", help="fila revisada; promove somente status=approved")
    parser.add_argument("--out", default="data/ocr")
    args = parser.parse_args(argv)
    try:
        if args.promote:
            count = promote(args.promote, args.out)
            print(f"[OK] {count} documentos aprovados promovidos")
        else:
            rows, skipped = prepare_queue(
                args.source, args.review_out, limit=args.limit, engine=args.engine
            )
            print(f"[OK] fila criada: {len(rows)} pendentes, {skipped} ignorados")
            print("[atenção] corpus PT-PT: serve ao piloto, não prova generalização PT-BR")
        return 0
    except Exception as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
