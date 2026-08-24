"""Loader and metrics for the ClinOCR-Bench external OCR validation set."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Iterable, Mapping

import pyarrow.parquet as pq

from .external_validation import choose_external_ids
from .preflight import validate_embedded_image


CLINOCR_SUBSETS = ("normal", "handwriting", "poor", "rotated", "tables", "mixed")
CLINOCR_SPLITS = ("train", "test")
CLINOCR_COLUMNS = (
    "doc_id", "image", "ground_truth", "subset", "template", "sample", "homo_id", "hetero_id",
)


def _parquet_path(raw_root: Path, subset: str, split: str) -> Path:
    if subset not in CLINOCR_SUBSETS:
        raise ValueError(f"subset ClinOCR desconhecido: {subset}")
    if split not in CLINOCR_SPLITS:
        raise ValueError(f"split ClinOCR desconhecido: {split}")
    return raw_root / "clinocr_bench" / "huggingface" / subset / f"{split}-00000-of-00001.parquet"


def normalize_ocr_text(value: Any) -> str:
    """Normaliza apenas finais de linha e espaços laterais para EM textual."""
    if value is None:
        return ""
    lines = str(value).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip()


def ocr_exact_match(predicted: Any, gold: Any) -> bool:
    return bool(normalize_ocr_text(gold)) and normalize_ocr_text(predicted) == normalize_ocr_text(gold)


def _word_accuracy(predicted: str, gold: str) -> float:
    pred_words = re.findall(r"\w+", normalize_ocr_text(predicted).lower(), flags=re.UNICODE)
    gold_words = re.findall(r"\w+", normalize_ocr_text(gold).lower(), flags=re.UNICODE)
    if not gold_words:
        return 1.0 if not pred_words else 0.0
    previous = list(range(len(pred_words) + 1))
    for i, gold_word in enumerate(gold_words, 1):
        current = [i]
        for j, pred_word in enumerate(pred_words, 1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (gold_word != pred_word),
            ))
        previous = current
    return max(0.0, 1.0 - previous[-1] / len(gold_words))


def load_clinocr_documents(
    raw_root: Path, *, split: str = "test", subset: str | None = None,
    size: int | None = None, seed: int = 42,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load ClinOCR rows as runtime documents with provenance and image bytes."""
    subsets = (subset,) if subset is not None else CLINOCR_SUBSETS
    rows: list[dict[str, Any]] = []
    for subset_name in subsets:
        path = _parquet_path(raw_root, subset_name, split)
        if not path.is_file():
            raise FileNotFoundError(f"ClinOCR parquet ausente: {path}")
        table = pq.ParquetFile(path).read(columns=list(CLINOCR_COLUMNS))
        for row in table.to_pylist():
            image = row["image"]["bytes"]
            validate_embedded_image(image)
            rows.append({
                "document_id": f"clinocr_bench:{subset_name}:{row['doc_id']}",
                "image": image,
                "provenance": {
                    "image_sha256": hashlib.sha256(image).hexdigest(),
                    "gold_text": normalize_ocr_text(row["ground_truth"]),
                    "source": "ClinOCR-Bench/ClinOCR-Bench",
                    "subset": subset_name,
                    "split": split,
                    "template": str(row["template"]),
                    "sample": str(row["sample"]),
                    "homo_id": str(row["homo_id"]),
                    "hetero_id": str(row["hetero_id"]),
                    "source_path": str(path.relative_to(raw_root)),
                },
            })
    if size is not None:
        if size < 1 or size > len(rows):
            raise ValueError(f"size deve estar entre 1 e {len(rows)}")
        selected = set(choose_external_ids([row["document_id"] for row in rows], size=size, seed=seed))
        rows = [row for row in rows if row["document_id"] in selected]
    return rows, {
        "dataset": "clinocr_bench", "split": split, "subsets": list(subsets),
        "source_records": sum(1 for _ in rows) if size is None else None,
        "selected_records": len(rows), "seed": seed if size is not None else None,
    }


def evaluate_clinocr_text(predictions: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = list(predictions)
    exact = 0
    word_scores: list[float] = []
    failures = 0
    per_subset: dict[str, dict[str, int | float]] = {}
    per_document = []
    for row in rows:
        provenance = row["provenance"]
        gold = str(provenance["gold_text"])
        parsed = row.get("parsed_output") if row.get("status") == "success" else None
        predicted = parsed.get("text") if isinstance(parsed, Mapping) else parsed
        ok = ocr_exact_match(predicted, gold)
        score = _word_accuracy(str(predicted or ""), gold)
        subset = str(provenance["subset"])
        bucket = per_subset.setdefault(subset, {"n": 0, "exact": 0, "word_accuracy_sum": 0.0})
        bucket["n"] += 1
        bucket["exact"] += int(ok)
        bucket["word_accuracy_sum"] += score
        exact += int(ok)
        word_scores.append(score)
        failures += int(row.get("status") != "success")
        per_document.append({"document_id": row["document_id"], "subset": subset, "status": row.get("status"), "exact_match": ok, "word_accuracy": score})
    for bucket in per_subset.values():
        bucket["exact_rate"] = bucket["exact"] / bucket["n"] if bucket["n"] else None
        bucket["word_accuracy"] = bucket["word_accuracy_sum"] / bucket["n"] if bucket["n"] else None
        del bucket["word_accuracy_sum"]
    return {
        "protocol": "clinocr_bench_external_ocr_v1",
        "n_documents": len(rows),
        "text_exact_match": {"correct": exact, "rate": exact / len(rows) if rows else None},
        "word_accuracy": sum(word_scores) / len(word_scores) if word_scores else None,
        "failure": {"count": failures, "denominator": len(rows), "rate": failures / len(rows) if rows else None},
        "per_subset": per_subset,
        "per_document": per_document,
    }
