from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

CORD_ROOT = Path(__file__).resolve().parents[1]
SRC = CORD_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cord_pilot.router_metrics import (  # noqa: E402
    compare_routed_predictions,
    document_complete,
    paired_bootstrap_difference,
)


def _load(path: Path) -> list[dict]:
    return list(json.loads(path.read_text(encoding="utf-8"))["predictions"])


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _contingency(first: list[bool], second: list[bool]) -> dict[str, int]:
    return {
        "both_correct": sum(a and b for a, b in zip(first, second, strict=True)),
        "first_only_correct": sum(a and not b for a, b in zip(first, second, strict=True)),
        "second_only_correct": sum(not a and b for a, b in zip(first, second, strict=True)),
        "both_incorrect": sum(not a and not b for a, b in zip(first, second, strict=True)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Produz comparação final pareada S-L-H.")
    parser.add_argument("--local-results", type=Path, required=True)
    parser.add_argument("--external-results", type=Path, required=True)
    parser.add_argument("--hybrid-results", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--bootstrap-resamples", type=int, default=10_000)
    parser.add_argument("--random-state", type=int, default=20260823)
    args = parser.parse_args()

    local_rows = _load(args.local_results)
    external_rows = _load(args.external_results)
    hybrid_rows = _load(args.hybrid_results)
    local = {row["document_id"]: row for row in local_rows}
    external = {row["document_id"]: row for row in external_rows}
    hybrid = {row["document_id"]: row for row in hybrid_rows}
    if set(local) != set(external) or set(local) != set(hybrid):
        raise ValueError("S, L e H não estão pareados")
    document_ids = list(local)
    s = [document_complete(local[document_id]) for document_id in document_ids]
    l = [document_complete(external[document_id]) for document_id in document_ids]
    h = [document_complete(hybrid[document_id]) for document_id in document_ids]

    comparison = compare_routed_predictions(local_rows, external_rows, hybrid_rows)
    comparison["bootstrap_paired"] = {
        "S_minus_L": paired_bootstrap_difference(
            s, l, n_resamples=args.bootstrap_resamples, random_state=args.random_state,
        ),
        "H_minus_L": paired_bootstrap_difference(
            h, l, n_resamples=args.bootstrap_resamples, random_state=args.random_state,
        ),
        "H_minus_S": paired_bootstrap_difference(
            h, s, n_resamples=args.bootstrap_resamples, random_state=args.random_state,
        ),
    }
    comparison["artifact_hashes"] = {
        "S": _sha256(args.local_results),
        "L": _sha256(args.external_results),
        "H": _sha256(args.hybrid_results),
    }
    comparison["created_at_utc"] = datetime.now(timezone.utc).isoformat()

    output_dir = args.output_dir
    _atomic_json(output_dir / "final_comparison.json", comparison)
    _atomic_json(output_dir / "paired_contingency.json", {
        "S_vs_L": _contingency(s, l),
        "H_vs_L": _contingency(h, l),
        "H_vs_S": _contingency(h, s),
    })
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "final_tables.csv"
    temporary = csv_path.with_suffix(".csv.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "document_id", "S_correct", "L_correct", "H_correct", "route", "api_cost_usd",
        ])
        writer.writeheader()
        for document_id, s_ok, l_ok, h_ok in zip(document_ids, s, l, h, strict=True):
            h_row = hybrid[document_id]
            writer.writerow({
                "document_id": document_id,
                "S_correct": int(s_ok),
                "L_correct": int(l_ok),
                "H_correct": int(h_ok),
                "route": h_row.get("route"),
                "api_cost_usd": float((h_row.get("api") or {}).get("cost_usd") or 0.0),
            })
    os.replace(temporary, csv_path)
    print(json.dumps(comparison, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
