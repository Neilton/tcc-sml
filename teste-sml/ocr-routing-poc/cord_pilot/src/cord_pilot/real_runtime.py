from __future__ import annotations

import gc
import io
import subprocess
import threading
import time
from dataclasses import asdict
from typing import Any

from PIL import Image

from .gpu_gate import assert_cuda_runtime, audit_model_devices
from .offline import configure_offline_environment


def resize_for_training_width(image: Image.Image, *, max_width: int) -> Image.Image:
    if max_width < 1:
        raise ValueError("max_width deve ser positivo")
    width, height = image.size
    if width <= max_width:
        return image
    resized_height = max(1, round(height * max_width / width))
    return image.resize((max_width, resized_height), Image.Resampling.LANCZOS)


class RealCudaRuntime:
    def __init__(self, arm: str, *, resize_width: int | None = None):
        if resize_width is not None and resize_width < 1:
            raise ValueError("resize_width deve ser positivo")
        self.arm = arm
        self.resize_width = resize_width
        self.last_preprocessing: dict[str, object] | None = None
        configure_offline_environment()
        self.cuda_gate = assert_cuda_runtime()

    def _nvml_used_bytes(self) -> int:
        completed = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
            check=True, capture_output=True, text=True, timeout=10,
        )
        return int(completed.stdout.strip().splitlines()[0]) * 1024**2

    def memory(self, stage: str) -> dict[str, object]:
        import torch
        return {
            "stage": stage,
            "monotonic_seconds": time.perf_counter(),
            "torch_allocated_bytes": int(torch.cuda.memory_allocated(0)),
            "torch_reserved_bytes": int(torch.cuda.memory_reserved(0)),
            "torch_max_allocated_bytes": int(torch.cuda.max_memory_allocated(0)),
            "torch_max_reserved_bytes": int(torch.cuda.max_memory_reserved(0)),
            "nvml_used_bytes": self._nvml_used_bytes(),
        }

    def load(self, config):
        from unsloth import FastVisionModel
        started = time.perf_counter()
        model, processor = FastVisionModel.from_pretrained(
            model_name=str(config.base_path), load_in_4bit=True,
            local_files_only=True, device_map={"": 0},
        )
        if config.adapter_path is not None:
            from peft import PeftModel
            model = PeftModel.from_pretrained(
                model, str(config.adapter_path), local_files_only=True, is_trainable=False,
            )
        FastVisionModel.for_inference(model)
        return model, processor, time.perf_counter() - started

    def prepare(self, processor, image: bytes, prompt: str):
        pil_image = Image.open(io.BytesIO(image)).convert("RGB")
        before_width, before_height = pil_image.size
        if self.resize_width is not None:
            pil_image = resize_for_training_width(pil_image, max_width=self.resize_width)
            mode = "max_width_lanczos"
        else:
            mode = "none"
        after_width, after_height = pil_image.size
        self.last_preprocessing = {
            "mode": mode,
            "max_width": self.resize_width,
            "before": {"width": before_width, "height": before_height},
            "after": {"width": after_width, "height": after_height},
        }
        messages = [{"role": "user", "content": [
            {"type": "image", "image": pil_image}, {"type": "text", "text": prompt}
        ]}]
        rendered = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        return processor(
            text=[rendered], images=[pil_image], padding=True,
            add_special_tokens=False, return_tensors="pt",
        ).to("cuda")

    def audit(self, model, tensors):
        probes = {name: value for name, value in tensors.items() if hasattr(value, "device")}
        return asdict(audit_model_devices(model, probes))

    def generate(self, model, processor, tensors, generation):
        import torch
        parameters = dict(generation)
        samples: list[dict[str, object]] = []
        stop = threading.Event()

        def sample() -> None:
            while not stop.is_set():
                try:
                    samples.append(self.memory("during_generation_sample"))
                except Exception as exc:
                    samples.append({"stage": "during_generation_sample", "sampling_error": f"{type(exc).__name__}: {exc}"})
                stop.wait(0.1)

        thread = threading.Thread(target=sample, daemon=True)
        thread.start()
        started = time.perf_counter()
        try:
            with torch.inference_mode():
                generated = model.generate(**tensors, **parameters)
            elapsed = time.perf_counter() - started
        finally:
            stop.set()
            thread.join(timeout=10)
        completion = generated[:, tensors["input_ids"].shape[1]:]
        raw = processor.batch_decode(completion, skip_special_tokens=True)[0]
        valid_samples = [sample for sample in samples if "nvml_used_bytes" in sample]
        peak = max(valid_samples, key=lambda sample: int(sample["nvml_used_bytes"])) if valid_samples else self.memory("during_generation")
        return raw, elapsed, {**peak, "stage": "during_generation", "sample_count": len(samples)}

    def release(self, model, processor, tensors):
        import torch
        del model, processor, tensors
        gc.collect()
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
