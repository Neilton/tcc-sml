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

ARMS = ("A", "B", "C", "C_RAG", "D", "D_RAG", "E")
TASKS = ("seo", "ocr")
RESULTS_CSV = _ROOT / "results" / "results.csv"
SEED_SMOKE_CSV = _ROOT / "results" / "seed_smoke.csv"
CSV_FIELDS = ["arm", "task", "metric", "value", "rep"]
SEED_RELEVANT_DOCS = {
    "seo": {"seo_official_rules.md", "schema_adherence.md"},
    "ocr": {"ocr_extraction_rules.md", "schema_adherence.md"},
}


def parse_csv_list(value: str, allowed: Sequence[str], *, label: str) -> list[str]:
    """Parseia listas CLI `A,B,C` e valida contra valores permitidos."""
    items = [x.strip() for x in value.split(",") if x.strip()]
    unknown = sorted(set(items) - set(allowed))
    if unknown:
        raise ValueError(f"{label} invalido(s): {', '.join(unknown)}")
    if not items:
        raise ValueError(f"{label} nao pode ficar vazio")
    return items


def load_config(path: str | Path) -> dict[str, Any]:
    """Carrega o YAML de um braço. Requer pyyaml."""
    import yaml

    return yaml.safe_load(Path(path).read_text())


def _schema(task: str) -> dict[str, Any]:
    name = "seo_article" if task == "seo" else "ocr_record"
    return json.loads((_ROOT / "schemas" / f"{name}.schema.json").read_text())


