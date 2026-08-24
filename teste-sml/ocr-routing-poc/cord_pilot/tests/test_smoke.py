import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.smoke import execute_arm


class FakeRuntime:
    def __init__(self):
        self.released = False

    def memory(self, stage):
        return {"stage": stage, "torch_allocated_bytes": 10, "torch_reserved_bytes": 20, "nvml_used_bytes": 30}

    def load(self, config):
        return "model", "processor", 1.25

    def prepare(self, processor, image, prompt):
        return {"input_ids": "cuda:0", "pixel_values": "cuda:0"}

    def audit(self, model, tensors):
        return {"passed": True, "parameter_devices": {"cuda:0": 1}, "tensor_devices": tensors}

    def generate(self, model, processor, tensors, generation):
        during = self.memory("during_generation")
        return '{"total":"8.00","items":[]}', 0.75, during

    def release(self, model, processor, tensors):
        self.released = True


def test_execute_arm_records_all_memory_stages_raw_output_and_releases(tmp_path):
    runtime = FakeRuntime()
    schema = {"type": "object", "required": ["total", "items"]}
    output = tmp_path / "B.json"

    result = execute_arm(
        arm="B", config={"generation": {"do_sample": False}}, runtime=runtime,
        image=b"png", prompt="prompt", schema=schema, output_path=output,
        document_id="cord-v1:validation:50:hash", provenance={"image_sha256": "hash"},
    )

    assert runtime.released is True
    assert result["status"] == "success"
    assert result["flow"] == "imagem→VLM local multimodal"
    assert result["raw_output"] == '{"total":"8.00","items":[]}'
    assert result["load_seconds"] == 1.25
    assert result["generation_seconds"] == 0.75
    assert [x["stage"] for x in result["memory"]] == [
        "before_load", "after_load", "during_generation", "after_generation", "after_release"
    ]
    assert json.loads(output.read_text(encoding="utf-8"))["document_id"] == result["document_id"]


def test_execute_arm_keeps_invalid_json_as_failure_in_denominator(tmp_path):
    runtime = FakeRuntime()
    runtime.generate = lambda *args: ("not-json", 0.5, runtime.memory("during_generation"))

    result = execute_arm(
        arm="C", config={}, runtime=runtime, image=b"png", prompt="p",
        schema={"type": "object"}, output_path=tmp_path / "C.json",
        document_id="doc", provenance={},
    )

    assert result["status"] == "invalid_json"
    assert result["included_in_denominator"] is True
    assert result["raw_output"] == "not-json"


def test_execute_arm_accepts_json_inside_a_single_markdown_fence(tmp_path):
    runtime = FakeRuntime()
    runtime.generate = lambda *args: (
        """```json
{"total":"8.00","items":[]}
```""", 0.5, runtime.memory("during_generation")
    )

    result = execute_arm(
        arm="B", config={}, runtime=runtime, image=b"png", prompt="p",
        schema={"type": "object", "required": ["total", "items"]}, output_path=tmp_path / "B.json",
        document_id="doc", provenance={},
    )

    assert result["status"] == "success"
    assert result["parsed_output"] == {"total": "8.00", "items": []}
    assert result["output_format"] == "markdown_json_fence"
