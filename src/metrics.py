#!/usr/bin/env python3
"""F1.3 — Métricas da PoC (SLM modular vs LLM de fronteira).

Funções puras e determinísticas que operacionalizam as métricas definidas em
`claude.md` (seção 8) e `IMPLEMENTATION.md` (F1.3). Sem efeito colateral e sem
dependência de rede — toda inferência (Ollama/Gemini) acontece fora daqui; este
módulo só pontua saídas já coletadas.

Conteúdo:
- SAS (Schema Adherence Score): saída adere ao JSON Schema? (métrica-âncora)
- F1 por campo: extração estruturada (Tarefa B) vs gold.
- Score SEO composto: checklist objetivo (Tarefa A).
- Custo: USD por chamada e por 1.000 consultas.
- Latência: percentis p50/p95 (TTFT/TPOT).

As funções são testadas em `tests/test_metrics.py`.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Mapping, Sequence

from jsonschema import Draft202012Validator

# ----------------------------------------------------------------------------
# SAS — Schema Adherence Score
# ----------------------------------------------------------------------------


def is_schema_adherent(output: Any, schema: Mapping[str, Any]) -> bool:
    """True se `output` valida contra `schema` (JSON Schema Draft 2020-12).

    É o teste binário por amostra. A SAS de um conjunto é a média desses testes
    (ver `schema_adherence`). Não levanta exceção: saída malformada -> False.
    """
    validator = Draft202012Validator(schema)
    return validator.is_valid(output)


def schema_errors(output: Any, schema: Mapping[str, Any]) -> list[str]:
    """Lista legível das violações de schema (para depurar/anotar falhas)."""
    validator = Draft202012Validator(schema)
    return [
        f"{'/'.join(map(str, e.path)) or '<raiz>'}: {e.message}"
        for e in sorted(validator.iter_errors(output), key=lambda e: list(e.path))
    ]


def schema_adherence(outputs: Iterable[Any], schema: Mapping[str, Any]) -> float:
    """SAS = fração de saídas que aderem ao schema, em [0, 1].

    Conjunto vazio -> 0.0 (nada provado), por conservadorismo.
    """
    outs = list(outputs)
    if not outs:
        return 0.0
    valid = sum(1 for o in outs if is_schema_adherent(o, schema))
    return valid / len(outs)


# ----------------------------------------------------------------------------
# F1 por campo — extração estruturada (Tarefa B)
# ----------------------------------------------------------------------------


def _norm_scalar(v: Any) -> Any:
    """Normaliza um valor escalar para comparação tolerante.

    - strings: trim + lower + colapso de espaços;
    - números: float arredondado a 2 casas (valores monetários);
    - resto: inalterado.
    """
    if isinstance(v, str):
        return " ".join(v.strip().lower().split())
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    return v


def _values_match(a: Any, b: Any) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return math.isclose(float(a), float(b), abs_tol=0.01)
    return _norm_scalar(a) == _norm_scalar(b)


def _item_key(item: Mapping[str, Any]) -> tuple:
    """Chave canônica de um item de linha (description + amount)."""
    return (_norm_scalar(item.get("description")), _norm_scalar(item.get("amount")))


def f1_by_field(pred: Mapping[str, Any], gold: Mapping[str, Any]) -> dict[str, Any]:
    """F1 micro por campo entre uma predição e o gold de um documento.

    Contabilidade (padrão de extração de informação):
    - TP: campo presente em ambos e valor casa;
    - FP: campo predito (não-nulo) ausente no gold OU com valor errado;
    - FN: campo do gold ausente na predição OU com valor errado.

    Campos de lista (`items`) entram por sobreposição de conjunto de linhas
    (cada linha conta como uma unidade de TP/FP/FN). Retorna o detalhamento e
    as métricas agregadas (precision/recall/f1) para alimentar `results.csv`.
    """
    tp = fp = fn = 0
    per_field: dict[str, str] = {}

    keys = set(gold) | set(pred)
    for k in keys:
        in_gold, in_pred = k in gold, k in pred
        gval, pval = gold.get(k), pred.get(k)

        if k == "items" or (isinstance(gval, list) or isinstance(pval, list)):
            gset = [_item_key(i) for i in (gval or []) if isinstance(i, Mapping)]
            pset = [_item_key(i) for i in (pval or []) if isinstance(i, Mapping)]
            matched = _multiset_overlap(gset, pset)
            tp += matched
            fp += len(pset) - matched
            fn += len(gset) - matched
            per_field[k] = f"lista: {matched} casados / {len(gset)} gold / {len(pset)} pred"
            continue

        if in_gold and in_pred and _values_match(gval, pval):
            tp += 1
            per_field[k] = "TP"
        elif in_pred and not (in_gold and _values_match(gval, pval)):
            fp += 1
            # Se o gold tinha o campo (valor divergente), também é um FN.
            if in_gold:
                fn += 1
                per_field[k] = "FP+FN (valor divergente)"
            else:
                per_field[k] = "FP (campo extra)"
        elif in_gold and not in_pred:
            fn += 1
            per_field[k] = "FN (faltando)"

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "per_field": per_field,
    }


def _multiset_overlap(a: Sequence[Any], b: Sequence[Any]) -> int:
    """Tamanho da interseção de multiconjuntos (linhas casadas)."""
    from collections import Counter

    ca, cb = Counter(a), Counter(b)
    return sum((ca & cb).values())


def macro_f1(per_doc: Iterable[Mapping[str, Any]]) -> float:
    """Média macro do F1 sobre vários documentos (resultado de `f1_by_field`)."""
    f1s = [d["f1"] for d in per_doc]
    return sum(f1s) / len(f1s) if f1s else 0.0


# ----------------------------------------------------------------------------
# Score SEO composto — Tarefa A
# ----------------------------------------------------------------------------

# Pesos do checklist objetivo (somam 1.0). Ajustáveis; documentados no TCC.
SEO_WEIGHTS = {
    "title_len": 0.12,       # title entre 20 e 70 chars
    "meta_len": 0.12,        # meta_description <= 155 chars (limite duro)
    "headings": 0.14,        # exatamente 1 H1 + presença de H2/H3
    "key_takeaways": 0.10,   # >= 4 itens
    "tables": 0.10,          # >= 2 tabelas, cada uma com fonte
    "faq": 0.10,             # >= 6 itens
    "jsonld": 0.12,          # contém Article e FAQPage
    "word_count": 0.10,      # corpo atinge alvo de palavras
    "readability": 0.06,     # legibilidade (Flesch) em faixa razoável
    "keyword": 0.04,         # densidade de keyword na faixa-alvo
}


def _word_count(text: str) -> int:
    return len(text.split()) if text else 0


def _flesch(text: str) -> float | None:
    """Flesch Reading Ease (PT-BR quando suportado). None se indisponível."""
    try:
        import textstat

        try:
            textstat.set_lang("pt_BR")
        except Exception:  # noqa: BLE001 — fallback silencioso p/ idioma padrão
            pass
        return float(textstat.flesch_reading_ease(text))
    except Exception:  # noqa: BLE001 — textstat opcional p/ a sub-métrica
        return None


def seo_score(
    article: Mapping[str, Any],
    *,
    target_words: int = 600,
    keyword_band: tuple[float, float] = (0.005, 0.025),
) -> dict[str, Any]:
    """Score SEO composto em [0, 1] + detalhamento por critério.

    Mede aderência ao checklist objetivo (não julga qualidade subjetiva). Cada
    sub-critério retorna [0, 1]; o score final é a soma ponderada por
    `SEO_WEIGHTS`. Campos ausentes pontuam 0 no critério (não quebram).
    """
    b: dict[str, float] = {}

    title = article.get("title", "") or ""
    b["title_len"] = 1.0 if 20 <= len(title) <= 70 else 0.0

    meta = article.get("meta_description", "") or ""
    b["meta_len"] = 1.0 if 50 <= len(meta) <= 155 else 0.0

    headings = article.get("headings", []) or []
    h1 = sum(1 for h in headings if isinstance(h, Mapping) and h.get("level") == 1)
    has_sub = any(isinstance(h, Mapping) and h.get("level") in (2, 3) for h in headings)
    b["headings"] = 1.0 if (h1 == 1 and has_sub) else (0.5 if h1 == 1 else 0.0)

    b["key_takeaways"] = 1.0 if len(article.get("key_takeaways", []) or []) >= 4 else 0.0

    tables = article.get("tables", []) or []
    tables_ok = len(tables) >= 2 and all(
        isinstance(t, Mapping) and t.get("source") for t in tables
    )
    b["tables"] = 1.0 if tables_ok else 0.0

    b["faq"] = 1.0 if len(article.get("faq", []) or []) >= 6 else 0.0

    jsonld = article.get("jsonld", []) or []
    types = {j.get("@type") for j in jsonld if isinstance(j, Mapping)}
    b["jsonld"] = 1.0 if {"Article", "FAQPage"} <= types else (0.5 if types else 0.0)

    body = article.get("body", "") or ""
    wc = _word_count(body)
    b["word_count"] = min(1.0, wc / target_words) if target_words else 0.0

    flesch = _flesch(body) if body else None
    if flesch is None:
        b["readability"] = 0.0
    else:
        # Faixa confortável ~30-70 de Flesch -> 1.0; degrada fora dela.
        b["readability"] = max(0.0, 1.0 - abs(flesch - 50.0) / 50.0)

    keywords = article.get("keywords", []) or []
    if keywords and wc:
        body_low = body.lower()
        hits = sum(body_low.count(k.lower()) for k in keywords)
        density = hits / wc
        lo, hi = keyword_band
        b["keyword"] = 1.0 if lo <= density <= hi else 0.0
    else:
        b["keyword"] = 0.0

    score = sum(SEO_WEIGHTS[k] * b[k] for k in SEO_WEIGHTS)
    return {"score": score, "breakdown": b}


# ----------------------------------------------------------------------------
# Custo (USD)
# ----------------------------------------------------------------------------


def token_cost_usd(
    tokens_in: int,
    tokens_out: int,
    price_in_per_mtok: float,
    price_out_per_mtok: float,
) -> float:
    """Custo de uma chamada de API, dado preço por milhão de tokens (in/out)."""
    return (
        tokens_in / 1_000_000 * price_in_per_mtok
        + tokens_out / 1_000_000 * price_out_per_mtok
    )


def cost_per_1k_queries(per_call_costs_usd: Iterable[float]) -> float:
    """Custo médio projetado para 1.000 consultas (USD).

    Local (SLM) tende a 0 por chamada; o custo fixo (energia + amortização de
    GPU) entra no modelo de TCO (F5), não aqui.
    """
    costs = list(per_call_costs_usd)
    if not costs:
        return 0.0
    return sum(costs) / len(costs) * 1000


# ----------------------------------------------------------------------------
# Latência (percentis)
# ----------------------------------------------------------------------------


def latency_pctl(samples_ms: Sequence[float], pctl: float) -> float:
    """Percentil (ex.: 50, 95) de latência em ms. Interpolação linear.

    Distribuições de latência são assimétricas; por isso reportamos p50 e p95
    (não a média) e usamos Wilcoxon na análise (F5).
    """
    if not samples_ms:
        return 0.0
    if not 0 <= pctl <= 100:
        raise ValueError("pctl deve estar em [0, 100]")
    xs = sorted(samples_ms)
    if len(xs) == 1:
        return float(xs[0])
    rank = pctl / 100 * (len(xs) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(xs[lo])
    frac = rank - lo
    return float(xs[lo] * (1 - frac) + xs[hi] * frac)


def escalation_rate(decisions: Iterable[str]) -> float:
    """Fração de consultas escaladas ao LLM (braço D). 'escalate' vs 'accept'."""
    ds = list(decisions)
    if not ds:
        return 0.0
    return sum(1 for d in ds if d == "escalate") / len(ds)


# ----------------------------------------------------------------------------
# RAG — métricas de retrieval local
# ----------------------------------------------------------------------------


def precision_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    """Precision@k para retrieval: relevantes recuperados / k.

    Usa denominador `k`, não o número de itens retornados, para penalizar
    recuperadores que retornam menos evidências que o solicitado.
    """
    if k <= 0:
        raise ValueError("k deve ser > 0")
    if not relevant_ids:
        return 0.0
    top = list(retrieved_ids)[:k]
    return sum(1 for doc_id in top if doc_id in relevant_ids) / k


def recall_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    """Recall@k: relevantes recuperados / relevantes esperados."""
    if k <= 0:
        raise ValueError("k deve ser > 0")
    if not relevant_ids:
        return 0.0
    top = list(retrieved_ids)[:k]
    return sum(1 for doc_id in top if doc_id in relevant_ids) / len(relevant_ids)


def reciprocal_rank(retrieved_ids: Sequence[str], relevant_ids: set[str]) -> float:
    """Reciprocal rank do primeiro documento relevante recuperado."""
    if not relevant_ids:
        return 0.0
    for idx, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1 / idx
    return 0.0


def citation_coverage(output: str, expected_source_ids: set[str]) -> float:
    """Cobertura simples de citacoes por IDs de fonte presentes na resposta."""
    if not expected_source_ids:
        return 0.0
    text = output or ""
    return sum(1 for source_id in expected_source_ids if source_id in text) / len(expected_source_ids)
