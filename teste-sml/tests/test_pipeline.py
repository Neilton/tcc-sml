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
_VALID_OCR = {"transcription": "RECIBO X TOTAL 1", "doc_type": "receipt", "merchant": "X", "date": "2026-01-01", "total": 1.0}
_VALID_SEO = {
    "title": "Guia completo para preparar um bom café coado",
    "meta_description": "Aprenda a preparar café coado com proporção, moagem e temperatura adequadas para obter uma bebida equilibrada em casa.",
    "key_takeaways": ["a", "b", "c", "d"],
    "headings": [{"level": 1, "text": "Café coado"}, {"level": 2, "text": "Preparo"}],
    "body": "café " * 600,
    "tables": [],
    "faq": [],
    "jsonld": [{"@type": "Article"}],
}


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
    assert m["sas"] == 1.0 and m["f1"] == 1.0 and m["text_accuracy"] == 1.0


def test_evaluate_handles_failed_parse():
    parsed = [_VALID_OCR, "nao-é-dict"]
    golds = [_VALID_OCR, _VALID_OCR]
    m = RA.evaluate("ocr", parsed, golds, OCR_SCHEMA)
    assert m["sas"] == 0.5  # 1 de 2 válidos


def test_load_test_dataset_resolves_ocr_image(tmp_path):
    image = tmp_path / "receipt.png"
    image.write_bytes(b"image")
    dataset = tmp_path / "test/ocr.jsonl"
    dataset.parent.mkdir()
    dataset.write_text(json.dumps({
        "id": "r1",
        "input": {"image": "../receipt.png"},
        "output": _VALID_OCR,
    }) + "\n")

    rows = RA.load_test_dataset(dataset, "ocr")
    assert rows[0]["_image_path"] == image.resolve()


def test_original_seo_baseline_uses_source_article_and_keywords():
    baseline = RA.original_seo_output({"input": {
        "article": "Texto original sobre café",
        "primary_keyword": "café",
        "secondary_keywords": ["torra"],
    }})
    assert baseline == {
        "body": "Texto original sobre café",
        "keywords": ["café", "torra"],
    }


def test_run_dataset_arm_records_predictions_and_metrics():
    dataset = [{"id": "r1", "input": {}, "output": _VALID_OCR}]
    rows, predictions = RA.run_dataset_arm(
        "C", "ocr", dataset, predict_fn=lambda item: dict(_VALID_OCR)
    )
    metrics = {row["metric"]: row["value"] for row in rows}
    assert metrics["sas"] == metrics["f1"] == metrics["text_accuracy"] == 1.0
    assert predictions[0]["id"] == "r1"
    assert predictions[0]["prediction"] == _VALID_OCR
    assert predictions[0]["error"] is None


def test_execute_experiment_runs_o_b_c_and_writes_evidence(tmp_path, monkeypatch):
    seo_path = tmp_path / "seo/test/seo.jsonl"
    ocr_path = tmp_path / "ocr/test/ocr.jsonl"
    seo_path.parent.mkdir(parents=True)
    ocr_path.parent.mkdir(parents=True)
    image = tmp_path / "receipt.png"
    image.write_bytes(b"image")
    seo_path.write_text(json.dumps({
        "id": "s1",
        "input": {"article": "Texto original", "primary_keyword": "café"},
        "output": _VALID_SEO,
    }) + "\n")
    ocr_path.write_text(json.dumps({
        "id": "o1",
        "input": {"image": "../../receipt.png"},
        "output": _VALID_OCR,
    }) + "\n")
    loaded = []

    def fake_load(source):
        loaded.append(source)
        return source, object()

    monkeypatch.setattr(
        RA, "predict_with_model", lambda model, processor, task, item, dpi=150: item["output"]
    )
    results = tmp_path / "results.csv"
    predictions = tmp_path / "predictions.jsonl"
    rows = RA.execute_experiment(
        arms=("O", "B", "C"),
        seo_test=seo_path,
        ocr_test=ocr_path,
        base_model="base",
        adapter="adapter",
        results_path=results,
        predictions_path=predictions,
        load_model_fn=fake_load,
        ocr_fn=lambda path: _VALID_OCR["transcription"],
    )
    assert {row["arm"] for row in rows} == {"O", "B", "C"}
    assert loaded == ["base", "adapter"]
    assert results.is_file() and predictions.is_file()


def test_write_and_load_results(tmp_path):
    rows = [{"arm": "A", "task": "seo", "metric": "sas", "value": 1.0, "rep": 0}]
    path = tmp_path / "results.csv"
    RA.write_results(rows, path)
    RA.write_results(rows, path)  # append, sem reescrever cabeçalho
    lines = path.read_text().strip().splitlines()
    assert lines[0] == "arm,task,metric,value,rep"
    assert len(lines) == 3  # header + 2 linhas


# --- F3.1 formatação de dados (treino exige GPU; só a preparação é testada) -----


def test_format_seo_example_roundtrip():
    art = {
        "input": {"article": "Texto sobre café", "primary_keyword": "café"},
        "output": {"title": "T", "meta_description": "m"},
    }
    example = FT.format_seo_example(art)
    prompt = example["messages"][0]["content"][0]["text"]
    target = json.loads(example["messages"][1]["content"][0]["text"])
    assert "<TASK_SEO>" in prompt and "Texto sobre café" in prompt and target["title"] == "T"


