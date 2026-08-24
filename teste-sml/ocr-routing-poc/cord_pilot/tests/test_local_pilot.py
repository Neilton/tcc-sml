import json
import io
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import cord_pilot.local_pilot as local_pilot
from cord_pilot.preflight import PreflightError


def _manifest_row(document_id, offset, digest, gold, split="validation"):
    return {
        "document_id": document_id,
        "eligible": True,
        "original_split": split,
        "image_sha256": digest,
        "parquet_relpath": f"data/{split}.parquet",
        "row_group": 0,
        "row_offset": offset,
        "normalized_gold": gold,
        "gold_ref": f"{split}.parquet#row_offset={offset}:ground_truth",
        "source": "fixture/cord",
    }


def test_load_sample_documents_reads_group_once_and_preserves_frozen_order(tmp_path, monkeypatch):
    import hashlib

    raw_root = tmp_path / "raw"
    parquet_path = raw_root / "data" / "validation.parquet"
    parquet_path.parent.mkdir(parents=True)
    images = []
    for color in ("red", "blue"):
        buffer = io.BytesIO()
        Image.new("RGB", (2, 2), color).save(buffer, format="PNG")
        images.append(buffer.getvalue())
    image_type = pa.struct([pa.field("bytes", pa.binary()), pa.field("path", pa.string())])
    table = pa.table({"image": pa.array(
        [{"bytes": value, "path": None} for value in images], type=image_type,
    )})
    pq.write_table(table, parquet_path, row_group_size=2)

    gold = {"total": {"applicable": False}, "items": []}
    rows = [
        _manifest_row("doc-0", 0, hashlib.sha256(images[0]).hexdigest(), gold),
        _manifest_row("doc-1", 1, hashlib.sha256(images[1]).hexdigest(), gold),
    ]
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    sample = tmp_path / "sample.json"
    sample.write_text(json.dumps({
        "split": "validation", "document_ids": ["doc-1", "doc-0"],
    }), encoding="utf-8")

    real_parquet_file = pq.ParquetFile
    reads = []

    class CountingParquetFile:
        def __init__(self, path):
            self.delegate = real_parquet_file(path)

        def read_row_group(self, row_group, columns):
            reads.append((row_group, tuple(columns)))
            return self.delegate.read_row_group(row_group, columns=columns)

    monkeypatch.setattr(local_pilot.pq, "ParquetFile", CountingParquetFile)

    documents = local_pilot.load_sample_documents(manifest, sample, raw_root)

    assert [row["document_id"] for row in documents] == ["doc-1", "doc-0"]
    assert [row["image"] for row in documents] == [images[1], images[0]]
    assert documents[0]["provenance"]["gold"] == gold
    assert reads == [(0, ("image",))]


def test_load_sample_documents_rejects_unknown_document_id(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("", encoding="utf-8")
    sample = tmp_path / "sample.json"
    sample.write_text(json.dumps({
        "split": "validation", "document_ids": ["missing"],
    }), encoding="utf-8")

    with pytest.raises(PreflightError, match="fora do manifesto: missing"):
        local_pilot.load_sample_documents(manifest, sample, tmp_path)


def test_load_sample_documents_rejects_document_outside_frozen_split(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps({
        "document_id": "validation-0",
        "eligible": True,
        "original_split": "validation",
    }) + "\n", encoding="utf-8")
    sample = tmp_path / "sample.json"
    sample.write_text(json.dumps({
        "split": "test", "document_ids": ["validation-0"],
    }), encoding="utf-8")

    with pytest.raises(PreflightError, match="fora do split test elegível"):
        local_pilot.load_sample_documents(manifest, sample, tmp_path)


def test_parser_accepts_dedicated_cord_adapter_arm():
    args = local_pilot._parser().parse_args(["--arm", "D", "--run-id", "cord-d"])

    assert args.arm == "D"


def test_parser_accepts_explicit_prompt_path():
    args = local_pilot._parser().parse_args([
        "--arm", "D", "--run-id", "cord-d", "--prompt-path", "prompts/extract_total_items_v2.txt",
    ])

    assert args.prompt_path == Path("prompts/extract_total_items_v2.txt")


def test_parser_accepts_explicit_resize_width():
    args = local_pilot._parser().parse_args([
        "--arm", "D", "--run-id", "cord-d", "--resize-width", "448",
    ])

    assert args.resize_width == 448


def test_parser_accepts_official_test_split():
    args = local_pilot._parser().parse_args([
        "--arm", "D", "--run-id", "cord-d", "--split", "test",
    ])

    assert args.split == "test"


def test_parser_rejects_nonpositive_resize_width():
    with pytest.raises(SystemExit, match="2"):
        local_pilot._parser().parse_args([
            "--arm", "D", "--run-id", "cord-d", "--resize-width", "0",
        ])


def test_resolve_prompt_path_uses_explicit_existing_prompt(tmp_path):
    prompt = tmp_path / "extract_total_items_v2.txt"
    prompt.write_text("extraia os itens", encoding="utf-8")

    resolved = local_pilot._resolve_prompt_path(tmp_path, prompt)

    assert resolved == prompt.resolve()


def test_resolve_prompt_path_rejects_missing_explicit_prompt(tmp_path):
    missing = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError, match="prompt n.o encontrado"):
        local_pilot._resolve_prompt_path(tmp_path, missing)
