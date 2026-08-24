from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cord_pilot.complexity import GROUP_ORDER, complexity_group, evaluate_by_complexity


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit CORD metrics by gold item-count complexity.")
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--train-jsonl", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    prediction_document = json.loads(args.predictions.read_text(encoding="utf-8"))
    predictions = prediction_document["predictions"]
    train_rows = _read_jsonl(args.train_jsonl)
    train_counts = Counter(complexity_group(row) for row in train_rows)
    result = {
        "protocol": {
            "group_definition": "gold item count: 1; 2-3; 4+",
            "train_source": str(args.train_jsonl),
            "prediction_source": str(args.predictions),
            "groups": GROUP_ORDER,
            "status": "exploratory_diagnostic",
        },
        "train_distribution": {
            name: {"count": train_counts.get(name, 0), "rate": train_counts.get(name, 0) / len(train_rows)}
            for name in GROUP_ORDER
        },
        "validation_metrics_by_group": evaluate_by_complexity(predictions),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["train_distribution"], ensure_ascii=False))
    print(json.dumps(result["validation_metrics_by_group"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
