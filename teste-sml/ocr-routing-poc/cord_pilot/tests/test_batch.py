import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.batch import execute_batch_arm
from test_smoke import FakeRuntime


def test_batch_loads_once_generates_every_document_and_preserves_failures(tmp_path):
    runtime = FakeRuntime()
    calls = {"load": 0, "generate": 0}
    original_load, original_generate = runtime.load, runtime.generate
    runtime.load = lambda config: (calls.__setitem__("load", calls["load"] + 1) or original_load(config))
    runtime.generate = lambda *args: (calls.__setitem__("generate", calls["generate"] + 1) or original_generate(*args))
    docs = [
        {"document_id": f"doc-{i}", "image": b"png", "provenance": {"image_sha256": str(i)}}
        for i in range(3)
    ]

    result = execute_batch_arm(
        arm="B", config={"generation": {}}, runtime=runtime, documents=docs,
        prompt="p", schema={"type": "object", "required": ["total", "items"]},
        output_path=tmp_path / "B.json",
    )

    assert calls == {"load": 1, "generate": 3}
    assert result["flow"] == "imagem→VLM local multimodal"
    assert len(result["predictions"]) == 3
    assert all(row["included_in_denominator"] for row in result["predictions"])
    assert runtime.released is True


def test_batch_records_runtime_preprocessing_for_each_prediction(tmp_path):
    runtime = FakeRuntime()
    runtime.last_preprocessing = {
        "mode": "max_width_lanczos",
        "max_width": 448,
        "before": {"width": 896, "height": 448},
        "after": {"width": 448, "height": 224},
    }

    result = execute_batch_arm(
        arm="B", config={"generation": {}}, runtime=runtime,
        documents=[{"document_id": "doc-1", "image": b"png", "provenance": {}}],
        prompt="p", schema={"type": "object", "required": ["total", "items"]},
        output_path=tmp_path / "B.json",
    )

    assert result["predictions"][0]["image_preprocessing"] == runtime.last_preprocessing


def test_batch_records_markdown_json_fence_as_a_transport_format(tmp_path):
    runtime = FakeRuntime()
    runtime.generate = lambda *args: (
        """```json
{"total":"8.00","items":[]}
```""", 0.5, runtime.memory("during_generation")
    )

    result = execute_batch_arm(
        arm="B", config={"generation": {}}, runtime=runtime,
        documents=[{"document_id": "doc-1", "image": b"png", "provenance": {}}],
        prompt="p", schema={"type": "object", "required": ["total", "items"]},
        output_path=tmp_path / "B.json",
    )

    prediction = result["predictions"][0]
    assert prediction["status"] == "success"
    assert prediction["output_format"] == "markdown_json_fence"


def test_batch_checkpoints_completed_documents_and_resume_skips_them(tmp_path):
    class InterruptingRuntime(FakeRuntime):
        def __init__(self):
            super().__init__()
            self.generate_calls = 0

        def generate(self, *args):
            self.generate_calls += 1
            if self.generate_calls == 2:
                raise KeyboardInterrupt("simulated interruption")
            return super().generate(*args)

    docs = [
        {"document_id": f"doc-{i}", "image": b"png", "provenance": {"image_sha256": str(i)}}
        for i in range(3)
    ]
    output = tmp_path / "B.json"
    interrupted = InterruptingRuntime()

    with pytest.raises(KeyboardInterrupt, match="simulated interruption"):
        execute_batch_arm(
            arm="B", config={"generation": {}}, runtime=interrupted, documents=docs,
            prompt="p", schema={"type": "object", "required": ["total", "items"]},
            output_path=output,
        )

    checkpoint = json.loads(output.read_text(encoding="utf-8"))
    assert checkpoint["run_status"] == "running"
    assert [row["document_id"] for row in checkpoint["predictions"]] == ["doc-0"]
    assert interrupted.released is True

    resumed = FakeRuntime()
    calls = []
    original_generate = resumed.generate
    resumed.generate = lambda *args: (calls.append("generate") or original_generate(*args))
    progress = []

    result = execute_batch_arm(
        arm="B", config={"generation": {}}, runtime=resumed, documents=docs,
        prompt="p", schema={"type": "object", "required": ["total", "items"]},
        output_path=output, resume=True,
        progress=lambda completed, total, prediction: progress.append(
            (completed, total, prediction["document_id"])
        ),
    )

    assert result["run_status"] == "complete"
    assert [row["document_id"] for row in result["predictions"]] == ["doc-0", "doc-1", "doc-2"]
    assert len(calls) == 2
    assert progress == [(2, 3, "doc-1"), (3, 3, "doc-2")]