def test_format_ocr_example(tmp_path):
    image = tmp_path / "recibo.png"
    image.write_bytes(b"fake")
    rec = {"input": {"image": str(image)}, "output": _VALID_OCR}
    example = FT.format_ocr_example(rec)
    content = example["messages"][0]["content"]
    target = json.loads(example["messages"][1]["content"][0]["text"])
    assert "<TASK_OCR>" in content[1]["text"] and content[0]["image"].endswith("recibo.png")
    assert target["merchant"] == "X"


def test_format_cord_example_preserves_cord_contract(tmp_path):
    image = tmp_path / "cord.png"
    image.write_bytes(b"fake")
    rec = {
        "input": {"image": str(image)},
        "output": {
            "total": "12.50",
            "items": [{"description": "Cafe", "quantity": "2", "amount": "6.25"}],
        },
    }
    example = FT.format_cord_example(rec)
    content = example["messages"][0]["content"]
    target = json.loads(example["messages"][1]["content"][0]["text"])
    assert content[0]["image"].endswith("cord.png")
    assert "total" in content[1]["text"]
    assert target == rec["output"]


def test_build_dataset_dispatch(tmp_path):
    image = tmp_path / "x.png"
    image.write_bytes(b"fake")
    seo = FT.build_dataset([{
        "input": {"article": "x", "primary_keyword": "x"},
        "output": {"title": "t"},
    }], "seo")
    ocr = FT.build_dataset([{
        "input": {"image": str(image)}, "output": _VALID_OCR,
    }], "ocr")
    cord = FT.build_dataset([{
        "input": {"image": str(image)},
        "output": {"total": None, "items": []},
    }], "cord_total_items")
    assert len(seo) == 1 and len(ocr) == 1 and len(cord) == 1
    import pytest
    with pytest.raises(ValueError):
        FT.build_dataset([], "traducao")


def test_cli_loads_validation_and_enables_early_stopping(monkeypatch):
    loaded = []
    trained = {}

    def fake_load(seo, ocr, **kwargs):
        loaded.append((seo, ocr))
        return [{"task": "seo"}, {"task": "ocr"}]

    def fake_train(examples, **kwargs):
        trained.update(kwargs)
        return 0

    monkeypatch.setattr(FT, "load_training_examples", fake_load)
    monkeypatch.setattr(FT, "train_qlora", fake_train)

    assert FT._main([
        "--seo-data", "seo-train.jsonl",
        "--ocr-data", "ocr-train.jsonl",
        "--seo-val-data", "seo-val.jsonl",
        "--ocr-val-data", "ocr-val.jsonl",
        "--epochs", "10",
        "--early-stopping-patience", "2",
    ]) == 0
    assert loaded == [
        ("seo-train.jsonl", "ocr-train.jsonl"),
        ("seo-val.jsonl", "ocr-val.jsonl"),
    ]
    assert trained["eval_examples"] == [{"task": "seo"}, {"task": "ocr"}]
    assert trained["epochs"] == 10
    assert trained["early_stopping_patience"] == 2


def test_cord_cli_can_train_without_internal_validation(monkeypatch):
    loaded = []
    trained = {}

    def fake_load(path):
        loaded.append(path)
        return [{"task": "cord_total_items"}]

    def fake_train(examples, **kwargs):
        trained.update(kwargs)
        return 0

    monkeypatch.setattr(FT, "load_cord_training_examples", fake_load)
    monkeypatch.setattr(FT, "train_qlora", fake_train)

    assert FT._main([
        "--cord-train-data", "cord-all.jsonl",
        "--no-validation",
        "--epochs", "3",
    ]) == 0
    assert loaded == [Path("cord-all.jsonl")]
    assert trained["eval_examples"] == []


def test_cli_can_enable_dora(monkeypatch):
    trained = {}

    monkeypatch.setattr(
        FT,
        "load_training_examples",
        lambda *args, **kwargs: [{"task": "seo"}, {"task": "ocr"}],
    )

    def fake_train(examples, **kwargs):
        trained.update(kwargs)
        return 0

    monkeypatch.setattr(FT, "train_qlora", fake_train)

    assert FT._main(["--use-dora"]) == 0
    assert trained["use_dora"] is True


def test_validate_only_reports_epoch_schedule(monkeypatch, capsys):
    monkeypatch.setattr(
        FT,
        "load_training_examples",
        lambda *args, **kwargs: [{"task": "seo"}, {"task": "ocr"}],
    )

    assert FT._main(["--validate-only", "--epochs", "10"]) == 0

    assert "lote efetivo=8; ~1 passo/época; teto=10 épocas (~10 passos)" in capsys.readouterr().out


def test_validation_settings_select_best_epoch():
    settings = FT.validation_settings(early_stopping_patience=2)
    assert settings == {
        "eval_strategy": "epoch",
        "save_strategy": "epoch",
        "load_best_model_at_end": True,
        "metric_for_best_model": "eval_loss",
        "greater_is_better": False,
        "save_total_limit": 1,
    }


def test_cli_rejects_nonpositive_early_stopping():
    import pytest

    with pytest.raises(SystemExit):
        FT._main(["--early-stopping-patience", "0"])


def test_cli_rejects_nonpositive_effective_batch():
    import pytest

    with pytest.raises(SystemExit):
        FT._main(["--batch-size", "0"])