def load_dataset(path: str | Path) -> list[dict[str, Any]]:
    """Carrega dataset experimental em JSON list ou JSONL.

    Cada linha/item deve ter, no minimo, `prompt` e `gold`. Para RAG, pode trazer
    `relevant_doc_ids` com IDs da knowledge base esperados para a consulta.
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix == ".jsonl":
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        rows = json.loads(text)
    if not isinstance(rows, list):
        raise ValueError("dataset deve ser uma lista JSON ou JSONL")
    for idx, row in enumerate(rows):
        if "prompt" not in row or "gold" not in row:
            raise ValueError(f"item {idx} precisa conter prompt e gold")
    return rows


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
        rag_metric_values: dict[str, list[float]] = {
            "retrieval_precision_at_3": [],
            "retrieval_recall_at_3": [],
            "retrieval_mrr": [],
        }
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
            if r.get("rag_hits") and item.get("relevant_doc_ids"):
                retrieved = [h["doc_id"] for h in r["rag_hits"]]
                relevant = set(item["relevant_doc_ids"])
                rag_metric_values["retrieval_precision_at_3"].append(
                    M.precision_at_k(retrieved, relevant, 3)
                )
                rag_metric_values["retrieval_recall_at_3"].append(
                    M.recall_at_k(retrieved, relevant, 3)
                )
                rag_metric_values["retrieval_mrr"].append(
                    M.reciprocal_rank(retrieved, relevant)
                )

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
        for metric, values in rag_metric_values.items():
            if values:
                metrics[metric] = sum(values) / len(values)

        for metric, value in metrics.items():
            rows.append({"arm": arm, "task": task, "metric": metric,
                         "value": value, "rep": rep})
    return rows


def run_experiment(
    *,
    arms: Sequence[str],
    task: str,
    dataset_path: str | Path,
    reps: int = 3,
    tau: float = 0.5,
    rag_k: int = 3,
    generator_factory: Callable[..., Callable[[str], dict]] | None = None,
) -> list[dict[str, Any]]:
    """Executa braços reais sobre um dataset congelado e retorna linhas longas.

    `generator_factory` existe para testes offline. Em execução normal, usa
    `real_generator`, que toca Ollama/OpenRouter apenas quando cada braço roda.
    """
    if task not in TASKS:
        raise ValueError(f"task invalida: {task!r}")
    dataset = load_dataset(dataset_path)
    factory = generator_factory or real_generator
    rows: list[dict[str, Any]] = []
    for arm in arms:
        gen_fn = factory(arm, task, tau=tau, rag_k=rag_k)
        rows.extend(run_arm(arm, task, dataset, gen_fn=gen_fn, reps=reps))
    return rows


def with_rag(
    gen_fn: Callable[[str], dict],
    *,
    k: int = 3,
    kb_root: str | Path | None = None,
) -> Callable[[str], dict]:
    """Wrapper de gerador: aumenta prompt com RAG e preserva metadados."""
    from src import rag_local

    def _fn(prompt: str) -> dict:
        rag = rag_local.augment_prompt(prompt, kb_root=kb_root or rag_local.DEFAULT_KB, k=k)
        result = gen_fn(rag["prompt"])
        return {
            **result,
            "rag_hits": rag["hits"],
            "rag_context_chars": len(rag["context"]),
        }

    return _fn


def real_generator(
    arm: str,
    task: str,
    *,
    tau: float = 0.5,
    rag_k: int = 3,
) -> Callable[[str], dict]:
    """Monta gerador real para A/B/C/D/E e variantes RAG.

    As dependencias externas continuam lazy: OpenRouter/Ollama so sao tocados
    quando o gerador retornado e executado.
    """
    schema = _schema(task)
    base_arm = arm.removesuffix("_RAG")

    if base_arm == "A":
        from src import llm_api

        gen = lambda prompt: llm_api.generate(prompt, role=llm_api.Roles.CEILING, json_schema=schema)
    elif base_arm in {"B", "C", "E"}:
        from src import slm_local

        gen = lambda prompt: slm_local.generate(prompt, scale=(base_arm == "E"))
    elif base_arm == "D":
        from src import cascade

        gen = lambda prompt: cascade.run_cascade(prompt, schema=schema, tau=tau)
    else:
        raise ValueError(f"braco desconhecido: {arm!r}")

    return with_rag(gen, k=rag_k) if arm.endswith("_RAG") else gen


def load_seed_dataset(task: str) -> list[dict[str, Any]]:
    """Carrega fixtures seed versionadas para smoke test offline.

    Estes dados validam o encanamento (schema, metricas e CSV). Nao sao
    resultado experimental e nao devem ser misturados com `results/results.csv`.
    """
    if task == "seo":
        rows = json.loads((_ROOT / "data" / "seo" / "gold" / "seo_seed.json").read_text())
        dataset = []
        for row in rows:
            gold = {k: v for k, v in row.items() if k not in {"source_kind", "topic"}}
            dataset.append({
                "prompt": f"Gere um artigo SEO em JSON sobre: {row.get('topic', '')}.",
                "gold": gold,
            })
        return dataset

    if task == "ocr":
        rows = json.loads((_ROOT / "data" / "ocr" / "gold" / "ocr_seed.json").read_text())
        dataset = []
        for row in rows:
            raw_path = row.get("raw_text_path", "")
            raw_text = (_ROOT / raw_path).read_text() if raw_path else ""
            gold = {k: v for k, v in row.items() if k not in {"source_kind", "raw_text_path"}}
            dataset.append({
                "prompt": f"Estruture este texto de OCR em JSON:\n{raw_text}",
                "gold": gold,
            })
        return dataset

    raise ValueError(f"seed dataset indisponivel para task={task!r}")


def seed_oracle_gen(item_by_prompt: Mapping[str, Mapping[str, Any]]) -> Callable[[str], dict]:
    """Gerador deterministico para smoke test: retorna o gold da fixture."""

    def _gen(prompt: str) -> dict:
        return {
            "output": json.dumps(item_by_prompt[prompt]["gold"], ensure_ascii=False),
            "cost_usd": 0.0,
            "latency_ms": 1.0,
        }

    return _gen


def _rag_metrics(task: str, retrieved_ids: Sequence[str]) -> dict[str, float]:
    relevant = SEED_RELEVANT_DOCS.get(task, set())
    return {
        "retrieval_precision_at_3": M.precision_at_k(retrieved_ids, relevant, 3),
        "retrieval_recall_at_3": M.recall_at_k(retrieved_ids, relevant, 3),
        "retrieval_mrr": M.reciprocal_rank(retrieved_ids, relevant),
    }


def run_seed_smoke(
    tasks: Sequence[str],
    *,
    reps: int = 1,
    use_rag: bool = False,
) -> list[dict[str, Any]]:
    """Executa smoke offline sobre fixtures seed e retorna linhas longas."""
    rows: list[dict[str, Any]] = []
    for task in tasks:
        dataset = load_seed_dataset(task)
        rag_rows: list[dict[str, Any]] = []
        if use_rag:
            from src import rag_local

            augmented = []
            retrieved_per_item = []
            for item in dataset:
                rag = rag_local.augment_prompt(item["prompt"], k=3)
                augmented.append({**item, "prompt": rag["prompt"]})
                retrieved_per_item.append([h["doc_id"] for h in rag["hits"]])
            dataset = augmented
            # Fixtures seed tem 1 item por tarefa hoje; agrega pela media para
            # continuar no formato longo de results.csv.
            if retrieved_per_item:
                agg = {}
                for metric in ("retrieval_precision_at_3", "retrieval_recall_at_3", "retrieval_mrr"):
                    vals = [_rag_metrics(task, ids)[metric] for ids in retrieved_per_item]
                    agg[metric] = sum(vals) / len(vals)
                for metric, value in agg.items():
                    rag_rows.append({"arm": "SEED_RAG", "task": task, "metric": metric, "value": value, "rep": 0})

        by_prompt = {item["prompt"]: item for item in dataset}
        rows.extend(
            run_arm(
                "SEED_RAG" if use_rag else "SEED",
                task,
                dataset,
                gen_fn=seed_oracle_gen(by_prompt),
                reps=reps,
            )
        )
        rows.extend(rag_rows)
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
    p.add_argument(
        "--dataset",
        help="JSON/JSONL com itens {prompt, gold, relevant_doc_ids?}; obrigatorio fora de --seed-smoke",
    )
    p.add_argument("--output", default=str(RESULTS_CSV), help="CSV de saida")
    p.add_argument("--tau", type=float, default=0.5, help="limiar da cascata D/D_RAG")
    p.add_argument("--rag-k", type=int, default=3, help="top-k do retrieval nos bracos *_RAG")
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="remove o CSV de saida antes de gravar",
    )
    p.add_argument(
        "--seed-smoke",
        action="store_true",
        help="roda fixtures seed offline e grava results/seed_smoke.csv",
    )
    p.add_argument(
        "--rag",
        action="store_true",
        help="em --seed-smoke, aumenta prompts com RAG local e grava metricas de retrieval",
    )
    args = p.parse_args(argv)
    try:
        tasks = parse_csv_list(args.tasks, TASKS, label="task")
        arms = parse_csv_list(args.arms, ARMS, label="braco")
    except ValueError as exc:
        p.error(str(exc))

    if args.seed_smoke:
        rows = run_seed_smoke(tasks, reps=args.reps, use_rag=args.rag)
        if SEED_SMOKE_CSV.exists():
            SEED_SMOKE_CSV.unlink()
        write_results(rows, SEED_SMOKE_CSV)
        print(f"[OK] seed smoke: {len(rows)} linhas gravadas em {SEED_SMOKE_CSV}")
        return 0

    if not args.dataset:
        p.error("--dataset e obrigatorio fora de --seed-smoke")

    output = Path(args.output)
    if args.overwrite and output.exists():
        output.unlink()

    rows: list[dict[str, Any]] = []
    for task in tasks:
        rows.extend(
            run_experiment(
                arms=arms,
                task=task,
                dataset_path=args.dataset,
                reps=args.reps,
                tau=args.tau,
                rag_k=args.rag_k,
            )
        )
    write_results(rows, output)
    print(f"[OK] experimento: {len(rows)} linhas gravadas em {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
