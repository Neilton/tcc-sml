import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_thesis as C  # noqa: E402


def _evidence(tmp_path, *, text_accuracy=0.81):
    for task in ("seo", "ocr"):
        for split in ("train", "val", "test"):
            path = tmp_path / "data" / task / split / f"{task}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}\n")
    adapter = tmp_path / "adapters/qwen3-vl-tcc-4b"
    adapter.mkdir(parents=True)
    (adapter / "adapter_config.json").write_text("{}")
    (adapter / "training_manifest.json").write_text(json.dumps({"best_eval_loss": 1.0}))

    rows = [
        ("O", "seo", "seo_score", 0.60),
        ("B", "seo", "seo_score", 0.65),
        ("C", "seo", "seo_score", 0.75),
        ("C", "seo", "sas", 0.99),
        ("C", "seo", "blind_preference_or_tie_rate", 0.60),
        ("C", "seo", "blind_pairs", 50),
        ("C", "seo", "blind_raters", 3),
        ("C", "seo", "critical_factual_loss_rate", 0.0),
        ("B", "ocr", "text_accuracy", 0.75),
        ("B", "ocr", "f1", 0.74),
        ("C", "ocr", "text_accuracy", text_accuracy),
        ("C", "ocr", "f1", 0.82),
        ("C", "ocr", "sas", 0.99),
    ]
    results = tmp_path / "results.csv"
    with results.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["arm", "task", "metric", "value", "rep"])
        writer.writeheader()
        writer.writerows(
            {"arm": arm, "task": task, "metric": metric, "value": value, "rep": 0}
            for arm, task, metric, value in rows
        )
    return results


def test_current_multitask_criteria_can_confirm(tmp_path):
    result = C.audit(tmp_path, _evidence(tmp_path))
    assert result["status"] == "CONFIRMADA"
    assert all(passed is True for _, passed, _ in result["preparation"])
    assert all(passed is True for _, passed, _ in result["gates"])


def test_missing_evidence_is_inconclusive(tmp_path):
    result = C.audit(tmp_path, tmp_path / "missing.csv")
    assert result["status"] == "INCONCLUSIVA"


def test_complete_evidence_below_ocr_target_refutes(tmp_path):
    result = C.audit(tmp_path, _evidence(tmp_path, text_accuracy=0.79))
    assert result["status"] == "REFUTADA"
