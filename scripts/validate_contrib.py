#!/usr/bin/env python3
"""Valida um lote de dados contribuídos (data/contrib/README.md).

Detecta o cenário pelo conteúdo (gold com body→seo, doc_type→ocr,
intent→voice) e valida cada linha contra o schema correspondente.

Uso:
    python scripts/validate_contrib.py ocr_maria_01.json [outro.json ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema

_ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "seo": _ROOT / "schemas" / "seo_article.schema.json",
    "ocr": _ROOT / "schemas" / "ocr_record.schema.json",
    "voice": _ROOT / "schemas" / "voice_command.schema.json",
}


def detect_task(gold: dict) -> str | None:
    if "body" in gold:
        return "seo"
    if "doc_type" in gold:
        return "ocr"
    if "intent" in gold:
        return "voice"
    return None


def validate_file(path: Path) -> int:
    rows = json.loads(path.read_text())
    if isinstance(rows, dict):
        rows = [rows]
    errors = 0
    for i, row in enumerate(rows):
        gold = row.get("gold")
        if not isinstance(gold, dict):
            print(f"  [linha {i}] sem campo 'gold' (objeto) — veja o exemplo")
            errors += 1
            continue
        task = detect_task(gold)
        if task is None:
            print(f"  [linha {i}] cenário não identificado pelo gold")
            errors += 1
            continue
        schema = json.loads(SCHEMAS[task].read_text())
        v = jsonschema.Draft202012Validator(schema)
        for err in v.iter_errors(gold):
            loc = "/".join(str(p) for p in err.path) or "(raiz)"
            print(f"  [linha {i}][{task}] {loc}: {err.message[:120]}")
            errors += 1
        if task == "ocr" and not (row.get("raw_text") or row.get("raw_text_path")):
            print(f"  [linha {i}][ocr] falta raw_text ou raw_text_path")
            errors += 1
    status = "OK" if errors == 0 else f"{errors} erro(s)"
    print(f"[{status}] {path.name}: {len(rows)} linha(s)")
    return errors


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    total = sum(validate_file(Path(a)) for a in argv)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
