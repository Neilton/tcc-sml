import sys
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot import real_runtime


def test_resize_for_training_width_downscales_and_preserves_aspect_ratio():
    image = Image.new("RGB", (896, 448), "white")

    resized = real_runtime.resize_for_training_width(image, max_width=448)

    assert resized.size == (448, 224)


def test_resize_for_training_width_does_not_upscale_smaller_images():
    image = Image.new("RGB", (320, 640), "white")

    resized = real_runtime.resize_for_training_width(image, max_width=448)

    assert resized.size == (320, 640)


def test_prepare_applies_configured_width_and_records_dimensions():
    class Prepared(dict):
        def to(self, device):
            assert device == "cuda"
            return self

    class RecordingProcessor:
        def apply_chat_template(self, messages, tokenize, add_generation_prompt):
            assert tokenize is False
            assert add_generation_prompt is True
            return "rendered"

        def __call__(self, *, text, images, padding, add_special_tokens, return_tensors):
            assert text == ["rendered"]
            assert padding is True
            assert add_special_tokens is False
            assert return_tensors == "pt"
            self.image_size = images[0].size
            return Prepared()

    buffer = BytesIO()
    Image.new("RGB", (896, 448), "white").save(buffer, format="PNG")
    runtime = object.__new__(real_runtime.RealCudaRuntime)
    runtime.resize_width = 448
    processor = RecordingProcessor()

    runtime.prepare(processor, buffer.getvalue(), "extraia")

    assert processor.image_size == (448, 224)
    assert runtime.last_preprocessing == {
        "mode": "max_width_lanczos",
        "max_width": 448,
        "before": {"width": 896, "height": 448},
        "after": {"width": 448, "height": 224},
    }
