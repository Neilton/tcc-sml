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
import json
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

SCHEMA_PATH = _ROOT / "schemas" / "seo_article.schema.json"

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
    "como montar um home office ergonômico gastando pouco",
    "guia de declaração do imposto de renda para autônomos",
    "treino de força em casa sem equipamentos",
    "como escolher um plano de saúde para família",
    "energia solar residencial: custos e retorno",
    "adoção de pets: o que avaliar antes de adotar",
    "como criar um orçamento familiar que funciona",
    "introdução ao aprendizado de máquina para gestores",
    "receitas de marmitas saudáveis para a semana",
    "como negociar dívidas com o banco",
    "turismo no Nordeste brasileiro fora de temporada",
    "primeiros passos em fotografia com celular",
    "como abrir um MEI passo a passo",
    "meditação e atenção plena para ansiedade",
    "compostagem doméstica para apartamentos",
    "como escolher a primeira bicicleta para pedalar na cidade",
    "inglês para entrevistas de emprego em tecnologia",
    "cuidados com plantas suculentas para iniciantes",
    "como proteger crianças na internet",
    "panificação caseira: pão de fermentação natural",
    "organização financeira para casais",
    "corrida de rua: do sofá aos primeiros 5 km",
    "como funciona a portabilidade de salário",
    "vinhos brasileiros: guia para iniciantes",
    "trabalho remoto: rotina e produtividade sustentável",
    "como economizar na conta de luz no verão",
    "primeiros socorros básicos que todos deveriam saber",
    "jardinagem vertical para espaços pequenos",
    "como planejar uma viagem internacional barata",
    "sono de qualidade: higiene do sono baseada em evidências",
    "carros elétricos no Brasil: vale a pena em 2026?",
    "como montar um currículo para transição de carreira",
]


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text())


def build_seo_prompt(topic: str, keywords: Sequence[str] | None = None) -> str:
    """Monta a instrução de geração no schema, com checklist objetivo embutido."""
    kw = f" Palavras-chave alvo: {', '.join(keywords)}." if keywords else ""
    return (
        f"Escreva um artigo de blog otimizado para SEO sobre: {topic}.{kw}\n"
        "Responda APENAS com um JSON no schema fornecido, contendo: title (20-70 "
        "chars), meta_description (<=155), >=4 key_takeaways, headings com 1 H1 e "
        "subtítulos H2/H3, body em Markdown (>=600 palavras), >=2 tables com source, "
        ">=6 itens de faq, e jsonld com um Article e um FAQPage."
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


def split_by_topic(
    items: Sequence[dict[str, Any]],
    *,
    ratios: tuple[float, float, float] = (0.7, 0.15, 0.15),
) -> dict[str, list[dict[str, Any]]]:
    """Divide em train/val/test agrupando por tema (sem vazamento de tema).

    Determinístico: ordena os temas e fatia por proporção acumulada. Cada tema
    aparece em exatamente um split.
    """
    if not abs(sum(ratios) - 1.0) < 1e-9:
        raise ValueError("ratios devem somar 1.0")
    by_topic: dict[str, list[dict]] = {}
    for it in items:
        by_topic.setdefault(it.get("topic", "_"), []).append(it)

    topics = sorted(by_topic)
    n = len(topics)
    n_train = round(n * ratios[0])
    n_val = round(n * ratios[1])
    buckets = {
        "train": topics[:n_train],
        "val": topics[n_train:n_train + n_val],
        "test": topics[n_train + n_val:],
    }
    return {
        split: [a for t in tlist for a in by_topic[t]]
        for split, tlist in buckets.items()
    }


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
            r = llm_api.generate(prompt, role=llm_api.Roles.TEACHER, json_schema=sch)
            return json.loads(r["output"])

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


def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Destilação SEO (F2.A1).")
    p.add_argument("--n", type=int, default=1, help="artigos por tema")
    p.add_argument("--min-score", type=float, default=0.7)
    p.add_argument("--out", default="data/seo")
    args = p.parse_args(argv)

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
