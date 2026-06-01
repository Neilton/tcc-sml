#!/usr/bin/env python3
"""F1.4 — Orquestrador dos experimentos (braços A–E × 2 tarefas).

Roda o MESMO conjunto de teste por todas as configurações, com toda a
instrumentação ligada, e grava `results/results.csv` em formato longo
(colunas: arm, task, metric, value, rep) — pronto para a análise da F5.

Regra de ouro: uma variável por vez. O que muda entre braços é só a arquitetura
(A/B/C/D/E); prompts, conjunto de teste, engine de OCR e temperatura ficam fixos.

A montagem de linhas e a avaliação por tarefa são puras/testáveis; os geradores
de cada braço são injetados (mockáveis), então o módulo roda sem rede nos testes.
A execução real exige Ollama (B/C/D/E), chave OpenRouter (A/D) e datasets (F2).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src import metrics as M  # noqa: E402

ARMS = ("A", "B", "C", "D", "E")
TASKS = ("seo", "ocr")
RESULTS_CSV = _ROOT / "results" / "results.csv"
CSV_FIELDS = ["arm", "task", "metric", "value", "rep"]


def load_config(path: str | Path) -> dict[str, Any]:
    """Carrega o YAML de um braço. Requer pyyaml."""
    import yaml

    return yaml.safe_load(Path(path).read_text())


def _schema(task: str) -> dict[str, Any]:
    name = "seo_article" if task == "seo" else "ocr_record"
    return json.loads((_ROOT / "schemas" / f"{name}.schema.json").read_text())


def evaluate(
    task: str,
    parsed_outputs: Sequence[Any],
    golds: Sequence[Mapping[str, Any]],
    schema: Mapping[str, Any],
) -> dict[str, float]:
    """Calcula as métricas de qualidade por tarefa sobre as saídas parseadas.

    SEO: SAS + score SEO médio. OCR: SAS + F1 macro por campo vs gold.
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
    return out


def run_arm(
    arm: str,
    task: str,
    dataset: Sequence[Mapping[str, Any]],
    *,
    gen_fn: Callable[[str], dict],
    reps: int = 3,
) -> list[dict[str, Any]]:
    """Roda um braço numa tarefa, `reps` vezes, e devolve linhas longas de results.

    Cada item do dataset traz `prompt` e `gold`. `gen_fn(prompt)` retorna o dict
    no formato dos clientes (output/tokens/cost_usd/latência). Agrega qualidade,
    custo/1k, latências p50/p95 e — no braço D — % escalado.
    """
    schema = _schema(task)
    rows: list[dict[str, Any]] = []
    for rep in range(reps):
        parsed, costs, lats, escal = [], [], [], []
        for item in dataset:
            r = gen_fn(item["prompt"])
            try:
                parsed.append(json.loads(r.get("output", "")))
            except (json.JSONDecodeError, TypeError):
                parsed.append({})
            costs.append(float(r.get("cost_usd", 0.0) or 0.0))
            lats.append(float(r.get("latency_ms", 0.0) or 0.0))
            if "escalated" in r:
                escal.append("escalate" if r["escalated"] else "accept")

        golds = [it.get("gold", {}) for it in dataset]
        quality = evaluate(task, parsed, golds, schema)
        metrics = {
            **quality,
            "cost_per_1k_usd": M.cost_per_1k_queries(costs),
            "latency_p50_ms": M.latency_pctl(lats, 50),
            "latency_p95_ms": M.latency_pctl(lats, 95),
        }
        if escal:
            metrics["escalation_rate"] = M.escalation_rate(escal)

        for metric, value in metrics.items():
            rows.append({"arm": arm, "task": task, "metric": metric,
                         "value": value, "rep": rep})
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
    p = argparse.ArgumentParser(description="Orquestrador de experimentos (F1.4).")
    p.add_argument("--arms", default=",".join(ARMS), help="ex.: A,B")
    p.add_argument("--tasks", default=",".join(TASKS))
    p.add_argument("--reps", type=int, default=3)
    p.parse_args(argv)
    print("[info] run_all é o esqueleto da F1.4. A fiação dos geradores reais "
          "(A=llm_api, B/C/E=slm_local, D=cascade) roda quando Ollama + chave + "
          "datasets estiverem prontos. Sem deps, use os testes (gen_fn mockado).",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
