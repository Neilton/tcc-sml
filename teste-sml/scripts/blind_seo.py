#!/usr/bin/env python3
"""Prepara e consolida a avaliação cega entre SEO original (O) e ajustado (C)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

REVIEW_FIELDS = [
    "pair_id",
    "left_title",
    "left_body",
    "right_title",
    "right_body",
    "choice",
    "critical_loss_side",
]
RESULT_FIELDS = ["arm", "task", "metric", "value", "rep"]
BLIND_METRICS = (
    "blind_preference_or_tie_rate",
    "blind_pairs",
    "blind_raters",
    "critical_factual_loss_rate",
)


def _load_pairs(path: Path) -> dict[str, dict[str, Mapping[str, Any]]]:
    pairs: dict[str, dict[str, Mapping[str, Any]]] = {}
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            arm = row.get("arm")
            if row.get("task") != "seo" or arm not in {"O", "C"}:
                continue
            pair_id = str(row.get("id", "")).strip()
            prediction = row.get("prediction")
            if not pair_id or not isinstance(prediction, Mapping):
                raise ValueError(f"{path}:{line_number}: id/prediction inválidos")
            if arm in pairs.setdefault(pair_id, {}):
                raise ValueError(f"previsão duplicada: {pair_id}/{arm}")
            pairs[pair_id][arm] = prediction

    if not pairs:
        raise ValueError("nenhuma previsão SEO dos braços O/C")
    incomplete = [pair_id for pair_id, arms in pairs.items() if set(arms) != {"O", "C"}]
    if incomplete:
        raise ValueError(f"pares sem O e C: {', '.join(sorted(incomplete))}")
    return pairs


def _c_side(reviewer: str, pair_id: str) -> str:
    digest = hashlib.sha256(f"{reviewer}\0{pair_id}".encode()).digest()
    return "left" if digest[0] & 1 else "right"


def prepare(
    predictions_path: str | Path,
    out_dir: str | Path,
    reviewers: Sequence[str],
) -> dict[str, int]:
    """Gera uma planilha cega por avaliador e uma chave privada separada."""
    predictions_path, out_dir = Path(predictions_path), Path(out_dir)
    names = [name.strip() for name in reviewers]
    if not names or any(not name for name in names) or len(names) != len(set(names)):
        raise ValueError("avaliadores devem ser únicos e não vazios")
    pairs = _load_pairs(predictions_path)
    destinations = [out_dir / f"reviewer-{index}.csv" for index in range(1, len(names) + 1)]
    destinations.append(out_dir / "key.json")
    existing = [str(path) for path in destinations if path.exists()]
    if existing:
        raise FileExistsError(f"arquivos já existem: {', '.join(existing)}")

    out_dir.mkdir(parents=True, exist_ok=True)
    key: dict[str, Any] = {"version": 1, "reviewers": {}}
    for index, reviewer in enumerate(names, 1):
        filename = f"reviewer-{index}.csv"
        mappings: dict[str, dict[str, str]] = {}
        rows = []
        for pair_id, arms in sorted(pairs.items()):
            c_side = _c_side(reviewer, pair_id)
            left_arm, right_arm = ("C", "O") if c_side == "left" else ("O", "C")
            left, right = arms[left_arm], arms[right_arm]
            rows.append({
                "pair_id": pair_id,
                "left_title": str(left.get("title", "")),
                "left_body": str(left.get("body", "")),
                "right_title": str(right.get("title", "")),
                "right_body": str(right.get("body", "")),
                "choice": "",
                "critical_loss_side": "",
            })
            mappings[pair_id] = {"left_arm": left_arm, "right_arm": right_arm}
        with (out_dir / filename).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        key["reviewers"][filename] = {"name": reviewer, "pairs": mappings}

    (out_dir / "key.json").write_text(
        json.dumps(key, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {"pairs": len(pairs), "reviewers": len(names)}


def _upsert_results(path: Path, metrics: Mapping[str, float]) -> None:
    rows: list[dict[str, str]] = []
    if path.exists():
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != RESULT_FIELDS:
                raise ValueError(f"cabeçalho inválido em {path}")
            rows = [
                row
                for row in reader
                if not (
                    row.get("arm") == "C"
                    and row.get("task") == "seo"
                    and row.get("metric") in BLIND_METRICS
                )
            ]
    rows.extend(
        {
            "arm": "C",
            "task": "seo",
            "metric": metric,
            "value": f"{value:.12g}",
            "rep": "0",
        }
        for metric, value in metrics.items()
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def collect(review_dir: str | Path, results_path: str | Path) -> dict[str, float]:
    """Valida respostas cegas, calcula as quatro métricas e atualiza results.csv."""
    review_dir, results_path = Path(review_dir), Path(results_path)
    key = json.loads((review_dir / "key.json").read_text(encoding="utf-8"))
    reviewers = key.get("reviewers")
    if not isinstance(reviewers, Mapping) or not reviewers:
        raise ValueError("chave sem avaliadores")

    judgments = favorable = factual_losses = 0
    completed_pairs: set[str] = set()
    completed_reviewers: set[str] = set()
    for filename, reviewer in reviewers.items():
        mappings = reviewer.get("pairs", {})
        seen: set[str] = set()
        with (review_dir / filename).open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != REVIEW_FIELDS:
                raise ValueError(f"cabeçalho inválido em {filename}")
            for row in reader:
                pair_id = row["pair_id"].strip()
                if pair_id in seen or pair_id not in mappings:
                    raise ValueError(f"par inválido ou duplicado em {filename}: {pair_id}")
                seen.add(pair_id)
                choice = row["choice"].strip().lower()
                loss = row["critical_loss_side"].strip().lower()
                if not choice:
                    if loss:
                        raise ValueError(f"perda marcada sem escolha em {filename}: {pair_id}")
                    continue
                if choice not in {"left", "right", "tie"}:
                    raise ValueError(f"choice inválido em {filename}: {pair_id}")
                if loss not in {"", "left", "right", "both"}:
                    raise ValueError(f"critical_loss_side inválido em {filename}: {pair_id}")
                c_side = "left" if mappings[pair_id]["left_arm"] == "C" else "right"
                judgments += 1
                favorable += choice in {c_side, "tie"}
                factual_losses += loss in {c_side, "both"}
                completed_pairs.add(pair_id)
                completed_reviewers.add(str(reviewer.get("name", filename)))

    if not judgments:
        raise ValueError("nenhuma avaliação preenchida")
    metrics = {
        "blind_preference_or_tie_rate": favorable / judgments,
        "blind_pairs": float(len(completed_pairs)),
        "blind_raters": float(len(completed_reviewers)),
        "critical_factual_loss_rate": factual_losses / judgments,
    }
    _upsert_results(results_path, metrics)
    return metrics


def _main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    prepare_parser = subparsers.add_parser("prepare", help="gerar planilhas cegas")
    prepare_parser.add_argument("--predictions", type=Path, default=Path("results/predictions.jsonl"))
    prepare_parser.add_argument("--out", type=Path, default=Path("results/blind"))
    prepare_parser.add_argument("--reviewers", nargs="+", required=True)
    collect_parser = subparsers.add_parser("collect", help="consolidar planilhas preenchidas")
    collect_parser.add_argument("--dir", type=Path, default=Path("results/blind"))
    collect_parser.add_argument("--results", type=Path, default=Path("results/results.csv"))
    args = parser.parse_args(argv)

    try:
        if args.command == "prepare":
            summary = prepare(args.predictions, args.out, args.reviewers)
            print(f"[OK] {summary['pairs']} pares para {summary['reviewers']} avaliadores em {args.out}")
        else:
            metrics = collect(args.dir, args.results)
            print(f"[OK] {len(metrics)} métricas cegas gravadas em {args.results}")
        return 0
    except Exception as exc:  # noqa: BLE001 — CLI com erro legível
        print(f"[FALHA] {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
