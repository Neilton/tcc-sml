#!/usr/bin/env python3
"""RAG local leve para ablação C_RAG/D_RAG.

Implementação propositalmente pequena: carrega documentos Markdown/Texto de uma
knowledge base versionável, ranqueia por TF-IDF cosseno e injeta o contexto no
prompt. Isso cria um baseline reproduzível sem vector DB, rede ou dependência
externa. Em F4/F5, pode ser substituído por embeddings mantendo a mesma API.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


TOKEN_RE = re.compile(r"[\wÀ-ÿ]+", re.UNICODE)
DEFAULT_KB = Path(__file__).resolve().parents[1] / "data" / "rag" / "knowledge_base"


@dataclass(frozen=True)
class RagDocument:
    """Documento recuperável da KB local."""

    doc_id: str
    path: str
    title: str
    text: str


@dataclass(frozen=True)
class RagHit:
    """Resultado ranqueado de retrieval."""

    doc: RagDocument
    score: float


def tokenize(text: str) -> list[str]:
    """Tokenização determinística, suficiente para BM25/TF-IDF seed."""
    return [t.lower() for t in TOKEN_RE.findall(text or "")]


def _title_from_text(path: Path, text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or path.stem
    return path.stem


def load_knowledge_base(root: str | Path = DEFAULT_KB) -> list[RagDocument]:
    """Carrega `.md` e `.txt` de uma knowledge base local."""
    base = Path(root)
    docs: list[RagDocument] = []
    if not base.exists():
        return docs
    for path in sorted(p for p in base.rglob("*") if p.suffix.lower() in {".md", ".txt"}):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(base).as_posix()
        docs.append(RagDocument(doc_id=rel, path=str(path), title=_title_from_text(path, text), text=text))
    return docs


def _idf(docs_tokens: Sequence[Sequence[str]]) -> dict[str, float]:
    n_docs = len(docs_tokens)
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        df.update(set(toks))
    return {term: math.log((1 + n_docs) / (1 + freq)) + 1 for term, freq in df.items()}


def _tfidf(tokens: Sequence[str], idf: dict[str, float]) -> dict[str, float]:
    counts = Counter(tokens)
    total = sum(counts.values()) or 1
    return {term: (count / total) * idf.get(term, 0.0) for term, count in counts.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(weight * b.get(term, 0.0) for term, weight in a.items())
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def retrieve(query: str, docs: Sequence[RagDocument], *, k: int = 3) -> list[RagHit]:
    """Recupera top-k documentos por TF-IDF cosseno."""
    if k <= 0 or not docs:
        return []
    docs_tokens = [tokenize(f"{d.title}\n{d.text}") for d in docs]
    idf = _idf(docs_tokens)
    q_vec = _tfidf(tokenize(query), idf)
    hits = [
        RagHit(doc=doc, score=_cosine(q_vec, _tfidf(tokens, idf)))
        for doc, tokens in zip(docs, docs_tokens)
    ]
    hits.sort(key=lambda h: (-h.score, h.doc.doc_id))
    return hits[:k]


def build_context(hits: Iterable[RagHit], *, max_chars: int = 2400) -> str:
    """Formata contexto recuperado com fonte local e limite de tamanho."""
    parts = []
    used = 0
    for hit in hits:
        chunk = (
            f"[fonte: {hit.doc.doc_id} | score={hit.score:.4f}]\n"
            f"{hit.doc.text.strip()}\n"
        )
        if used + len(chunk) > max_chars:
            remaining = max_chars - used
            if remaining <= 0:
                break
            chunk = chunk[:remaining]
        parts.append(chunk)
        used += len(chunk)
    return "\n---\n".join(parts)


def augment_prompt(prompt: str, *, kb_root: str | Path = DEFAULT_KB, k: int = 3) -> dict:
    """Retorna prompt aumentado + metadados de retrieval."""
    docs = load_knowledge_base(kb_root)
    hits = retrieve(prompt, docs, k=k)
    context = build_context(hits)
    augmented = (
        "Use o contexto recuperado apenas quando ele for relevante. "
        "Se o contexto nao sustentar uma afirmacao, nao invente.\n\n"
        f"CONTEXTO RAG:\n{context}\n\n"
        f"PERGUNTA/TAREFA:\n{prompt}"
    )
    return {
        "prompt": augmented,
        "context": context,
        "hits": [
            {"doc_id": h.doc.doc_id, "title": h.doc.title, "score": h.score}
            for h in hits
        ],
    }


def _main(argv: list[str]) -> int:
    import argparse
    import json

    p = argparse.ArgumentParser(description="RAG local TF-IDF.")
    p.add_argument("query")
    p.add_argument("--kb", default=str(DEFAULT_KB))
    p.add_argument("-k", type=int, default=3)
    args = p.parse_args(argv)
    print(json.dumps(augment_prompt(args.query, kb_root=args.kb, k=args.k), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(_main(sys.argv[1:]))
