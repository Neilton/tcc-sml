#!/usr/bin/env python3
"""F3.1 — Fine-tuning QLoRA do SLM (braços C e E).

Especializa o Qwen3-4B-Instruct-2507 (C) e o Qwen3.5-9B (E) nos dados
destilados/anotados da F2, com QLoRA 4-bit via Unsloth — a mesma trilha já
validada no gate (F0.5), agora sobre dados reais. A formatação dos exemplos
(prompt→resposta no schema) é pura e testável; o laço de treino exige GPU e
espelha `scripts/smoke_qlora.py`.

Uso:
    python src/finetune_qlora.py --task seo --data data/seo/train/seo.json
    python src/finetune_qlora.py --task ocr --scale   # Qwen3.5-9B (braço E)

Saída: adapter em adapters/<task>-<4b|9b>/.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

MODEL_4B = "unsloth/Qwen3-4B-Instruct-2507"   # principal (braço C)
MODEL_9B = "unsloth/Qwen3.5-9B"               # escala (braço E)
MAX_SEQ_LEN = 2048


def format_seo_example(article: dict[str, Any]) -> str:
    """Exemplo SFT da Tarefa A: instrução do tema → JSON do artigo no schema."""
    topic = article.get("topic", "")
    target = {k: v for k, v in article.items() if k != "topic"}
    instruction = f"Gere um artigo SEO em JSON sobre: {topic}."
    return (
        f"<|im_start|>user\n{instruction}<|im_end|>\n"
        f"<|im_start|>assistant\n{json.dumps(target, ensure_ascii=False)}<|im_end|>"
    )


def format_ocr_example(record: dict[str, Any]) -> str:
    """Exemplo SFT da Tarefa B: texto bruto de OCR → JSON estruturado no schema."""
    raw = record.get("raw_text", "")
    target = {k: v for k, v in record.items() if k != "raw_text"}
    instruction = f"Estruture este texto de OCR em JSON:\n{raw}"
    return (
        f"<|im_start|>user\n{instruction}<|im_end|>\n"
        f"<|im_start|>assistant\n{json.dumps(target, ensure_ascii=False)}<|im_end|>"
    )


def build_dataset(items: Sequence[dict[str, Any]], task: str) -> list[str]:
    """Converte registros da F2 em textos de treino, conforme a tarefa."""
    if task == "seo":
        return [format_seo_example(a) for a in items]
    if task == "ocr":
        return [format_ocr_example(r) for r in items]
    raise ValueError(f"tarefa desconhecida: {task!r} (use seo|ocr)")


def load_items(data_path: str | Path) -> list[dict[str, Any]]:
    """Carrega JSON (lista) ou JSONL de exemplos."""
    path = Path(data_path)
    text = path.read_text()
    if path.suffix == ".jsonl":
        return [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    return json.loads(text)


def train_qlora(
    texts: Sequence[str],
    *,
    model_name: str = MODEL_4B,
    out_dir: str = "adapters/seo-4b",
    max_steps: int = 0,
    epochs: int = 3,
    batch_size: int = 2,
    lr: float = 2e-4,
) -> int:
    """Treina QLoRA 4-bit sobre `texts`. Exige GPU (kernel sm_120). Retorna 0/1.

    `max_steps>0` sobrepõe `epochs` (útil p/ debug). Hiperparâmetros conservadores
    para caber em 16 GB (grad checkpointing 'unsloth', optim paginado 8-bit).
    """
    try:
        import torch
        from unsloth import FastLanguageModel
    except Exception as exc:  # noqa: BLE001
        print(f"[FALHA] import torch/unsloth: {exc}")
        return 1
    if not torch.cuda.is_available():
        print("[FALHA] CUDA indisponível — fine-tuning exige a GPU.")
        return 1
    if not texts:
        print("[FALHA] dataset vazio.")
        return 1

    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name, max_seq_length=MAX_SEQ_LEN, load_in_4bit=True, dtype=None,
    )
    model = FastLanguageModel.get_peft_model(
        model, r=16, lora_alpha=16, lora_dropout=0.0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth", random_state=42,
    )
    ds = Dataset.from_dict({"text": list(texts)})
    cfg = SFTConfig(
        output_dir=out_dir, per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=4,
        num_train_epochs=epochs if max_steps <= 0 else 1,
        max_steps=max_steps if max_steps > 0 else -1,
        learning_rate=lr, logging_steps=10, optim="paged_adamw_8bit", seed=42,
        dataset_text_field="text", max_seq_length=MAX_SEQ_LEN, report_to="none",
    )
    SFTTrainer(model=model, train_dataset=ds, args=cfg).train()
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)
    print(f"[OK] adapter salvo em {out_dir}/")
    return 0


def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Fine-tuning QLoRA (F3).")
    p.add_argument("--task", choices=["seo", "ocr"], required=True)
    p.add_argument("--data", required=True, help="JSON/JSONL de treino (F2)")
    p.add_argument("--scale", action="store_true", help="usa 7B (braço E)")
    p.add_argument("--max-steps", type=int, default=0)
    p.add_argument("--epochs", type=int, default=3)
    args = p.parse_args(argv)

    items = load_items(args.data)
    texts = build_dataset(items, args.task)
    model_name = MODEL_9B if args.scale else MODEL_4B
    tag = "9b" if args.scale else "4b"
    return train_qlora(
        texts, model_name=model_name, out_dir=f"adapters/{args.task}-{tag}",
        max_steps=args.max_steps, epochs=args.epochs,
    )


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
