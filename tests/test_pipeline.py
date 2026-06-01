"""Testes de F2.A1 (destilação), F1.4 (run_all) e F3.1 (formatação QLoRA).

Sem rede e sem GPU: geração e treino são injetados/evitados; valida-se a lógica
pura (prompt, curadoria, split, avaliação, montagem de results, formatação SFT).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import distill_seo as D  # noqa: E402
from experiments import run_all as RA  # noqa: E402
from src import finetune_qlora as FT  # noqa: E402

OCR_SCHEMA = json.loads((ROOT / "schemas" / "ocr_record.schema.json").read_text())
_VALID_OCR = {"doc_type": "receipt", "merchant": "X", "date": "2026-01-01", "total": 1.0}


# --- F2.A1 destilação -----------------------------------------------------------


def test_build_seo_prompt_mentions_topic_and_keywords():
    p = D.build_seo_prompt("café", ["grão", "torra"])
    assert "café" in p and "grão" in p and "JSON" in p


def test_curate_filters_by_score():
    arts = [{"id": 1}, {"id": 2}, {"id": 3}]
    kept = D.curate(arts, min_score=0.5, score_fn=lambda a: 0.9 if a["id"] != 2 else 0.1)
    assert [a["id"] for a in kept] == [1, 3]


def test_split_by_topic_no_leakage():
    items = [{"topic": f"t{i}", "v": i} for i in range(10) for _ in range(2)]
    splits = D.split_by_topic(items, ratios=(0.6, 0.2, 0.2))
    topics = {s: {it["topic"] for it in v} for s, v in splits.items()}
    # nenhum tema aparece em mais de um split
    assert not (topics["train"] & topics["val"])
    assert not (topics["train"] & topics["test"])
    assert not (topics["val"] & topics["test"])


def test_split_ratios_must_sum_one():
    import pytest
    with pytest.raises(ValueError):
        D.split_by_topic([{"topic": "a"}], ratios=(0.5, 0.4, 0.4))


def test_distill_with_injected_generator():
    arts = D.distill(["café", "viagem"], n_per_topic=2,
                     gen_fn=lambda prompt, schema: dict(_VALID_OCR))
    assert len(arts) == 4
    assert all(a["topic"] in ("café", "viagem") for a in arts)


# --- F1.4 run_all ---------------------------------------------------------------


def test_evaluate_ocr_perfect():
    parsed = [_VALID_OCR, _VALID_OCR]
    golds = [_VALID_OCR, _VALID_OCR]
    m = RA.evaluate("ocr", parsed, golds, OCR_SCHEMA)
    assert m["sas"] == 1.0 and m["f1"] == 1.0


def test_evaluate_handles_failed_parse():
    parsed = [_VALID_OCR, "nao-é-dict"]
    golds = [_VALID_OCR, _VALID_OCR]
    m = RA.evaluate("ocr", parsed, golds, OCR_SCHEMA)
    assert m["sas"] == 0.5  # 1 de 2 válidos


def test_run_arm_builds_long_rows():
    dataset = [{"prompt": "p1", "gold": _VALID_OCR}, {"prompt": "p2", "gold": _VALID_OCR}]

    def gen(prompt):
        return {"output": json.dumps(_VALID_OCR), "cost_usd": 0.0, "latency_ms": 12.0}

    rows = RA.run_arm("B", "ocr", dataset, gen_fn=gen, reps=2)
    assert {r["metric"] for r in rows} >= {"sas", "f1", "cost_per_1k_usd",
                                           "latency_p50_ms", "latency_p95_ms"}
    assert {r["rep"] for r in rows} == {0, 1}
    assert all(r["arm"] == "B" and r["task"] == "ocr" for r in rows)


def test_run_arm_cascade_records_escalation():
    dataset = [{"prompt": "p", "gold": _VALID_OCR}]

    def gen(prompt):
        return {"output": json.dumps(_VALID_OCR), "cost_usd": 0.0,
                "latency_ms": 10.0, "escalated": True}

    rows = RA.run_arm("D", "ocr", dataset, gen_fn=gen, reps=1)
    assert any(r["metric"] == "escalation_rate" and r["value"] == 1.0 for r in rows)


def test_write_and_load_results(tmp_path):
    rows = [{"arm": "A", "task": "seo", "metric": "sas", "value": 1.0, "rep": 0}]
    path = tmp_path / "results.csv"
    RA.write_results(rows, path)
    RA.write_results(rows, path)  # append, sem reescrever cabeçalho
    lines = path.read_text().strip().splitlines()
    assert lines[0] == "arm,task,metric,value,rep"
    assert len(lines) == 3  # header + 2 linhas


def test_load_config_yaml():
    cfg = RA.load_config(ROOT / "experiments" / "configs" / "D.yaml")
    assert cfg["arm"] == "D" and cfg["generator"] == "cascade"


# --- F3.1 formatação de dados (treino exige GPU; só a preparação é testada) -----


def test_format_seo_example_roundtrip():
    art = {"topic": "café", "title": "T", "meta_description": "m"}
    txt = FT.format_seo_example(art)
    assert "café" in txt and '"title": "T"' in txt and "topic" not in txt.split("assistant")[1]


def test_format_ocr_example():
    rec = {"raw_text": "PADARIA SOL TOTAL 10", **_VALID_OCR}
    txt = FT.format_ocr_example(rec)
    assert "PADARIA SOL" in txt and '"merchant": "X"' in txt


def test_build_dataset_dispatch():
    seo = FT.build_dataset([{"topic": "x", "title": "t"}], "seo")
    ocr = FT.build_dataset([{"raw_text": "r", **_VALID_OCR}], "ocr")
    assert len(seo) == 1 and len(ocr) == 1
    import pytest
    with pytest.raises(ValueError):
        FT.build_dataset([], "traducao")
