from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


BASE_SNAPSHOT = "24b9da6f9f8fddac102e2240fa0d073f98c65b75"
ADAPTER_SHA256 = "bace4499372ff2652f92360b9b43583064567a10dc26904ed48606cbb712e235"


@dataclass(frozen=True)
class PilotArmConfig:
    arm: str
    base_path: Path
    base_snapshot: str
    processor_source: Path
    adapter_path: Path | None
    adapter_sha256: str | None
    prompt_path: Path
    prompt_sha256: str
    generation: tuple[tuple[str, object], ...]
    local_files_only: bool


def _adapter_tree_sha256(adapter_path: Path) -> str | None:
    if not adapter_path.is_dir():
        return None
    digest = hashlib.sha256()
    for path in sorted(item for item in adapter_path.rglob("*") if item.is_file()):
        digest.update(str(path.relative_to(adapter_path)).encode("utf-8"))
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def build_arm_configs(base_path: Path, adapter_path: Path, prompt_path: Path) -> dict[str, PilotArmConfig]:
    prompt_sha256 = hashlib.sha256(prompt_path.read_bytes()).hexdigest()
    common = {
        "base_path": base_path,
        "base_snapshot": base_path.name,
        "processor_source": base_path,
        "prompt_path": prompt_path,
        "prompt_sha256": prompt_sha256,
        "generation": (("do_sample", False), ("max_new_tokens", 512), ("use_cache", True)),
        "local_files_only": True,
    }
    return {
        "B": PilotArmConfig(arm="B", adapter_path=None, adapter_sha256=None, **common),
        "C": PilotArmConfig(arm="C", adapter_path=adapter_path, adapter_sha256=ADAPTER_SHA256, **common),
        "D": PilotArmConfig(
            arm="D",
            adapter_path=adapter_path,
            adapter_sha256=_adapter_tree_sha256(adapter_path),
            **common,
        ),
    }
