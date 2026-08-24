from __future__ import annotations

import statistics
import unicodedata
from typing import Any, Iterable, Mapping


def _text(value: Any) -> str | None:
    if value is None:
        return None
    return " ".join(unicodedata.normalize("NFC", str(value)).split())


def _metric(correct: int, denominator: int, denominator_name: str = "applicable") -> dict[str, Any]:
    return {"correct": correct, denominator_name: denominator, "rate": correct / denominator if denominator else None}


def evaluate_batch(predictions: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = list(predictions)
    counts = {name: [0, 0] for name in ("total", "description", "quantity", "amount")}
    hallucination = [0, 0]
    complete = 0
    per_document = []
    failures = 0
    latencies = []
    for row in rows:
        gold = row["provenance"]["gold"]
        pred = row.get("parsed_output") if row.get("status") == "success" else None
        failed = pred is None
        failures += int(failed)
        latency = float(row.get("generation_seconds", 0.0)); latencies.append(latency)
        field_results = []
        gold_total = gold["total"]
        if gold_total["applicable"]:
            counts["total"][1] += 1
            ok = not failed and _text(pred.get("total")) == _text(gold_total["normalized_value"])
            counts["total"][0] += int(ok); field_results.append(ok)
        else:
            hallucination[1] += 1
            invented = not failed and pred.get("total") is not None
            hallucination[0] += int(invented); field_results.append(not invented)
        gold_items = gold["items"]
        pred_items = pred.get("items", []) if not failed and isinstance(pred.get("items"), list) else []
        list_ok = len(gold_items) == len(pred_items)
        for index, item in enumerate(gold_items):
            predicted = pred_items[index] if index < len(pred_items) and isinstance(pred_items[index], dict) else {}
            for source, target, name in (("description", "description", "description"), ("quantity", "quantity", "quantity")):
                expected = item.get(source)
                if expected is not None:
                    counts[name][1] += 1
                    ok = not failed and _text(predicted.get(target)) == _text(expected)
                    counts[name][0] += int(ok); field_results.append(ok); list_ok &= ok
            amount = item["amount"]
            if amount["applicable"]:
                counts["amount"][1] += 1
                ok = not failed and _text(predicted.get("amount")) == _text(amount["normalized_value"])
                counts["amount"][0] += int(ok); field_results.append(ok); list_ok &= ok
        document_ok = not failed and list_ok and all(field_results)
        complete += int(document_ok)
        per_document.append({"document_id": row["document_id"], "status": row["status"], "ordered_list_em": list_ok and not failed, "document_complete": document_ok, "generation_seconds": latency})
    n = len(rows)
    return {
        "n_documents": n,
        "total_string_em": _metric(*counts["total"]),
        "total_hallucination": {"count": hallucination[0], "non_applicable": hallucination[1], "rate": hallucination[0] / hallucination[1] if hallucination[1] else None},
        "item_description_em": _metric(*counts["description"]),
        "item_quantity_em": _metric(*counts["quantity"]),
        "item_amount_string_em": _metric(*counts["amount"]),
        "document_complete": _metric(complete, n, "denominator"),
        "failure": {"count": failures, "denominator": n, "rate": failures / n if n else None},
        "generation_latency_seconds": {"median": statistics.median(latencies), "min": min(latencies), "max": max(latencies)} if latencies else None,
        "per_document": per_document,
    }
