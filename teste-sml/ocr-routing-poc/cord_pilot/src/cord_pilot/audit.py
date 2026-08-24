from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Mapping


REQUIRED = {
    "run_id", "attempt_id", "timestamp_utc", "dataset", "artifacts", "model",
    "software", "generation", "device", "timing", "memory", "predictions",
    "metrics", "exit_code", "status", "error",
}
SENSITIVE_KEY = re.compile(r"(?:api[_-]?key|secret|password|authorization|access[_-]?token|refresh[_-]?token)", re.I)


class AuditLogError(ValueError):
    pass


def _check_keys(value: Any, path: str = "$") -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            if SENSITIVE_KEY.search(str(key)):
                raise AuditLogError(f"chave sensível proibida em {path}.{key}")
            _check_keys(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _check_keys(nested, f"{path}[{index}]")


def write_attempt(directory: Path, attempt: Mapping[str, Any]) -> Path:
    missing = sorted(REQUIRED - set(attempt))
    if missing:
        raise AuditLogError("campos obrigatórios ausentes: " + ", ".join(missing))
    _check_keys(attempt)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{attempt['attempt_id']}.json"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(attempt, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
    except Exception:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        raise
    return path
