import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.audit import AuditLogError, write_attempt


def complete_attempt():
    return {
        "run_id": "run-1", "attempt_id": "attempt-1", "timestamp_utc": "2026-08-12T00:00:00Z",
        "dataset": {}, "artifacts": {}, "model": {}, "software": {}, "generation": {},
        "device": {}, "timing": {}, "memory": [], "predictions": [], "metrics": {},
        "exit_code": 0, "status": "success", "error": None,
    }


def test_write_attempt_is_complete_and_never_overwrites(tmp_path):
    path = write_attempt(tmp_path, complete_attempt())
    assert json.loads(path.read_text(encoding="utf-8"))["attempt_id"] == "attempt-1"

    with pytest.raises(FileExistsError):
        write_attempt(tmp_path, complete_attempt())


def test_write_attempt_rejects_missing_fields_and_secret_keys(tmp_path):
    incomplete = complete_attempt(); incomplete.pop("memory")
    with pytest.raises(AuditLogError, match="campos obrigatórios ausentes: memory"):
        write_attempt(tmp_path, incomplete)

    secret = complete_attempt(); secret["model"] = {"api_key": "forbidden"}
    with pytest.raises(AuditLogError, match="chave sensível"):
        write_attempt(tmp_path, secret)
