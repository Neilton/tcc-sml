#!/usr/bin/env python3
"""F0.2 — Validação de ambiente (Blackwell sm_120 / CUDA 12.8).

Verifica se a máquina está pronta para treinar QLoRA e servir SLMs localmente.
Não treina nada: apenas inspeciona torch/CUDA/GPU/RAM e dependências críticas.

Uso:
    python scripts/check_env.py

Saída: relatório legível + código de saída 0 (pronto) ou 1 (algo bloqueia o F0.5).
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys

# Capability esperada da RTX 5060 Ti (Blackwell). sm_120 == (12, 0).
EXPECTED_CC = (12, 0)
MIN_VRAM_GB = 14.0  # margem p/ QLoRA 3B folgado; 7B exige grad-checkpointing


def _ok(msg: str) -> None:
    print(f"  [OK]    {msg}")


def _warn(msg: str) -> None:
    print(f"  [AVISO] {msg}")


def _fail(msg: str) -> None:
    print(f"  [FALHA] {msg}")


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> int:
    blocking = 0
    warnings = 0

    section("Sistema")
    print(f"  Python   : {platform.python_version()}")
    print(f"  Plataforma: {platform.platform()}")

    section("PyTorch / CUDA")
    try:
        import torch
    except ImportError:
        _fail("torch não instalado. Instale com índice cu128 (ver requirements.txt).")
        return 1

    print(f"  torch    : {torch.__version__}")
    cuda_ok = torch.cuda.is_available()
    if not cuda_ok:
        _fail("CUDA indisponível para o torch. Build sem GPU ou driver/WSL incorreto.")
        blocking += 1
    else:
        name = torch.cuda.get_device_name(0)
        cc = torch.cuda.get_device_capability(0)
        total_vram = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        cuda_build = getattr(torch.version, "cuda", None)
        print(f"  GPU      : {name}")
        print(f"  Capability: sm_{cc[0]}{cc[1]} {cc}")
        print(f"  VRAM total: {total_vram:.1f} GB")
        print(f"  CUDA build: {cuda_build}")

        if cc == EXPECTED_CC:
            _ok("Capability sm_120 confirmada (Blackwell).")
        elif cc > EXPECTED_CC:
            _warn(f"Capability {cc} acima do esperado {EXPECTED_CC}; provavelmente ok.")
            warnings += 1
        else:
            _warn(
                f"Capability {cc} != {EXPECTED_CC} esperado. "
                "Se não for a 5060 Ti, ajuste EXPECTED_CC."
            )
            warnings += 1

        if cuda_build and cuda_build < "12.8":
            _fail(f"CUDA build {cuda_build} < 12.8 — kernels sm_120 podem faltar.")
            blocking += 1

        if total_vram < MIN_VRAM_GB:
            _warn(f"VRAM {total_vram:.1f} GB < {MIN_VRAM_GB} GB de referência.")
            warnings += 1

    section("Memória do host")
    try:
        import os

        page = os.sysconf("SC_PAGE_SIZE")
        npages = os.sysconf("SC_PHYS_PAGES")
        ram_gb = (page * npages) / (1024**3)
        print(f"  RAM      : {ram_gb:.1f} GB")
        if ram_gb < 32:
            _warn("RAM < 32 GB no ambiente. Em WSL, suba memória em ~/.wslconfig.")
            warnings += 1
    except (ValueError, OSError):
        _warn("Não foi possível medir a RAM neste SO.")

    section("Dependências críticas")
    for mod in ("bitsandbytes", "transformers", "peft", "trl", "unsloth", "jsonschema"):
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", "?")
            _ok(f"{mod} {ver}")
        except Exception as exc:  # noqa: BLE001 — relatório, não interrompe
            _fail(f"{mod} não importável: {exc}")
            blocking += 1

    section("Ferramentas externas (binários)")
    for tool, hint in (
        ("ollama", "https://ollama.com — serving local dos SLMs"),
        ("tesseract", "sudo apt-get install tesseract-ocr tesseract-ocr-por"),
    ):
        if shutil.which(tool):
            try:
                out = subprocess.run(
                    [tool, "--version"], capture_output=True, text=True, timeout=10
                ).stdout.splitlines()[:1]
                _ok(f"{tool}: {out[0] if out else 'instalado'}")
            except Exception:  # noqa: BLE001
                _ok(f"{tool}: instalado")
        else:
            _warn(f"{tool} não encontrado no PATH ({hint}).")
            warnings += 1

    section("Veredito")
    if blocking:
        _fail(f"{blocking} item(ns) bloqueante(s). Corrija antes do smoke_qlora.py (F0.5).")
        return 1
    if warnings:
        _warn(f"Pronto com {warnings} aviso(s). Prossiga para o treino-fumaça (F0.5).")
        return 0
    _ok("Ambiente pronto. Prossiga para o treino-fumaça (F0.5).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
