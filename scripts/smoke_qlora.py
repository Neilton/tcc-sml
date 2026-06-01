#!/usr/bin/env python3
"""F0.5 — Treino-fumaça QLoRA (gate Blackwell sm_120).

Objetivo: provar que a RTX 5060 Ti (Blackwell) treina QLoRA 4-bit de um SLM 3B
ANTES de investir em dados (F2) e fine-tuning real (F3). Roda ~20 passos sobre
um dataset minúsculo em memória e salva o adapter. Se isto falhar (OOM ou build
sem kernel sm_120), pare e ajuste versões em requirements.txt.

Uso:
    python scripts/smoke_qlora.py

Sucesso = adapter salvo em adapters/smoke/ sem erro. Não mede qualidade.

Nota de versão: as APIs do Unsloth/TRL mudam entre releases. Os pontos sensíveis
estão comentados; se a assinatura divergir, ajuste conforme a versão instalada.
"""

from __future__ import annotations

import sys
from pathlib import Path

MODEL_NAME = "unsloth/Qwen3-4B-Instruct-2507-unsloth-bnb-4bit"  # SLM principal (braço C)
MAX_SEQ_LEN = 2048
MAX_STEPS = 20
OUT_DIR = Path("adapters/smoke")

# Exemplos dummy no formato das tarefas reais (copy/SEO + OCR→estruturado),
# só para exercitar o loop de treino. Conteúdo é irrelevante aqui.
DUMMY_TEXTS = [
    "### Tarefa: gerar título SEO\nTema: cafeteria de especialidade\n"
    "Título: Café de Especialidade: Guia Completo para Iniciantes em 2026",
    "### Tarefa: estruturar OCR\nTexto: PADARIA SOL  12/03/2026  TOTAL 24,90\n"
    'JSON: {"merchant":"PADARIA SOL","date":"2026-03-12","total":24.90}',
] * 32  # 64 exemplos — suficiente p/ 20 passos com batch 2


def main() -> int:
    try:
        import torch
        from unsloth import FastLanguageModel
    except Exception as exc:  # noqa: BLE001
        print(f"[FALHA] import torch/unsloth: {exc}")
        print("        Verifique a instalação (requirements.txt) e rode check_env.py.")
        return 1

    if not torch.cuda.is_available():
        print("[FALHA] CUDA indisponível — este gate exige a GPU.")
        return 1

    print(f"[1/4] Carregando {MODEL_NAME} em 4-bit...")
    try:
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name=MODEL_NAME,
            max_seq_length=MAX_SEQ_LEN,
            load_in_4bit=True,
            dtype=None,  # auto
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[FALHA] carregamento 4-bit: {exc}")
        print("        Provável kernel sm_120 ausente em bitsandbytes/unsloth.")
        return 1

    print("[2/4] Anexando adaptadores LoRA (QLoRA)...")
    model = FastLanguageModel.get_peft_model(
        model,
        r=16,
        lora_alpha=16,
        lora_dropout=0.0,
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        use_gradient_checkpointing="unsloth",  # economiza VRAM (essencial p/ 7B)
        random_state=42,
    )

    print("[3/4] Preparando dataset dummy e trainer...")
    from datasets import Dataset

    ds = Dataset.from_dict({"text": DUMMY_TEXTS})

    try:
        from trl import SFTConfig, SFTTrainer

        # TRL >= 0.12: dataset_text_field e hiperparâmetros vão no SFTConfig.
        cfg = SFTConfig(
            output_dir=str(OUT_DIR),
            per_device_train_batch_size=2,
            gradient_accumulation_steps=1,
            max_steps=MAX_STEPS,
            learning_rate=2e-4,
            logging_steps=5,
            optim="paged_adamw_8bit",  # otimizador paginado (8-bit) p/ caber na VRAM
            seed=42,
            dataset_text_field="text",
            max_seq_length=MAX_SEQ_LEN,
            report_to="none",
        )
        trainer = SFTTrainer(model=model, train_dataset=ds, args=cfg)
    except TypeError:
        # Fallback p/ TRL mais antigo (args em TrainingArguments + kwargs no trainer).
        from transformers import TrainingArguments
        from trl import SFTTrainer

        args = TrainingArguments(
            output_dir=str(OUT_DIR),
            per_device_train_batch_size=2,
            gradient_accumulation_steps=1,
            max_steps=MAX_STEPS,
            learning_rate=2e-4,
            logging_steps=5,
            optim="paged_adamw_8bit",
            seed=42,
            report_to="none",
        )
        trainer = SFTTrainer(
            model=model,
            train_dataset=ds,
            dataset_text_field="text",
            max_seq_length=MAX_SEQ_LEN,
            args=args,
        )

    print(f"[4/4] Treinando {MAX_STEPS} passos (gate Blackwell)...")
    try:
        trainer.train()
    except torch.cuda.OutOfMemoryError:
        print("[FALHA] OOM no treino-fumaça. Reduza batch/seq_len ou ative mais")
        print("        gradient checkpointing. 3B deveria caber folgado em 16 GB.")
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"[FALHA] erro no treino: {exc}")
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(OUT_DIR))
    tokenizer.save_pretrained(str(OUT_DIR))
    print(f"\n[OK] Gate Blackwell PASSOU. Adapter salvo em {OUT_DIR}/")
    print("     Pode prosseguir para F1 (baselines) e F2 (dados).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
