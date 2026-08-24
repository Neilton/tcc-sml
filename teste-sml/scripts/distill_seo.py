#!/usr/bin/env python3
"""F2.A1 — Destilação do dataset SEO (prova "curadoria > escala").

O professor (LLM de fronteira = Gemini 3.5 Flash, via `llm_api`) gera artigos
SEO **no schema** `seo_article` para temas variados; em seguida curamos pelo
`seo_score` (descarta os fracos) e dividimos em train/val/test **sem vazamento
de tema** (um tema inteiro vai para um único split). O resultado treina o SLM
(QLoRA, F3).

Lógica de prompt, curadoria e split é pura/testável; a geração é injetável
(`gen_fn`) para testar sem rede. Nada é publicado como resultado.

Uso:
    python scripts/distill_seo.py --n 3 --out data/seo
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import textwrap
from pathlib import Path
from typing import Any, Callable, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

SCHEMA_PATH = _ROOT / "schemas" / "seo_article.schema.json"
PRACTICES_PATH = _ROOT / "data" / "seo" / "research" / "best_practices.jsonl"

# Temas-semente variados (tech, saúde, finanças, viagem...) — domínio amplo de
# propósito, para o SLM aprender a FORMA do artigo SEO, não um nicho.
DEFAULT_TOPICS = [
    "cafés de especialidade para iniciantes",
    "como começar a investir com pouco dinheiro",
    "exercícios de mobilidade para quem trabalha sentado",
    "roteiro de 3 dias em Lisboa com orçamento baixo",
    "introdução prática a redes neurais",
    "alimentação anti-inflamatória no dia a dia",
    "segurança de senhas e gerenciadores",
    "primeiros passos com hortas urbanas",
]


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text())


def load_practices() -> list[dict[str, Any]]:
    if not PRACTICES_PATH.is_file():
        return []
    return [
        json.loads(line)
        for line in PRACTICES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _strip_fences(text: str) -> str:
    """Remove cercas de código (```json ... ```) que alguns modelos adicionam."""
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[-1] if "\n" in t else t
        if t.endswith("```"):
            t = t[: t.rfind("```")]
    return t.strip()


def build_seo_prompt(topic: str, keywords: Sequence[str] | None = None) -> str:
    """Monta a instrução de geração no schema, com o JSON Schema EXATO embutido.

    Embutir o schema (não só descrevê-lo) é essencial: sem ele, o professor usa
    estruturas próprias (ex.: headings como objeto, jsonld com @graph) que não
    aderem ao `seo_article`. A garantia dura fica para a curadoria pós-geração.
    """
    kw = f" Palavras-chave alvo: {', '.join(keywords)}." if keywords else ""
    schema = load_schema()
    return (
        f"Escreva um artigo de blog otimizado para SEO sobre: {topic}.{kw}\n\n"
        "Responda APENAS com um objeto JSON válido (sem ```), aderente EXATAMENTE "
        "a este JSON Schema:\n"
        f"{json.dumps(schema, ensure_ascii=False)}\n\n"
        "Atenção à ESTRUTURA exata:\n"
        '- "headings": array de objetos {"level": 1|2|3, "text": "..."} '
        "(exatamente um com level=1).\n"
        '- "tables": use somente quando uma comparação tabular ajudar o leitor.\n'
        '- "faq": use somente para perguntas realmente relevantes.\n'
        '- "jsonld": inclua Article; FAQPage somente quando houver FAQ visível.\n'
        '- "key_takeaways": array de >=4 strings.\n'
        '- "meta_description": <=155 chars. "title": 20-70 chars. '
        '"body": Markdown (>=600 palavras), com \\n escapado.'
    )


def curate(
    articles: Sequence[dict[str, Any]],
    *,
    min_score: float = 0.7,
    score_fn: Callable[[dict], float] | None = None,
) -> list[dict[str, Any]]:
    """Mantém só artigos com score SEO >= `min_score` (curadoria de qualidade)."""
    if score_fn is None:
        from src.metrics import seo_score

        score_fn = lambda a: seo_score(a)["score"]  # noqa: E731
    return [a for a in articles if score_fn(a) >= min_score]


def split_by_group(
    items: Sequence[dict[str, Any]],
    *,
    group_fn: Callable[[dict[str, Any]], str],
    ratios: tuple[float, float, float] = (0.7, 0.15, 0.15),
    seed: int = 42,
) -> dict[str, list[dict[str, Any]]]:
    """Divide grupos inteiros em train/val/test, sempre com os três splits."""
    if not abs(sum(ratios) - 1.0) < 1e-9:
        raise ValueError("ratios devem somar 1.0")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        grouped.setdefault(group_fn(item), []).append(item)
    groups = sorted(grouped)
    if len(groups) < 3:
        raise ValueError("são necessários ao menos 3 grupos para train/val/test")
    random.Random(seed).shuffle(groups)
    n_train = max(1, round(len(groups) * ratios[0]))
    n_val = max(1, round(len(groups) * ratios[1]))
    if n_train + n_val >= len(groups):
        n_train, n_val = len(groups) - 2, 1
    buckets = {
        "train": groups[:n_train],
        "val": groups[n_train:n_train + n_val],
        "test": groups[n_train + n_val:],
    }
    return {
        split: [item for group in selected for item in grouped[group]]
        for split, selected in buckets.items()
    }


def split_by_topic(
    items: Sequence[dict[str, Any]],
    *,
    ratios: tuple[float, float, float] = (0.7, 0.15, 0.15),
) -> dict[str, list[dict[str, Any]]]:
    """Divide em train/val/test agrupando por tema (sem vazamento de tema)."""
    return split_by_group(
        items,
        group_fn=lambda item: str(item.get("topic", "_")),
        ratios=ratios,
    )


def distill(
    topics: Sequence[str],
    *,
    n_per_topic: int = 1,
    gen_fn: Callable[[str, dict], dict] | None = None,
) -> list[dict[str, Any]]:
    """Gera artigos no schema para cada tema. `gen_fn(prompt, schema) -> article`.

    Default usa o professor (`llm_api`, papel teacher). Saídas inválidas (JSON
    quebrado) são descartadas aqui; a curadoria por qualidade vem depois.
    """
    schema = load_schema()
    if gen_fn is None:
        from src import llm_api

        def gen_fn(prompt: str, sch: dict) -> dict:  # noqa: F811
            # Sem json_schema estrito: o modo schema do OpenRouter falha/retorna
            # vazio p/ schemas complexos. O schema vai EMBUTIDO no prompt; aqui só
            # parseamos e a curadoria descarta o que não aderir.
            r = llm_api.generate(prompt, role=llm_api.Roles.TEACHER, max_tokens=8000)
            return json.loads(_strip_fences(r["output"]))

    out: list[dict[str, Any]] = []
    for topic in topics:
        for _ in range(n_per_topic):
            try:
                art = gen_fn(build_seo_prompt(topic), schema)
                art["topic"] = topic
                out.append(art)
            except Exception as exc:  # noqa: BLE001 — pula geração inválida
                print(f"[aviso] descartado tema={topic!r}: {exc}", file=sys.stderr)
    return out


def load_source_articles(path: str | Path) -> list[dict[str, Any]]:
    """Carrega artigos reais em JSON/JSONL para a tarefa de revisão."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    items = (
        [json.loads(line) for line in text.splitlines() if line.strip()]
        if path.suffix == ".jsonl"
        else json.loads(text)
    )
    if not isinstance(items, list):
        raise ValueError("o arquivo de artigos deve conter uma lista/JSONL")
    required = {"article", "primary_keyword"}
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not required <= item.keys():
            raise ValueError(f"artigo[{index}] exige article e primary_keyword")
    return items


