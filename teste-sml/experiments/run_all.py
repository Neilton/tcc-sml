#!/usr/bin/env python3
"""Executa os braços O/B/C sobre os splits congelados SEO e OCR.

Roda o MESMO conjunto de teste por todas as configurações, com toda a
instrumentação ligada, e grava `results/results.csv` em formato longo
(colunas: arm, task, metric, value, rep) — pronto para a análise da F5.

O salva artigo original/Tesseract; B usa o Qwen3-VL base; C usa o adapter único.
Além das métricas agregadas, preserva cada previsão em JSONL para auditoria.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src import metrics as M  # noqa: E402

ARMS = ("O", "B", "C")
TASKS = ("seo", "ocr")
RESULTS_CSV = _ROOT / "results" / "results.csv"
CSV_FIELDS = ["arm", "task", "metric", "value", "rep"]


def _schema(task: str) -> dict[str, Any]:
    name = "seo_article" if task == "seo" else "ocr_record"
    return json.loads((_ROOT / "schemas" / f"{name}.schema.json").read_text())


def load_test_dataset(path: str | Path, task: str) -> list[dict[str, Any]]:
    """Carrega o split congelado e resolve imagens OCR relativas ao JSONL."""
    if task not in TASKS:
        raise ValueError(f"tarefa inválida: {task}")
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if not rows:
        raise ValueError(f"dataset vazio: {path}")
    for index, row in enumerate(rows):
        if not isinstance(row.get("input"), Mapping) or not isinstance(row.get("output"), Mapping):
            raise ValueError(f"{path}:{index + 1}: input/output devem ser objetos")
        if task == "ocr":
            image = (path.parent / str(row["input"].get("image", ""))).resolve()
            if not image.is_file():
                raise FileNotFoundError(image)
            row["_image_path"] = image
    return rows


def original_seo_output(item: Mapping[str, Any]) -> dict[str, Any]:
    """Representa o artigo original nos campos mensuráveis pelo score offline."""
    source = item.get("input", {})
    keywords = [source.get("primary_keyword"), *(source.get("secondary_keywords") or [])]
    return {
        "body": str(source.get("article", "")),
        "keywords": [str(keyword) for keyword in keywords if keyword],
    }


def evaluate(
    task: str,
    parsed_outputs: Sequence[Any],
    golds: Sequence[Mapping[str, Any]],
    schema: Mapping[str, Any],
) -> dict[str, float]:
    """Calcula as métricas de qualidade por tarefa sobre as saídas parseadas.

    SEO: SAS + score SEO médio. OCR: SAS + acurácia textual + F1 por campo.
    Saídas que falharam o parse entram como objeto vazio (SAS=0, F1=0).
    """
    objs = [o if isinstance(o, Mapping) else {} for o in parsed_outputs]
    out: dict[str, float] = {"sas": M.schema_adherence(objs, schema)}
    if task == "seo":
        scores = [M.seo_score(o)["score"] for o in objs]
        out["seo_score"] = sum(scores) / len(scores) if scores else 0.0
    else:
        f1s = [M.f1_by_field(o, g) for o, g in zip(objs, golds)]
        out["f1"] = M.macro_f1(f1s)
        accuracies = [
            M.word_accuracy(str(o.get("transcription", "")), str(g.get("transcription", "")))
            for o, g in zip(objs, golds)
        ]
        out["text_accuracy"] = sum(accuracies) / len(accuracies) if accuracies else 0.0
    return out


def run_dataset_arm(
    arm: str,
    task: str,
    dataset: Sequence[Mapping[str, Any]],
    *,
    predict_fn: Callable[[Mapping[str, Any]], Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Executa um braço determinístico e preserva previsões por exemplo."""
    outputs: list[Mapping[str, Any]] = []
    latencies: list[float] = []
    predictions: list[dict[str, Any]] = []
    for index, item in enumerate(dataset):
        started = time.perf_counter()
        error = None
        try:
            output = dict(predict_fn(item))
        except Exception as exc:  # noqa: BLE001 — falha conta como saída inválida
            output, error = {}, f"{type(exc).__name__}: {exc}"
        latency = (time.perf_counter() - started) * 1000
        outputs.append(output)
        latencies.append(latency)
        predictions.append({
            "id": item.get("id", str(index)),
            "arm": arm,
            "task": task,
            "prediction": output,
            "gold": item.get("output", {}),
            "latency_ms": latency,
            "error": error,
        })

    quality = evaluate(task, outputs, [item["output"] for item in dataset], _schema(task))
    metrics = {
        **quality,
        "cost_per_1k_usd": 0.0,
        "latency_p50_ms": M.latency_pctl(latencies, 50),
        "latency_p95_ms": M.latency_pctl(latencies, 95),
    }
    rows = [
        {"arm": arm, "task": task, "metric": metric, "value": value, "rep": 0}
        for metric, value in metrics.items()
    ]
    return rows, predictions


