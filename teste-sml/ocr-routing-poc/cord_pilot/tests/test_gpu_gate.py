import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cord_pilot.gpu_gate import CudaGateError, assert_cuda_runtime, audit_model_devices


class FakeCuda:
    def __init__(self, available=True):
        self.available = available

    def is_available(self):
        return self.available

    def current_device(self):
        return 0

    def get_device_name(self, index):
        return "NVIDIA GeForce RTX 5060 Ti"

    def get_device_capability(self, index):
        return (12, 0)

    def get_device_properties(self, index):
        return SimpleNamespace(total_memory=16 * 1024**3)

    def memory_allocated(self, index):
        return 2 * 1024**2

    def memory_reserved(self, index):
        return 4 * 1024**2


def fake_torch(available=True):
    return SimpleNamespace(
        cuda=FakeCuda(available),
        __version__="2.9.0+cu128",
        version=SimpleNamespace(cuda="12.8"),
    )


def test_cuda_gate_rejects_unavailable_cuda_with_literal_reason():
    with pytest.raises(CudaGateError, match=r"torch\.cuda\.is_available\(\)=False"):
        assert_cuda_runtime(torch_module=fake_torch(False))


def test_cuda_gate_records_device_capability_memory_and_required_language():
    report = assert_cuda_runtime(torch_module=fake_torch(True))

    assert report.passed is True
    assert report.device_name == "NVIDIA GeForce RTX 5060 Ti"
    assert report.capability == "12.0"
    assert report.total_memory_bytes == 16 * 1024**3
    assert report.memory["allocated_bytes"] == 2 * 1024**2
    assert report.execution_language == "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU"


class DeviceObject:
    def __init__(self, device):
        self.device = device


class FakeModel:
    def __init__(self, parameter_devices, device_map=None):
        self._parameter_devices = parameter_devices
        self.hf_device_map = device_map

    def named_parameters(self):
        return [(name, DeviceObject(device)) for name, device in self._parameter_devices]

    def named_buffers(self):
        return []


def test_model_device_audit_rejects_silent_cpu_parameter():
    model = FakeModel([("layer.0.weight", "cuda:0"), ("layer.1.weight", "cpu")])

    with pytest.raises(CudaGateError, match="layer.1.weight=cpu"):
        audit_model_devices(model, {"input_ids": DeviceObject("cuda:0")})


def test_model_device_audit_rejects_cpu_offload_and_accepts_cuda_tensors():
    model = FakeModel([("layer.weight", "cuda:0")], {"layer": "cuda:0", "head": "cpu"})
    with pytest.raises(CudaGateError, match="hf_device_map.*head=cpu"):
        audit_model_devices(model, {"input_ids": DeviceObject("cuda:0")})

    clean = FakeModel([("layer.weight", "cuda:0")], {"layer": 0})
    report = audit_model_devices(clean, {"input_ids": DeviceObject("cuda:0")})
    assert report.passed is True
    assert report.parameter_devices == {"cuda:0": 1}
    assert report.tensor_devices == {"input_ids": "cuda:0"}