def build_revision_prompt(source: dict[str, Any]) -> str:
    """Prompt artigo-original -> revisão SEO, preservando fatos."""
    practices = [
        {"practice": item["practice"], "why": item["why"]}
        for item in load_practices()
    ]
    return (
        "Revise o artigo fornecido para melhorar escrita, naturalidade e SEO. "
        "Atenda à intenção de busca, preserve todos os fatos e não invente fontes. "
        "Não force tamanho, tabelas, FAQ ou repetição de palavra-chave quando não ajudarem. "
        "Responda somente com JSON aderente ao schema abaixo.\n\n"
        f"ENTRADA:\n{json.dumps(source, ensure_ascii=False)}\n\n"
        f"RUBRICA BASEADA EM EVIDÊNCIAS:\n{json.dumps(practices, ensure_ascii=False)}\n\n"
        f"SCHEMA:\n{json.dumps(load_schema(), ensure_ascii=False)}"
    )


def distill_revisions(
    sources: Sequence[dict[str, Any]],
    *,
    max_cost_usd: float = 1.0,
    gen_fn: Callable[[str, dict], dict] | None = None,
    review_path: str | Path | None = None,
    max_tokens: int = 4096,
) -> tuple[list[dict[str, Any]], float]:
    """Gera candidatos com trava de custo, retomada e gravação incremental."""
    schema = load_schema()
    output_path = Path(review_path) if review_path else None
    rows = (
        load_source_articles_for_review(output_path)
        if output_path and output_path.exists()
        else []
    )
    spent = sum(float(row.get("teacher", {}).get("cost_usd", 0.0)) for row in rows)
    completed_ids = {str(row.get("id")) for row in rows}
    pending: list[tuple[str, dict[str, Any]]] = []
    for source in sources:
        article_id = str(source.get("id") or hashlib.sha256(
            source["article"].encode("utf-8")
        ).hexdigest()[:16])
        if article_id not in completed_ids:
            pending.append((article_id, source))

    for index, (article_id, source) in enumerate(pending, start=1):
        if spent >= max_cost_usd:
            break
        print(f"[{index}/{len(pending)}] Gerando revisão SEO para {article_id}...", flush=True)
        try:
            if gen_fn is None:
                from src import llm_api

                result = llm_api.generate(
                    build_revision_prompt(source),
                    role=llm_api.Roles.TEACHER,
                    max_tokens=max_tokens,
                    reasoning_effort="none",
                    stream=False,
                )
                target = json.loads(_strip_fences(result["output"]))
                cost = float(result.get("cost_usd", 0.0))
                teacher = result.get("model")
            else:
                target = gen_fn(build_revision_prompt(source), schema)
                cost, teacher = 0.0, "injected"
            spent += cost
            row = {
                "id": article_id,
                "review_status": "pending",
                "input": {k: v for k, v in source.items() if k != "id"},
                "output": target,
                "teacher": {"model": teacher, "cost_usd": cost},
                "research_basis": "data/seo/research/best_practices.jsonl",
            }
            rows.append(row)
            if output_path:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with output_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                    handle.flush()
            print(f"  salvo; custo acumulado estimado: US$ {spent:.4f}", flush=True)
        except Exception as exc:
            print(f"[aviso] artigo descartado: {exc}", file=sys.stderr)
    return rows, spent


