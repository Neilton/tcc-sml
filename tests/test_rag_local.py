from pathlib import Path

from src import rag_local as R


def test_load_knowledge_base_reads_markdown(tmp_path):
    (tmp_path / "a.md").write_text("# Titulo\nconteudo sobre SEO e Article", encoding="utf-8")
    docs = R.load_knowledge_base(tmp_path)
    assert len(docs) == 1
    assert docs[0].doc_id == "a.md"
    assert docs[0].title == "Titulo"


def test_retrieve_ranks_relevant_document(tmp_path):
    (tmp_path / "seo.md").write_text("# SEO\nArticle FAQPage meta description", encoding="utf-8")
    (tmp_path / "ocr.md").write_text("# OCR\nmerchant total receipt", encoding="utf-8")
    docs = R.load_knowledge_base(tmp_path)
    hits = R.retrieve("como gerar Article com FAQPage", docs, k=1)
    assert hits[0].doc.doc_id == "seo.md"
    assert hits[0].score > 0


def test_augment_prompt_includes_context(tmp_path):
    (tmp_path / "ocr.md").write_text("# OCR\nmerchant total receipt", encoding="utf-8")
    rag = R.augment_prompt("extraia merchant e total", kb_root=tmp_path, k=1)
    assert "CONTEXTO RAG" in rag["prompt"]
    assert "ocr.md" in rag["context"]
    assert rag["hits"][0]["doc_id"] == "ocr.md"


def test_default_kb_exists():
    docs = R.load_knowledge_base()
    assert {Path(d.doc_id).name for d in docs} >= {
        "seo_official_rules.md",
        "ocr_extraction_rules.md",
        "schema_adherence.md",
    }
