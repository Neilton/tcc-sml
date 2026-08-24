"""F1.3 — Testes unitários das métricas (DoD: estes testes passam)."""

import json
from pathlib import Path

import pytest

from src import metrics as m

ROOT = Path(__file__).resolve().parents[1]
SEO_SCHEMA = json.loads((ROOT / "schemas" / "seo_article.schema.json").read_text())
OCR_SCHEMA = json.loads((ROOT / "schemas" / "ocr_record.schema.json").read_text())


# --- fixtures de exemplo válidos ------------------------------------------------


def _valid_ocr() -> dict:
    return {
        "transcription": "PADARIA SOL 12/03/2026 TOTAL 24,90",
        "doc_type": "receipt",
        "merchant": "PADARIA SOL",
        "date": "2026-03-12",
        "currency": "BRL",
        "total": 24.90,
        "items": [
            {"description": "Pão francês", "quantity": 5, "unit_price": 0.98, "amount": 4.90},
            {"description": "Café 250g", "quantity": 1, "unit_price": 20.00, "amount": 20.00},
        ],
    }


def _valid_seo() -> dict:
    return {
        "title": "Café de Especialidade: Guia Completo para Iniciantes",
        "keywords": ["café de especialidade", "café"],
        "meta_description": (
            "Aprenda o essencial sobre café de especialidade: origem, torra, "
            "métodos de preparo e como escolher grãos de qualidade em 2026."
        ),
        "key_takeaways": ["a", "b", "c", "d"],
        "headings": [
            {"level": 1, "text": "Café de Especialidade"},
            {"level": 2, "text": "O que é"},
            {"level": 3, "text": "Métodos"},
        ],
        "body": ("café " * 620).strip(),
        "tables": [
            {"caption": "Comparativo", "source": "autoria própria", "rows": [["a", "b"]]},
            {"caption": "Preços", "source": "SCA 2026", "rows": [["x", "y"]]},
        ],
        "faq": [{"question": f"P{i}", "answer": f"R{i}"} for i in range(6)],
        "jsonld": [{"@type": "Article"}, {"@type": "FAQPage"}],
    }


# --- SAS ------------------------------------------------------------------------


def test_schema_adherent_valid():
    assert m.is_schema_adherent(_valid_ocr(), OCR_SCHEMA) is True
    assert m.is_schema_adherent(_valid_seo(), SEO_SCHEMA) is True


def test_schema_adherent_invalid_missing_required():
    bad = _valid_ocr()
    del bad["total"]  # campo obrigatório
    assert m.is_schema_adherent(bad, OCR_SCHEMA) is False
    assert any("total" in e for e in m.schema_errors(bad, OCR_SCHEMA))


def test_schema_adherent_invalid_meta_too_long():
    bad = _valid_seo()
    bad["meta_description"] = "x" * 200  # > 155 (limite duro)
    assert m.is_schema_adherent(bad, SEO_SCHEMA) is False


def test_schema_adherence_rate():
    outs = [_valid_ocr(), _valid_ocr(), {"doc_type": "x"}]  # 2 de 3 válidos
    assert m.schema_adherence(outs, OCR_SCHEMA) == pytest.approx(2 / 3)
    assert m.schema_adherence([], OCR_SCHEMA) == 0.0


# --- F1 por campo ---------------------------------------------------------------


def test_f1_perfect_match():
    g = _valid_ocr()
    r = m.f1_by_field(g, g)
    assert r["f1"] == pytest.approx(1.0)
    assert r["fp"] == 0 and r["fn"] == 0


def test_f1_wrong_scalar_counts_fp_and_fn():
    gold = _valid_ocr()
    pred = _valid_ocr()
    pred["merchant"] = "OUTRO MERCADO"  # valor divergente
    r = m.f1_by_field(pred, gold)
    assert r["fp"] >= 1 and r["fn"] >= 1
    assert r["f1"] < 1.0


def test_f1_numeric_tolerance():
    gold = _valid_ocr()
    pred = _valid_ocr()
    pred["total"] = 24.901  # dentro da tolerância de 0.01
    r = m.f1_by_field(pred, gold)
    assert r["f1"] == pytest.approx(1.0)


