from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence


DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[1] / "teste-sml"
CORD_SRC = DEFAULT_PROJECT_ROOT / "ocr-routing-poc" / "cord_pilot" / "src"
if str(CORD_SRC) not in sys.path:
    sys.path.insert(0, str(CORD_SRC))

from cord_pilot.evaluate import evaluate_batch  # noqa: E402
from cord_pilot.router_metrics import (  # noqa: E402
    document_complete,
    paired_bootstrap_difference,
)


def paired_contingency(
    candidate: Sequence[bool], gemini: Sequence[bool],
) -> dict[str, int]:
    if len(candidate) != len(gemini) or not candidate:
        raise ValueError("pares devem ter o mesmo tamanho positivo")
    return {
        "both_correct": sum(
            first and second
            for first, second in zip(candidate, gemini, strict=True)
        ),
        "candidate_only_correct": sum(
            first and not second
            for first, second in zip(candidate, gemini, strict=True)
        ),
        "gemini_only_correct": sum(
            not first and second
            for first, second in zip(candidate, gemini, strict=True)
        ),
        "both_incorrect": sum(
            not first and not second
            for first, second in zip(candidate, gemini, strict=True)
        ),
    }


def exact_mcnemar_pvalue(candidate_only: int, gemini_only: int) -> float:
    if candidate_only < 0 or gemini_only < 0:
        raise ValueError("contagens discordantes não podem ser negativas")
    discordant = candidate_only + gemini_only
    if discordant == 0:
        return 1.0
    tail = min(candidate_only, gemini_only)
    probability = sum(
        math.comb(discordant, value) for value in range(tail + 1)
    ) / (2 ** discordant)
    return min(1.0, 2.0 * probability)


def _load_predictions(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return list(payload["predictions"])


def _index(
    rows: Sequence[Mapping[str, Any]], name: str,
) -> dict[str, Mapping[str, Any]]:
    indexed = {str(row["document_id"]): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"{name} contém document_id duplicado")
    return indexed


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _latency(rows: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    values = sorted(float(row["generation_seconds"]) for row in rows)
    p95_index = math.ceil(0.95 * len(values)) - 1
    return {
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "p95_nearest_rank": values[p95_index],
        "min": values[0],
        "max": values[-1],
    }


def _model_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = evaluate_batch(rows)
    return {
        "document_complete": metrics["document_complete"],
        "total_string_em": metrics["total_string_em"],
        "item_description_em": metrics["item_description_em"],
        "item_quantity_em": metrics["item_quantity_em"],
        "item_amount_string_em": metrics["item_amount_string_em"],
        "failure": metrics["failure"],
        "total_hallucination": metrics["total_hallucination"],
        "generation_latency_seconds": _latency(rows),
    }


def _comparison(
    candidate: Sequence[bool],
    gemini: Sequence[bool],
    *,
    n_resamples: int,
    random_state: int,
) -> dict[str, Any]:
    contingency = paired_contingency(candidate, gemini)
    return {
        "candidate_minus_gemini": paired_bootstrap_difference(
            candidate,
            gemini,
            n_resamples=n_resamples,
            random_state=random_state,
        ),
        "contingency": contingency,
        "mcnemar_exact_two_sided_pvalue": exact_mcnemar_pvalue(
            contingency["candidate_only_correct"],
            contingency["gemini_only_correct"],
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compara Qianfan e Qwen separadamente contra Gemini no test."
    )
    parser.add_argument("--qianfan-results", type=Path, required=True)
    parser.add_argument("--qwen-results", type=Path, required=True)
    parser.add_argument("--gemini-results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-resamples", type=int, default=10_000)
    parser.add_argument("--random-state", type=int, default=20260823)
    args = parser.parse_args(argv)

    qianfan_rows = _load_predictions(args.qianfan_results)
    qwen_rows = _load_predictions(args.qwen_results)
    gemini_rows = _load_predictions(args.gemini_results)
    qianfan = _index(qianfan_rows, "Qianfan")
    qwen = _index(qwen_rows, "Qwen")
    gemini = _index(gemini_rows, "Gemini")
    if not qianfan or set(qianfan) != set(qwen) or set(qianfan) != set(gemini):
        raise ValueError("Qianfan, Qwen e Gemini devem conter os mesmos documentos")

    document_ids = list(qianfan)
    qianfan_correct = [
        document_complete(qianfan[document_id]) for document_id in document_ids
    ]
    qwen_correct = [
        document_complete(qwen[document_id]) for document_id in document_ids
    ]
    gemini_correct = [
        document_complete(gemini[document_id]) for document_id in document_ids
    ]

    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_documents": len(document_ids),
        "models": {
            "Qianfan-OCR": _model_metrics(qianfan_rows),
            "Qwen3-VL-4B-DoRA": _model_metrics(qwen_rows),
            "Gemini-3.7-Flash": _model_metrics(gemini_rows),
        },
        "primary_comparisons": {
            "Qianfan_vs_Gemini": _comparison(
                qianfan_correct,
                gemini_correct,
                n_resamples=args.bootstrap_resamples,
                random_state=args.random_state,
            ),
            "Qwen_vs_Gemini": _comparison(
                qwen_correct,
                gemini_correct,
                n_resamples=args.bootstrap_resamples,
                random_state=args.random_state,
            ),
        },
        "artifact_hashes": {
            "Qianfan-OCR": _sha256(args.qianfan_results),
            "Qwen3-VL-4B-DoRA": _sha256(args.qwen_results),
            "Gemini-3.7-Flash": _sha256(args.gemini_results),
        },
        "scope_note": (
            "Os contrastes principais são Qianfan×Gemini e Qwen×Gemini; "
            "Qianfan×Qwen é somente comparação descritiva."
        ),
    }
    _atomic_json(args.output, report)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
