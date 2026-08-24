from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

CORD_ROOT = Path(__file__).resolve().parents[1]
SRC = CORD_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cord_pilot.router import build_router_dataset  # noqa: E402


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Constrói features sem gold e labels oracle para calibração S-L.",
    )
    parser.add_argument("--local-results", type=Path, required=True)
    parser.add_argument("--external-results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    local_payload = json.loads(args.local_results.read_text(encoding="utf-8"))
    external_payload = json.loads(args.external_results.read_text(encoding="utf-8"))
    rows = build_router_dataset(
        list(local_payload["predictions"]), list(external_payload["predictions"]),
    )
    jsonl = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
    _atomic_write(args.output, jsonl)

    feature_names = list(rows[0]["features"]) if rows else []
    positives = sum(int(row["oracle_escalate"]) for row in rows)
    manifest = {
        "status": "oracle_analysis_only",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_documents": len(rows),
        "class_distribution": {"escalate": positives, "keep_local": len(rows) - positives},
        "feature_names": feature_names,
        "features_use_gold": False,
        "labels_use_gold": True,
        "local_results": str(args.local_results.resolve()),
        "local_results_sha256": _sha256(args.local_results),
        "external_results": str(args.external_results.resolve()),
        "external_results_sha256": _sha256(args.external_results),
        "dataset_sha256": _sha256(args.output),
    }
    manifest_path = args.output.with_name(args.output.stem + "-manifest.json")
    _atomic_write(
        manifest_path,
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
    )
    print(f"dataset={args.output} rows={len(rows)} positives={positives}")
    print(f"manifest={manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
