import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import blind_seo as B  # noqa: E402


def test_blind_review_round_trip_hides_arms_and_upserts_metrics(tmp_path):
    predictions = tmp_path / "predictions.jsonl"
    rows = []
    for pair_id in ("seo-1", "seo-2"):
        rows.extend([
            {
                "id": pair_id,
                "arm": "O",
                "task": "seo",
                "prediction": {"title": f"Original {pair_id}", "body": "Texto original"},
            },
            {
                "id": pair_id,
                "arm": "C",
                "task": "seo",
                "prediction": {"title": f"Otimizado {pair_id}", "body": "Texto otimizado"},
            },
        ])
    predictions.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )

    review_dir = tmp_path / "blind"
    B.prepare(predictions, review_dir, ["avaliador1", "avaliador2", "avaliador3"])

    key = json.loads((review_dir / "key.json").read_text(encoding="utf-8"))
    assert len(key["reviewers"]) == 3
    for review_file in sorted(review_dir.glob("reviewer-*.csv")):
        with review_file.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            review_rows = list(reader)
            header = " ".join(reader.fieldnames or [])
            assert "arm" not in header and "source" not in header
        assert len(review_rows) == 2
        for row in review_rows:
            row["choice"] = "tie"
            row["critical_loss_side"] = ""
        with review_file.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=B.REVIEW_FIELDS)
            writer.writeheader()
            writer.writerows(review_rows)

    results = tmp_path / "results.csv"
    with results.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=B.RESULT_FIELDS)
        writer.writeheader()
        writer.writerows([
            {"arm": "B", "task": "seo", "metric": "seo_score", "value": 0.7, "rep": 0},
            {
                "arm": "C",
                "task": "seo",
                "metric": "blind_preference_or_tie_rate",
                "value": 0,
                "rep": 0,
            },
        ])

    B.collect(review_dir, results)

    with results.open(newline="", encoding="utf-8") as handle:
        result_rows = list(csv.DictReader(handle))
    assert any(row["arm"] == "B" and row["metric"] == "seo_score" for row in result_rows)
    blind = {
        row["metric"]: float(row["value"])
        for row in result_rows
        if row["arm"] == "C" and row["task"] == "seo" and row["metric"].startswith("blind_")
    }
    blind["critical_factual_loss_rate"] = next(
        float(row["value"])
        for row in result_rows
        if row["metric"] == "critical_factual_loss_rate"
    )
    assert blind == {
        "blind_preference_or_tie_rate": 1.0,
        "blind_pairs": 2.0,
        "blind_raters": 3.0,
        "critical_factual_loss_rate": 0.0,
    }
