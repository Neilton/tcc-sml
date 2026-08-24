import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.model_contract import build_arm_configs


def test_base_and_adapter_share_processor_prompt_and_generation_parameters():
    prompt = ROOT / "prompts" / "extract_total_items_v1.txt"
    base = Path("/cache/snapshots/24b9da6f9f8fddac102e2240fa0d073f98c65b75")
    adapter = Path("adapters/qwen3-vl-tcc-4b")

    configs = build_arm_configs(base, adapter, prompt)

    assert configs["B"].base_snapshot == configs["C"].base_snapshot
    assert configs["B"].processor_source == configs["C"].processor_source
    assert configs["B"].prompt_sha256 == configs["C"].prompt_sha256
    assert configs["B"].generation == configs["C"].generation
    assert configs["B"].adapter_path is None
    assert configs["C"].adapter_path == adapter
    assert configs["C"].adapter_sha256 == "bace4499372ff2652f92360b9b43583064567a10dc26904ed48606cbb712e235"
    assert configs["D"].adapter_path == adapter
    assert configs["D"].adapter_sha256 is not None
    assert len(configs["D"].adapter_sha256) == 64
    assert configs["B"].local_files_only is True
    assert configs["C"].local_files_only is True


def test_base_snapshot_is_derived_from_the_selected_base_path():
    prompt = ROOT / "prompts" / "extract_total_items_v1.txt"
    base = Path("/cache/snapshots/qwen25vl7b-revision")
    adapter = Path("adapters/qwen3-vl-tcc-4b")

    configs = build_arm_configs(base, adapter, prompt)

    assert configs["B"].base_snapshot == "qwen25vl7b-revision"
