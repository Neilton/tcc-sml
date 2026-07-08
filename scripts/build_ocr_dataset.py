#!/usr/bin/env python3
"""F2.B1 — Constrói a base OCR (Tarefa B) a partir do CORD-v2 (público, HF).

Pipeline fiel ao protocolo (§3.4 do paper): imagem → OCR local (Tesseract,
engine fixa em todos os braços) → gold estruturado por campo (do gt_parse).

Saída:
    data/ocr/raw_text/cord_<split>_<i>.txt      (texto bruto do OCR)
    data/ocr/<train|val|test>/ocr.json          (linhas: raw_text + gold)

Cada linha segue o formato consumido por src/finetune_qlora.py
(format_ocr_example): campos gold no nível raiz + "raw_text" inline.

Uso:
    python scripts/build_ocr_dataset.py            # dataset completo (800/100/100)
    python scripts/build_ocr_dataset.py --limit 20 # amostra p/ validar pipeline
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

SPLITS = {"train": "train", "val": "validation", "test": "test"}
_NUM_GROUPED = re.compile(r"^\d{1,3}([.,]\d{3})+$")


def parse_price(v: object) -> float | None:
    """Preço do CORD (formato indonésio: '60.000' = 60000; sem centavos)."""
    if v is None:
        return None
    s = str(v).strip().replace(" ", "")
    if not s:
        return None
    neg = s.startswith("-")
    s = s.lstrip("-")
    if _NUM_GROUPED.match(s):
        s = s.replace(".", "").replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        val = float(s)
    except ValueError:
        return None
    return -val if neg else val


def _as_list(x: object) -> list:
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def gt_to_gold(gt_parse: dict) -> dict:
    """Mapeia o gt_parse do CORD para o schema ocr_record do projeto."""
    items = []
    for m in _as_list(gt_parse.get("menu")):
        if not isinstance(m, dict):
            continue
        item: dict = {"description": str(m.get("nm", "")).strip()}
        qty = m.get("cnt")
        if qty is not None:
            q = parse_price(qty)
            if q is not None:
                item["quantity"] = int(q) if float(q).is_integer() else q
        amount = parse_price(m.get("price"))
        if amount is not None:
            item["amount"] = amount
        items.append(item)
    total = parse_price((gt_parse.get("total") or {}).get("total_price"))
    gold = {"doc_type": "receipt", "currency": "IDR", "items": items}
    if total is not None:
        gold["total"] = total
    return gold


def build(limit: int | None = None) -> None:
    import pytesseract
    from datasets import load_dataset

    raw_dir = _ROOT / "data" / "ocr" / "raw_text"
    raw_dir.mkdir(parents=True, exist_ok=True)

    counts = {}
    for split, hf_split in SPLITS.items():
        ds = load_dataset("naver-clova-ix/cord-v2", split=hf_split)
        if limit:
            ds = ds.select(range(min(limit, len(ds))))
        rows = []
        for i, rec in enumerate(ds):
            gt = json.loads(rec["ground_truth"])
            raw_text = pytesseract.image_to_string(rec["image"]).strip()
            if not raw_text:
                continue  # OCR vazio não serve nem p/ treino nem p/ F1
            rel = f"data/ocr/raw_text/cord_{split}_{i:04d}.txt"
            (_ROOT / rel).write_text(raw_text)
            row = {
                "id": f"cord_{split}_{i:04d}",
                "split": split,
                "dataset_source": "cord-v2",
                "source_url": "https://huggingface.co/datasets/naver-clova-ix/cord-v2",
                "license": "CC-BY-4.0",
                "ocr_engine": "tesseract",
                "raw_text_path": rel,
                "raw_text": raw_text,
                **gt_to_gold(gt.get("gt_parse", {})),
            }
            rows.append(row)
            if (i + 1) % 50 == 0:
                print(f"[{split}] {i + 1}/{len(ds)}", flush=True)
        out = _ROOT / "data" / "ocr" / split
        out.mkdir(parents=True, exist_ok=True)
        (out / "ocr.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        counts[split] = len(rows)
        print(f"[OK] {split}: {len(rows)} docs → {out / 'ocr.json'}", flush=True)

    print(f"\n[OK] Base OCR pronta: {counts}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Base OCR da Tarefa B (CORD-v2).")
    p.add_argument("--limit", type=int, default=None, help="docs por split (debug)")
    args = p.parse_args()
    sys.exit(build(args.limit))