def _write_jsonl(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def normalize_review_queue(review_path: str | Path) -> int:
    """Ajusta somente strings acima do maxLength; não aprova nem cura conteúdo."""
    path = Path(review_path)
    rows = load_source_articles_for_review(path)
    properties = load_schema().get("properties", {})
    changed = 0
    for row in rows:
        output = row.get("output")
        if not isinstance(output, dict):
            continue
        row_changed = False
        for field in ("title", "meta_description"):
            value = output.get(field)
            limit = properties.get(field, {}).get("maxLength")
            if isinstance(value, str) and isinstance(limit, int) and len(value) > limit:
                # ponytail: correção só mecânica; a revisão humana decide a redação final.
                output[field] = textwrap.shorten(value, width=limit, placeholder="") or value[:limit]
                row_changed = True
        changed += row_changed
    _write_jsonl(path, rows)
    return changed


def promote_revisions(review_path: str | Path, out_root: str | Path = "data/seo") -> int:
    """Promove somente artigos aprovados para splits reproduzíveis."""
    approved = [
        row for row in load_source_articles_for_review(review_path)
        if row.get("review_status") == "approved"
    ]
    if not approved:
        raise ValueError("nenhum artigo com review_status=approved")
    root = Path(out_root)
    splits = split_by_group(
        approved,
        group_fn=lambda row: str(
            row.get("input", {}).get("url")
            or row.get("input", {}).get("primary_keyword")
            or row.get("id")
        ).strip().casefold(),
    )
    for name, rows in splits.items():
        clean = [{k: v for k, v in row.items() if k != "teacher"} for row in rows]
        _write_jsonl(root / name / "seo.jsonl", clean)
    return len(approved)


def load_source_articles_for_review(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Destilação SEO (F2.A1).")
    p.add_argument("--n", type=int, default=1, help="artigos por tema")
    p.add_argument("--min-score", type=float, default=0.7)
    p.add_argument("--out", default="data/seo")
    p.add_argument("--articles", help="JSON/JSONL com artigos reais e briefs")
    p.add_argument("--review-out", default="data/seo/review/seo.jsonl")
    p.add_argument("--max-cost-usd", type=float, default=1.0)
    p.add_argument("--max-tokens", type=int, default=4096)
    p.add_argument("--limit", type=int, default=0, help="processa só os primeiros N")
    p.add_argument("--promote", help="fila revisada; promove somente status=approved")
    p.add_argument("--normalize-review", help="corrige apenas title/meta acima do schema")
    args = p.parse_args(argv)

    if args.normalize_review:
        count = normalize_review_queue(args.normalize_review)
        print(f"[OK] {count} candidato(s) ajustado(s); status de revisão preservado")
        return 0
    if args.promote:
        count = promote_revisions(args.promote, args.out)
        print(f"[OK] {count} artigos aprovados promovidos para train/val/test")
        return 0
    if args.articles:
        sources = load_source_articles(args.articles)
        if args.limit > 0:
            sources = sources[:args.limit]
        rows, spent = distill_revisions(
            sources,
            max_cost_usd=args.max_cost_usd,
            review_path=_ROOT / args.review_out,
            max_tokens=args.max_tokens,
        )
        print(f"[OK] {len(rows)} candidatos na fila; custo registrado US$ {spent:.4f}")
        print("[próximo] revise e altere review_status para approved antes de --promote")
        return 0

    out_dir = _ROOT / args.out
    arts = distill(DEFAULT_TOPICS, n_per_topic=args.n)
    (out_dir / "synthetic").mkdir(parents=True, exist_ok=True)
    (out_dir / "synthetic" / "all.json").write_text(json.dumps(arts, ensure_ascii=False, indent=2))

    kept = curate(arts, min_score=args.min_score)
    splits = split_by_topic(kept)
    for name, items in splits.items():
        d = out_dir / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "seo.json").write_text(json.dumps(items, ensure_ascii=False, indent=2))
    print(f"[OK] {len(arts)} gerados, {len(kept)} curados → "
          f"train/val/test = {[len(v) for v in splits.values()]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
