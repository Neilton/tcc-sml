#!/usr/bin/env python3
"""Verifica as evidências do experimento Qwen3-VL multitarefa atual."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TASKS = ("seo", "ocr")


def _nonempty_json(path: Path) -> bool:
    try:
        return bool(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return False


def _nonempty_jsonl(path: Path) -> bool:
    try:
        return any(json.loads(line) is not None for line in path.read_text().splitlines() if line.strip())
    except (OSError, json.JSONDecodeError):
        return False


def _load_results(path: Path) -> dict[tuple[str, str, str], list[float]]:
    grouped: dict[tuple[str, str, str], list[float]] = {}
    if not path.is_file():
        return grouped
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            try:
                key = (row["arm"], row["task"], row["metric"])
                grouped.setdefault(key, []).append(float(row["value"]))
            except (KeyError, TypeError, ValueError):
                continue
    return grouped


def _metric(
    results: dict[tuple[str, str, str], list[float]],
    arm: str,
    task: str,
    metric: str,
) -> float | None:
    values = results.get((arm, task, metric), [])
    return mean(values) if values else None


def _minimum(name: str, value: float | None, target: float) -> tuple[str, bool | None, str]:
    return (
        name,
        None if value is None else value >= target,
        "sem medição" if value is None else f"{value:.3f} (meta >= {target:.3f})",
    )


def _improvement(
    results: dict[tuple[str, str, str], list[float]],
    task: str,
    metric: str,
) -> tuple[str, bool | None, str]:
    base = _metric(results, "B", task, metric)
    tuned = _metric(results, "C", task, metric)
    detail = "faltam B e/ou C" if base is None or tuned is None else f"B={base:.3f}; C={tuned:.3f}"
    return f"C > B ({task}/{metric})", None if base is None or tuned is None else tuned > base, detail


def audit(root: Path, results_path: Path) -> dict[str, Any]:
    results = _load_results(results_path)
    preparation: list[tuple[str, bool, str]] = []
    gates: list[tuple[str, bool | None, str]] = []

    for task in TASKS:
        for split in ("train", "val", "test"):
            path = root / "data" / task / split / f"{task}.jsonl"
            preparation.append((f"{task}/{split}", _nonempty_jsonl(path), str(path)))

    adapter = root / "adapters" / "qwen3-vl-tcc-4b"
    preparation.extend([
        ("adapter multitarefa", (adapter / "adapter_config.json").is_file(), str(adapter)),
        ("manifesto de treino", _nonempty_json(adapter / "training_manifest.json"), str(adapter)),
    ])

    gates.extend([
        _minimum("OCR acurácia textual", _metric(results, "C", "ocr", "text_accuracy"), 0.80),
        _minimum("OCR macro-F1", _metric(results, "C", "ocr", "f1"), 0.80),
        _minimum("OCR SAS", _metric(results, "C", "ocr", "sas"), 0.99),
        _minimum("SEO SAS", _metric(results, "C", "seo", "sas"), 0.99),
    ])

    original = _metric(results, "O", "seo", "seo_score")
    tuned = _metric(results, "C", "seo", "seo_score")
    gain = None if original is None or tuned is None else tuned - original
    gates.append(_minimum("SEO ganho sobre original", gain, 0.10))

    preference = _metric(results, "C", "seo", "blind_preference_or_tie_rate")
    pairs = _metric(results, "C", "seo", "blind_pairs")
    raters = _metric(results, "C", "seo", "blind_raters")
    factual_loss = _metric(results, "C", "seo", "critical_factual_loss_rate")
    blind_values = (preference, pairs, raters, factual_loss)
    gates.append((
        "SEO avaliação cega",
        None if any(value is None for value in blind_values) else (
            preference >= 0.60 and pairs >= 50 and raters >= 3 and factual_loss == 0
        ),
        "faltam preferência/pares/avaliadores/perda factual" if any(
            value is None for value in blind_values
        ) else (
            f"preferência/empate={preference:.3f}; pares={pairs:.0f}; "
            f"avaliadores={raters:.0f}; perda factual={factual_loss:.3f}"
        ),
    ))

    gates.extend([
        _improvement(results, "seo", "seo_score"),
        _improvement(results, "ocr", "text_accuracy"),
        _improvement(results, "ocr", "f1"),
    ])

    prepared = all(passed for _, passed, _ in preparation)
    known = [passed for _, passed, _ in gates if passed is not None]
    if not prepared or len(known) != len(gates):
        status = "INCONCLUSIVA"
    elif all(known):
        status = "CONFIRMADA"
    else:
        status = "REFUTADA"
    return {"status": status, "preparation": preparation, "gates": gates}


def _mark(value: bool | None) -> str:
    return "PASS" if value is True else "FAIL" if value is False else "PENDENTE"


def report(result: dict[str, Any]) -> None:
    print("Preparação")
    for name, passed, detail in result["preparation"]:
        print(f"  [{_mark(passed)}] {name}: {detail}")
    print("\nCritérios falsificáveis")
    for name, passed, detail in result["gates"]:
        print(f"  [{_mark(passed)}] {name}: {detail}")
    print(f"\nSTATUS DA TESE: {result['status']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate de evidência do Qwen3-VL multitarefa")
    parser.add_argument("--results", type=Path, default=ROOT / "results" / "results.csv")
    args = parser.parse_args()
    result = audit(ROOT, args.results)
    report(result)
    return {"CONFIRMADA": 0, "REFUTADA": 1, "INCONCLUSIVA": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