def test_f1_missing_field_is_fn():
    gold = _valid_ocr()
    pred = _valid_ocr()
    pred.pop("address", None)
    del pred["currency"]
    r = m.f1_by_field(pred, gold)
    assert r["fn"] >= 1


def test_f1_items_partial_overlap():
    gold = _valid_ocr()
    pred = _valid_ocr()
    pred["items"] = [gold["items"][0]]  # só 1 das 2 linhas
    r = m.f1_by_field(pred, gold)
    assert r["fn"] >= 1  # uma linha do gold não foi recuperada
    assert 0.0 < r["f1"] < 1.0


def test_macro_f1():
    g = _valid_ocr()
    docs = [m.f1_by_field(g, g), m.f1_by_field({"doc_type": "x"}, g)]
    val = m.macro_f1(docs)
    assert 0.0 <= val <= 1.0
    assert val < 1.0


def test_word_accuracy():
    assert m.word_accuracy("PADARIA SOL TOTAL 24,90", "PADARIA SOL TOTAL 24,90") == 1.0
    assert m.word_accuracy("PADARIA TOTAL", "PADARIA SOL TOTAL") == pytest.approx(2 / 3)


# --- Score SEO ------------------------------------------------------------------


def test_seo_score_full_structure_maxed():
    # Corpo sintético (palavra repetida) zera readability/keyword de propósito;
    # o que validamos aqui é o checklist ESTRUTURAL todo no máximo.
    r = m.seo_score(_valid_seo())
    structural = ["title_len", "meta_len", "headings", "key_takeaways",
                  "tables", "faq", "jsonld", "word_count"]
    assert all(r["breakdown"][k] == 1.0 for k in structural)
    assert r["score"] >= 0.9  # >= soma dos pesos estruturais


def test_seo_score_penalizes_long_meta():
    a = _valid_seo()
    a["meta_description"] = "x" * 200
    r = m.seo_score(a)
    assert r["breakdown"]["meta_len"] == 0.0


def test_seo_score_missing_fields_low():
    r = m.seo_score({"title": "curto"})
    assert r["score"] < 0.3


def test_seo_score_headings_partial_without_subheadings():
    a = _valid_seo()
    a["headings"] = [{"level": 1, "text": "Só H1"}]
    r = m.seo_score(a)
    assert r["breakdown"]["headings"] == 0.5


def test_seo_score_accepts_optional_empty_tables_and_faq():
    a = _valid_seo()
    a["tables"] = []
    a["faq"] = []
    a["jsonld"] = [{"@type": "Article"}]
    r = m.seo_score(a)
    assert r["breakdown"]["tables"] == 1.0
    assert r["breakdown"]["faq"] == 1.0
    assert r["breakdown"]["jsonld"] == 1.0


# --- Custo ----------------------------------------------------------------------


def test_token_cost():
    # 1000 in @ $1/Mtok + 500 out @ $2/Mtok = 0.001 + 0.001 = 0.002
    assert m.token_cost_usd(1000, 500, 1.0, 2.0) == pytest.approx(0.002)


def test_cost_per_1k():
    assert m.cost_per_1k_queries([0.002, 0.004]) == pytest.approx(3.0)
    assert m.cost_per_1k_queries([]) == 0.0
    assert m.cost_per_1k_queries([0.0] * 10) == 0.0  # local ~ 0


# --- Latência -------------------------------------------------------------------


def test_latency_percentiles():
    xs = list(range(1, 101))  # 1..100
    assert m.latency_pctl(xs, 50) == pytest.approx(50.5)
    assert m.latency_pctl(xs, 95) == pytest.approx(95.05)
    assert m.latency_pctl([42.0], 95) == 42.0
    assert m.latency_pctl([], 95) == 0.0


def test_latency_invalid_pctl():
    with pytest.raises(ValueError):
        m.latency_pctl([1, 2, 3], 150)


def test_escalation_rate():
    assert m.escalation_rate(["accept", "escalate", "accept", "escalate"]) == 0.5
    assert m.escalation_rate([]) == 0.0
