import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import distill_seo as SEO  # noqa: E402
import prepare_ocr_data as OCR  # noqa: E402


def _seo_output():
    return {
        "title": "Guia prático para organizar arquivos digitais",
        "meta_description": (
            "Aprenda a organizar arquivos digitais com segurança, clareza e "
            "um método simples para encontrar documentos rapidamente."
        ),
        "key_takeaways": ["a", "b", "c", "d"],
        "headings": [{"level": 1, "text": "Organizar arquivos"}],
        "body": "Conteúdo",
        "tables": [],
        "faq": [],
        "jsonld": [{"@type": "Article"}],
    }


def test_revision_queue_stays_pending():
    source = {"article": "Texto original", "primary_keyword": "teste"}
    rows, cost = SEO.distill_revisions(
        [source], gen_fn=lambda prompt, schema: {"title": "candidato"}
    )
    assert cost == 0 and rows[0]["review_status"] == "pending"
    assert "Texto original" in SEO.build_revision_prompt(source)
    assert "RUBRICA BASEADA EM EVIDÊNCIAS" in SEO.build_revision_prompt(source)


def test_ocr_promotes_only_approved_and_rewrites_image_path(tmp_path):
    review_dir = tmp_path / "review"
    review_dir.mkdir()
    image = tmp_path / "receipt.png"
    image.write_bytes(b"image")
    def row(item_id, status, merchant):
        return {
            "id": item_id,
            "review_status": status,
            "input": {"image": "../receipt.png"},
            "output": {
                "transcription": f"{merchant} TOTAL 10",
                "doc_type": "receipt",
                "merchant": merchant,
                "date": "2026-01-01",
                "total": 10.0,
            },
        }

    rows = [row("ok1", "approved", "LOJA 1"), row("ok2", "approved", "LOJA 2"),
            row("ok3", "approved", "LOJA 3"), row("no", "pending", "LOJA 4")]
    review = review_dir / "ocr.jsonl"
    review.write_text("".join(json.dumps(row) + "\n" for row in rows))
    assert OCR.promote(review, tmp_path / "ocr") == 3
    promoted = [
        json.loads(line)
        for split in ("train", "val", "test")
        for line in (tmp_path / f"ocr/{split}/ocr.jsonl").read_text().splitlines()
    ]
    assert {item["id"] for item in promoted} == {"ok1", "ok2", "ok3"}
    assert all(
        (tmp_path / f"ocr/{split}" / item["input"]["image"]).resolve() == image.resolve()
        for split in ("train", "val", "test")
        for item in map(json.loads, (tmp_path / f"ocr/{split}/ocr.jsonl").read_text().splitlines())
    )


def test_parse_european_total():
    assert OCR.parse_total("1.234,56") == 1234.56


def test_normalize_review_limits_keeps_item_pending(tmp_path):
    output = {
        "title": "Guia muito detalhado para organizar arquivos digitais com segurança e clareza",
        "meta_description": (
            "Aprenda a organizar arquivos digitais com um método simples, seguro e "
            "reproduzível para encontrar documentos rapidamente e manter cópias de segurança."
        ),
        "key_takeaways": ["a", "b", "c", "d"],
        "headings": [{"level": 1, "text": "Organizar arquivos"}],
        "body": "Conteúdo",
        "tables": [],
        "faq": [],
        "jsonld": [{"@type": "Article"}],
    }
    path = tmp_path / "seo.jsonl"
    path.write_text(json.dumps({
        "id": "x",
        "review_status": "pending",
        "input": {"article": "Texto", "primary_keyword": "arquivos"},
        "output": output,
    }) + "\n")

    assert SEO.normalize_review_queue(path) == 1
    row = json.loads(path.read_text())
    assert row["review_status"] == "pending"
    assert len(row["output"]["title"]) <= 70
    assert len(row["output"]["meta_description"]) <= 155


def test_seo_promotion_does_not_leak_primary_keyword(tmp_path):
    groups = ["g0"] + [f"g{i}" for i in range(1, 8)] + ["g0"]
    review = tmp_path / "seo-review.jsonl"
    review.write_text("".join(json.dumps({
        "id": str(index),
        "review_status": "approved",
        "input": {"article": "Texto", "primary_keyword": group},
        "output": _seo_output(),
    }) + "\n" for index, group in enumerate(groups)))

    SEO.promote_revisions(review, tmp_path / "seo")
    split_groups = {
        split: {
            row["input"]["primary_keyword"]
            for row in map(json.loads, (tmp_path / f"seo/{split}/seo.jsonl").read_text().splitlines())
        }
        for split in ("train", "val", "test")
    }
    assert not (split_groups["train"] & split_groups["val"])
    assert not (split_groups["train"] & split_groups["test"])
    assert not (split_groups["val"] & split_groups["test"])


def test_ocr_promotion_does_not_leak_merchant(tmp_path):
    review_dir = tmp_path / "review"
    review_dir.mkdir()
    groups = ["g0"] + [f"g{i}" for i in range(1, 8)] + ["g0"]
    rows = []
    for index, merchant in enumerate(groups):
        image = tmp_path / f"{index}.png"
        image.write_bytes(b"image")
        rows.append({
            "id": str(index),
            "review_status": "approved",
            "input": {"image": f"../{index}.png"},
            "output": {
                "transcription": f"{merchant} TOTAL 1",
                "doc_type": "receipt",
                "merchant": merchant,
                "date": "2026-01-01",
                "total": 1.0,
            },
        })
    review = review_dir / "ocr.jsonl"
    review.write_text("".join(json.dumps(row) + "\n" for row in rows))

    OCR.promote(review, tmp_path / "ocr")
    split_groups = {
        split: {
            row["output"]["merchant"]
            for row in map(json.loads, (tmp_path / f"ocr/{split}/ocr.jsonl").read_text().splitlines())
        }
        for split in ("train", "val", "test")
    }
    assert not (split_groups["train"] & split_groups["val"])
    assert not (split_groups["train"] & split_groups["test"])
    assert not (split_groups["val"] & split_groups["test"])
