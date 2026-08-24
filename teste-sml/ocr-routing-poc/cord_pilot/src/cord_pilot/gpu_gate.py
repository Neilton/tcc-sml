from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any, Mapping


EXECUTION_LANGUAGE = "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU"


class CudaGateError(RuntimeError):
    pass


@dataclass(frozen=True)
class CudaGateReport:
    passed: bool
    torch_version: str
    torch_cuda_version: str | None
    device_index: int
    device_name: str
    capability: str
    total_memory_bytes: int
    memory: dict[str, int]
    execution_language: str


@dataclass(frozen=True)
class ModelDeviceReport:
    passed: bool
    parameter_devices: dict[str, int]
    buffer_devices: dict[str, int]
    tensor_devices: dict[str, str]
    hf_device_map: dict[str, str]
    execution_language: str


def assert_cuda_runtime(torch_module: Any | None = None) -> CudaGateReport:
    if torch_module is None:
        import torch as torch_module

    if not torch_module.cuda.is_available():
        raise CudaGateError("torch.cuda.is_available()=False; inferência local em GPU abortada")
    index = int(torch_module.cuda.current_device())
    capability_tuple = torch_module.cuda.get_device_capability(index)
    properties = torch_module.cuda.get_device_properties(index)
    return CudaGateReport(
        passed=True,
        torch_version=str(torch_module.__version__),
        torch_cuda_version=getattr(torch_module.version, "cuda", None),
        device_index=index,
        device_name=str(torch_module.cuda.get_device_name(index)),
        capability=f"{capability_tuple[0]}.{capability_tuple[1]}",
        total_memory_bytes=int(properties.total_memory),
        memory={
            "allocated_bytes": int(torch_module.cuda.memory_allocated(index)),
            "reserved_bytes": int(torch_module.cuda.memory_reserved(index)),
        },
        execution_language=EXECUTION_LANGUAGE,
    )


def _device_name(value: Any) -> str:
    return str(getattr(value, "device", value))


def audit_model_devices(model: Any, probe_tensors: Mapping[str, Any]) -> ModelDeviceReport:
    parameters = Counter(_device_name(value) for _, value in model.named_parameters())
    buffers = Counter(_device_name(value) for _, value in model.named_buffers())
    tensor_devices = {name: _device_name(value) for name, value in probe_tensors.items()}

    bad_parameters = [
        f"{name}={_device_name(value)}"
        for name, value in model.named_parameters()
        if not _device_name(value).startswith("cuda")
    ]
    bad_buffers = [
        f"{name}={_device_name(value)}"
        for name, value in model.named_buffers()
        if not _device_name(value).startswith("cuda")
    ]
    bad_tensors = [f"{name}={device}" for name, device in tensor_devices.items() if not device.startswith("cuda")]

    raw_map = getattr(model, "hf_device_map", None) or {}
    normalized_map = {str(name): str(device) for name, device in raw_map.items()}
    bad_map = [
        f"{name}={device}"
        for name, device in normalized_map.items()
        if not (device.startswith("cuda") or device.isdigit())
    ]
    if bad_parameters:
        raise CudaGateError("parâmetros fora da GPU: " + ", ".join(bad_parameters))
    if bad_buffers:
        raise CudaGateError("buffers fora da GPU: " + ", ".join(bad_buffers))
    if bad_tensors:
        raise CudaGateError("tensores de inferência fora da GPU: " + ", ".join(bad_tensors))
    if bad_map:
        raise CudaGateError("hf_device_map contém CPU/offload: " + ", ".join(bad_map))

    return ModelDeviceReport(
        passed=True,
        parameter_devices=dict(parameters),
        buffer_devices=dict(buffers),
        tensor_devices=tensor_devices,
        hf_device_map=normalized_map,
        execution_language=EXECUTION_LANGUAGE,
    )