def load_vision_model(source: str) -> tuple[Any, Any]:
    """Carrega o modelo base ou o diretório do adapter para inferência."""
    from unsloth import FastVisionModel

    model, processor = FastVisionModel.from_pretrained(model_name=source, load_in_4bit=True)
    FastVisionModel.for_inference(model)
    return model, processor


def predict_with_model(
    model: Any,
    processor: Any,
    task: str,
    item: Mapping[str, Any],
    *,
    dpi: int = 150,
) -> Mapping[str, Any]:
    """Executa uma entrada de teste com a mesma validação da inferência final."""
    from src import multitask_inference as inference

    if task == "seo":
        return inference.generate_validated(
            model, processor, "seo", source=item["input"]
        )
    image = inference.document_pages(item["_image_path"], dpi=dpi, max_pages=1)[0]
    return inference.generate_validated(model, processor, "ocr", image=image)


def execute_experiment(
    *,
    arms: Sequence[str],
    seo_test: str | Path,
    ocr_test: str | Path,
    base_model: str,
    adapter: str,
    results_path: str | Path = RESULTS_CSV,
    predictions_path: str | Path = _ROOT / "results" / "predictions.jsonl",
    dpi: int = 150,
    load_model_fn: Callable[[str], tuple[Any, Any]] | None = None,
    ocr_fn: Callable[[str | Path], str] | None = None,
) -> list[dict[str, Any]]:
    """Roda O/B/C de ponta a ponta e grava evidências reproduzíveis."""
    invalid = set(arms) - set(ARMS)
    if invalid:
        raise ValueError(f"braços inválidos: {', '.join(sorted(invalid))}")
    datasets = {
        "seo": load_test_dataset(seo_test, "seo"),
        "ocr": load_test_dataset(ocr_test, "ocr"),
    }
    if load_model_fn is None:
        load_model_fn = load_vision_model
    if ocr_fn is None:
        from src.ocr_local import extract_text

        ocr_fn = extract_text

    rows: list[dict[str, Any]] = []
    predictions: list[dict[str, Any]] = []
    for arm in arms:
        if arm == "O":
            seo_rows, seo_predictions = run_dataset_arm(
                arm, "seo", datasets["seo"], predict_fn=original_seo_output
            )
            ocr_rows, ocr_predictions = run_dataset_arm(
                arm,
                "ocr",
                datasets["ocr"],
                predict_fn=lambda item: {"transcription": ocr_fn(item["_image_path"])},
            )
            rows.extend(seo_rows + ocr_rows)
            predictions.extend(seo_predictions + ocr_predictions)
            continue

        source = base_model if arm == "B" else adapter
        model, processor = load_model_fn(source)
        try:
            for task, dataset in datasets.items():
                arm_rows, arm_predictions = run_dataset_arm(
                    arm,
                    task,
                    dataset,
                    predict_fn=lambda item, task=task: predict_with_model(
                        model, processor, task, item, dpi=dpi
                    ),
                )
                rows.extend(arm_rows)
                predictions.extend(arm_predictions)
        finally:
            model = processor = None
            try:
                import gc
                import torch

                gc.collect()
                torch.cuda.empty_cache()
            except Exception:  # noqa: BLE001 — limpeza auxiliar
                pass

    results_path = Path(results_path)
    results_path.unlink(missing_ok=True)
    write_results(rows, results_path)
    predictions_path = Path(predictions_path)
    predictions_path.parent.mkdir(parents=True, exist_ok=True)
    predictions_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in predictions),
        encoding="utf-8",
    )
    return rows


def write_results(rows: Sequence[Mapping[str, Any]], path: str | Path = RESULTS_CSV) -> None:
    """Escreve/append em results.csv (cria cabeçalho se novo)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)


def _main(argv: list[str]) -> int:
    from src.finetune_qlora import MODEL_NAME, OUT_DIR

    p = argparse.ArgumentParser(description="Avaliação offline O/B/C")
    p.add_argument("--arms", default=",".join(ARMS))
    p.add_argument("--seo-test", default="data/seo/test/seo.jsonl")
    p.add_argument("--ocr-test", default="data/ocr/test/ocr.jsonl")
    p.add_argument("--base-model", default=MODEL_NAME)
    p.add_argument("--adapter", default=OUT_DIR)
    p.add_argument("--results", default=str(RESULTS_CSV))
    p.add_argument("--predictions", default="results/predictions.jsonl")
    p.add_argument("--dpi", type=int, default=150)
    args = p.parse_args(argv)
    try:
        rows = execute_experiment(
            arms=tuple(arm.strip().upper() for arm in args.arms.split(",") if arm.strip()),
            seo_test=args.seo_test,
            ocr_test=args.ocr_test,
            base_model=args.base_model,
            adapter=args.adapter,
            results_path=args.results,
            predictions_path=args.predictions,
            dpi=args.dpi,
        )
        print(f"[OK] {len(rows)} métricas gravadas em {args.results}")
        return 0
    except Exception as exc:  # noqa: BLE001 — CLI com erro legível
        print(f"[FALHA] {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
