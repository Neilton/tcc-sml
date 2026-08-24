#!/usr/bin/env python3
"""QLoRA multitarefa do Qwen3-VL 4B para revisão SEO e OCR visual."""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from itertools import cycle, islice
from pathlib import Path
from typing import Any, Mapping, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

_LOCAL_CUDA = _ROOT / ".cuda"
if not os.getenv("CUDA_HOME") and (_LOCAL_CUDA / "bin" / "nvcc").is_file():
    os.environ["CUDA_HOME"] = str(_LOCAL_CUDA)
    os.environ["CUDACXX"] = str(_LOCAL_CUDA / "bin" / "nvcc")
    os.environ["PATH"] = f"{_LOCAL_CUDA / 'bin'}:{os.environ.get('PATH', '')}"

MODEL_NAME = os.getenv(
    "TRAIN_MODEL",
    "unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit",
)
OUT_DIR = "adapters/qwen3-vl-tcc-4b"
MAX_SEQ_LEN = 4096
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
CORD_TASK = "cord_total_items"
CORD_PROMPT_PATH = _ROOT / "ocr-routing-poc" / "cord_pilot" / "prompts" / "extract_total_items_v1.txt"


def load_items(data_path: str | Path) -> list[dict[str, Any]]:
    """Carrega uma lista JSON ou registros JSONL."""
    path = Path(data_path)
    if not path.is_file():
        raise FileNotFoundError(f"dataset não encontrado: {path}")
    text = path.read_text(encoding="utf-8")
    data: Any
    if path.suffix.lower() == ".jsonl":
        data = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        data = json.loads(text)
        if isinstance(data, Mapping) and "items" in data:
            data = data["items"]
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError(f"{path}: esperado array JSON ou JSONL de objetos")
    return data


def _mapping(item: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = item.get(key)
    if not isinstance(value, Mapping):
        raise ValueError(f"campo {key!r} deve ser um objeto")
    return value


def _target(item: Mapping[str, Any]) -> Mapping[str, Any]:
    value = item.get("output", item.get("target"))
    if not isinstance(value, Mapping):
        raise ValueError("campo 'output' deve conter o JSON gold")
    return value


def _validate_target(task: str, target: Mapping[str, Any]) -> None:
    from jsonschema import Draft202012Validator

    if task == "seo":
        schema_path = _ROOT / "schemas" / "seo_article.schema.json"
    elif task == "ocr":
        schema_path = _ROOT / "schemas" / "ocr_record.schema.json"
    elif task == CORD_TASK:
        schema_path = _ROOT / "ocr-routing-poc" / "cord_pilot" / "schemas" / "pilot_prediction.schema.json"
    else:
        raise ValueError(f"tarefa desconhecida: {task!r}")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(target))
    if errors:
        first = errors[0]
        location = "/".join(map(str, first.path)) or "<raiz>"
        raise ValueError(f"gold {task} inválido em {location}: {first.message}")


def format_seo_example(item: Mapping[str, Any]) -> dict[str, Any]:
    """Converte artigo original + brief + artigo otimizado em conversa SFT."""
    source = _mapping(item, "input")
    article = source.get("article")
    keyword = source.get("primary_keyword")
    if not isinstance(article, str) or not article.strip():
        raise ValueError("SEO exige input.article não vazio")
    if not isinstance(keyword, str) or not keyword.strip():
        raise ValueError("SEO exige input.primary_keyword não vazio")
    target = _target(item)
    prompt = (
        "<TASK_SEO>\n"
        "Revise o artigo existente para melhorar escrita, naturalidade e SEO. "
        "Preserve fatos; não invente fontes. Responda somente com JSON no schema SEO.\n"
        f"Entrada:\n{json.dumps(source, ensure_ascii=False)}"
    )
    return {
        "task": "seo",
        "messages": [
            {"role": "user", "content": [{"type": "text", "text": prompt}]},
            {
                "role": "assistant",
                "content": [{"type": "text", "text": json.dumps(target, ensure_ascii=False)}],
            },
        ],
    }


def format_ocr_example(
    item: Mapping[str, Any],
    *,
    base_dir: str | Path = ".",
) -> dict[str, Any]:
    """Converte imagem + transcrição/campos gold em conversa SFT visual."""
    source = item.get("input", item)
    if not isinstance(source, Mapping):
        raise ValueError("OCR exige objeto input")
    raw_path = source.get("image")
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError("OCR exige input.image")
    image_path = Path(raw_path).expanduser()
    if not image_path.is_absolute():
        image_path = (Path(base_dir) / image_path).resolve()
    if image_path.suffix.lower() == ".pdf":
        raise ValueError("converta cada página PDF em imagem antes do treino")
    if image_path.suffix.lower() not in IMAGE_SUFFIXES:
        raise ValueError(f"formato de imagem não suportado: {image_path.suffix}")
    if not image_path.is_file():
        raise FileNotFoundError(f"imagem OCR não encontrada: {image_path}")

    target = _target(item)
    prompt = (
        "<TASK_OCR>\n"
        "Transcreva todo o texto visível e extraia os campos do documento. "
        "Responda somente com JSON no schema OCR. Não complete dados ausentes."
    )
    return {
        "task": "ocr",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": str(image_path)},
                    {"type": "text", "text": prompt},
                ],
            },
            {
                "role": "assistant",
                "content": [{"type": "text", "text": json.dumps(target, ensure_ascii=False)}],
            },
        ],
    }


def format_cord_example(
    item: Mapping[str, Any],
    *,
    base_dir: str | Path = ".",
) -> dict[str, Any]:
    """Converte uma imagem CORD para o contrato total+items/menu do piloto."""
    source = item.get("input", item)
    if not isinstance(source, Mapping):
        raise ValueError("CORD exige objeto input")
    raw_path = source.get("image")
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError("CORD exige input.image")
    image_path = Path(raw_path).expanduser()
    if not image_path.is_absolute():
        image_path = (Path(base_dir) / image_path).resolve()
    if image_path.suffix.lower() not in IMAGE_SUFFIXES:
        raise ValueError(f"formato de imagem não suportado: {image_path.suffix}")
    if not image_path.is_file():
        raise FileNotFoundError(f"imagem CORD não encontrada: {image_path}")
    target = _target(item)
    prompt = (
        CORD_PROMPT_PATH.read_text(encoding="utf-8").strip()
        if CORD_PROMPT_PATH.is_file()
        else "Extraia o total e os itens primários e responda somente com JSON no schema CORD."
    )
    return {
        "task": CORD_TASK,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": str(image_path)},
                    {"type": "text", "text": prompt},
                ],
            },
            {
                "role": "assistant",
                "content": [{"type": "text", "text": json.dumps(target, ensure_ascii=False)}],
            },
        ],
    }


def build_dataset(
    items: Sequence[Mapping[str, Any]],
    task: str,
    *,
    base_dir: str | Path = ".",
    validate: bool = False,
) -> list[dict[str, Any]]:
    """Formata uma tarefa; valida gold quando solicitado."""
    if task not in {"seo", "ocr", CORD_TASK}:
        raise ValueError(f"tarefa desconhecida: {task!r} (use seo|ocr|{CORD_TASK})")
    examples = []
    for index, item in enumerate(items):
        try:
            target = _target(item)
            if validate:
                _validate_target(task, target)
            examples.append(
                format_seo_example(item)
                if task == "seo"
                else format_ocr_example(item, base_dir=base_dir)
                if task == "ocr"
                else format_cord_example(item, base_dir=base_dir)
            )
        except Exception as exc:
            raise ValueError(f"{task}[{index}]: {exc}") from exc
    return examples


def load_training_examples(
    seo_data: str | Path,
    ocr_data: str | Path,
    *,
    balance: bool = True,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Carrega, valida e combina SEO/OCR; por padrão mantém proporção 1:1."""
    seo_path, ocr_path = Path(seo_data), Path(ocr_data)
    seo = build_dataset(load_items(seo_path), "seo", base_dir=seo_path.parent, validate=True)
    ocr = build_dataset(load_items(ocr_path), "ocr", base_dir=ocr_path.parent, validate=True)
    if not seo or not ocr:
        raise ValueError("o treino multitarefa exige ao menos um exemplo SEO e um OCR")

    if balance:
        size = max(len(seo), len(ocr))
        seo = list(islice(cycle(seo), size))
        ocr = list(islice(cycle(ocr), size))

    examples = seo + ocr
    random.Random(seed).shuffle(examples)
    return examples


def load_cord_training_examples(data_path: str | Path) -> list[dict[str, Any]]:
    """Carrega exclusivamente o dataset CORD dedicado, sem misturar SEO/OCR legado."""
    path = Path(data_path)
    return build_dataset(
        load_items(path), CORD_TASK, base_dir=path.parent, validate=True
    )


def validation_settings(*, early_stopping_patience: int) -> dict[str, Any]:
    """Configura avaliação por época e restaura o checkpoint de menor eval_loss."""
    if early_stopping_patience < 1:
        raise ValueError("early_stopping_patience deve ser >= 1")
    return {
        "eval_strategy": "epoch",
        "save_strategy": "epoch",
        "load_best_model_at_end": True,
        "metric_for_best_model": "eval_loss",
        "greater_is_better": False,
        "save_total_limit": 1,
    }


def train_qlora(
    examples: Sequence[Mapping[str, Any]],
    *,
    eval_examples: Sequence[Mapping[str, Any]] = (),
    model_name: str = MODEL_NAME,
    out_dir: str = OUT_DIR,
    max_steps: int = 0,
    epochs: float = 3,
    early_stopping_patience: int = 2,
    batch_size: int = 1,
    gradient_accumulation: int = 8,
    lr: float = 2e-4,
    max_seq_len: int = MAX_SEQ_LEN,
    image_size: int = 448,
    use_dora: bool = False,
    tasks: Sequence[str] = ("seo", "ocr"),
) -> int:
    """Treina um único adapter QLoRA visual + textual."""
    if not examples:
        print("[FALHA] dataset vazio.", file=sys.stderr)
        return 1

    try:
        import torch
        from unsloth import FastVisionModel
        from unsloth.trainer import UnslothVisionDataCollator
        from datasets import Dataset
        from transformers import EarlyStoppingCallback
        from trl import SFTConfig, SFTTrainer
    except Exception as exc:
        print(f"[FALHA] import do stack de treino: {exc}", file=sys.stderr)
        return 1
    if not torch.cuda.is_available():
        print("[FALHA] CUDA indisponível.", file=sys.stderr)
        return 1

    print(f"[1/4] Carregando {model_name} em 4-bit...")
    try:
        model, processor = FastVisionModel.from_pretrained(
            model_name=model_name,
            load_in_4bit=True,
            use_gradient_checkpointing="unsloth",
        )
        model = FastVisionModel.get_peft_model(
            model,
            finetune_vision_layers=True,
            finetune_language_layers=True,
            finetune_attention_modules=True,
            finetune_mlp_modules=True,
            r=16,
            lora_alpha=16,
            lora_dropout=0.0,
            bias="none",
            random_state=42,
            use_rslora=False,
            use_dora=use_dora,
            loftq_config=None,
        )
        FastVisionModel.for_training(model)
    except Exception as exc:
        print(f"[FALHA] carregamento/LoRA: {exc}", file=sys.stderr)
        return 1

    print(
        f"[2/4] Preparando {len(examples)} exemplos de treino"
        f" + {len(eval_examples)} de validação..."
    )
    dataset = Dataset.from_list(list(examples))
    eval_dataset = Dataset.from_list(list(eval_examples)) if eval_examples else None
    use_bf16 = bool(torch.cuda.is_bf16_supported())
    validation = (
        validation_settings(early_stopping_patience=early_stopping_patience)
        if eval_dataset is not None
        else {"eval_strategy": "no", "save_strategy": "no"}
    )
    args = SFTConfig(
        output_dir=out_dir,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=gradient_accumulation,
        num_train_epochs=epochs if max_steps <= 0 else 1,
        max_steps=max_steps if max_steps > 0 else -1,
        learning_rate=lr,
        warmup_ratio=0.03,
        logging_steps=1 if max_steps > 0 else 10,
        optim="adamw_8bit",
        weight_decay=0.001,
        lr_scheduler_type="linear",
        seed=42,
        bf16=use_bf16,
        fp16=not use_bf16,
        remove_unused_columns=False,
        dataset_text_field="",
        dataset_kwargs={"skip_prepare_dataset": True},
        eos_token=processor.tokenizer.eos_token,
        max_length=max_seq_len,
        report_to="none",
        **validation,
    )
    trainer = SFTTrainer(
        model=model,
        processing_class=processor,
        data_collator=UnslothVisionDataCollator(
            model,
            processor,
            max_seq_length=max_seq_len,
            resize=image_size,
        ),
        train_dataset=dataset,
        eval_dataset=eval_dataset,
        callbacks=(
            [EarlyStoppingCallback(early_stopping_patience=early_stopping_patience)]
            if eval_dataset is not None
            else None
        ),
        args=args,
    )

    print("[3/4] Treinando...")
    try:
        result = trainer.train()
    except torch.cuda.OutOfMemoryError:
        print(
            "[FALHA] CUDA OOM. Reduza --max-seq-length/--image-size ou aumente "
            "--gradient-accumulation.",
            file=sys.stderr,
        )
        return 1
    except Exception as exc:
        print(f"[FALHA] treino: {exc}", file=sys.stderr)
        return 1

    print(f"[4/4] Salvando adapter em {out_dir}/...")
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(output)
    processor.save_pretrained(output)
    (output / "training_manifest.json").write_text(
        json.dumps(
            {
                "base_model": model_name,
                "examples": len(examples),
                "eval_examples": len(eval_examples),
                "epochs": epochs,
                "trained_epochs": getattr(trainer.state, "epoch", None),
                "best_eval_loss": getattr(trainer.state, "best_metric", None),
                "best_checkpoint": getattr(trainer.state, "best_model_checkpoint", None),
                "early_stopping_patience": early_stopping_patience,
                "max_steps": max_steps,
                "train_loss": getattr(result, "training_loss", None),
                "max_seq_length": max_seq_len,
                "image_size": image_size,
                "use_dora": use_dora,
                "tasks": list(tasks),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[OK] adapter multitarefa salvo em {out_dir}/")
    return 0


def _main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="QLoRA conjunto SEO + OCR no Qwen3-VL 4B")
    parser.add_argument("--seo-data", default="data/seo/train/seo.jsonl")
    parser.add_argument("--ocr-data", default="data/ocr/train/ocr.jsonl")
    parser.add_argument("--seo-val-data", default="data/seo/val/seo.jsonl")
    parser.add_argument("--ocr-val-data", default="data/ocr/val/ocr.jsonl")
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--output", default=OUT_DIR)
    parser.add_argument("--epochs", type=float, default=3)
    parser.add_argument("--early-stopping-patience", type=int, default=2)
    parser.add_argument("--max-steps", type=int, default=0)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation", type=int, default=8)
    parser.add_argument("--max-seq-length", type=int, default=MAX_SEQ_LEN)
    parser.add_argument("--image-size", type=int, default=448)
    parser.add_argument("--lr", type=float)
    parser.add_argument("--cord-train-data", type=Path)
    parser.add_argument("--cord-val-data", type=Path)
    parser.add_argument("--no-balance", action="store_true")
    parser.add_argument(
        "--use-dora",
        action="store_true",
        help="usa DoRA no adapter PEFT em vez de LoRA; experimento separado",
    )
    parser.add_argument(
        "--no-validation",
        action="store_true",
        help="treina sem conjunto de avaliação; útil quando todo o split elegível vai para treino",
    )
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(argv)
    if args.early_stopping_patience < 1:
        parser.error("--early-stopping-patience deve ser >= 1")
    if args.batch_size < 1 or args.gradient_accumulation < 1:
        parser.error("--batch-size e --gradient-accumulation devem ser >= 1")

    cord_mode = args.cord_train_data is not None or args.cord_val_data is not None
    if cord_mode and args.cord_train_data is None:
        parser.error("--cord-train-data é obrigatório no modo CORD")
    if cord_mode and args.cord_val_data is None and not args.no_validation:
        parser.error("--cord-train-data e --cord-val-data devem ser usados juntos")
    try:
        if cord_mode:
            examples = load_cord_training_examples(args.cord_train_data)
            eval_examples = (
                []
                if args.no_validation
                else load_cord_training_examples(args.cord_val_data)
            )
        else:
            examples = load_training_examples(
                args.seo_data,
                args.ocr_data,
                balance=not args.no_balance,
            )
            eval_examples = (
                []
                if args.no_validation
                else load_training_examples(
                    args.seo_val_data,
                    args.ocr_val_data,
                    balance=False,
                )
            )
    except Exception as exc:
        print(f"[FALHA] dados de treino: {exc}", file=sys.stderr)
        return 1

    if cord_mode:
        tasks = (CORD_TASK,)
        print(f"[OK] dataset CORD válido: treino={len(examples)}; validação={len(eval_examples)}")
    else:
        tasks = ("seo", "ocr")
        seo_count = sum(example["task"] == "seo" for example in examples)
        ocr_count = sum(example["task"] == "ocr" for example in examples)
        seo_val_count = sum(example["task"] == "seo" for example in eval_examples)
        ocr_val_count = sum(example["task"] == "ocr" for example in eval_examples)
        print(
            f"[OK] dataset válido: treino={seo_count} SEO + {ocr_count} OCR; "
            f"validação={seo_val_count} SEO + {ocr_val_count} OCR"
        )
    if args.max_steps <= 0:
        effective_batch = args.batch_size * args.gradient_accumulation
        steps_per_epoch = math.ceil(len(examples) / effective_batch)
        planned_steps = math.ceil(args.epochs * steps_per_epoch)
        print(
            f"[OK] plano: lote efetivo={effective_batch}; ~{steps_per_epoch} passo/época; "
            f"teto={args.epochs:g} épocas (~{planned_steps} passos)"
        )
    if args.validate_only:
        return 0
    learning_rate = args.lr if args.lr is not None else (2e-6 if cord_mode else 2e-4)
    if learning_rate <= 0:
        parser.error("--lr deve ser positivo")
    return train_qlora(
        examples,
        eval_examples=eval_examples,
        model_name=args.model,
        out_dir=args.output,
        max_steps=args.max_steps,
        epochs=args.epochs,
        early_stopping_patience=args.early_stopping_patience,
        batch_size=args.batch_size,
        gradient_accumulation=args.gradient_accumulation,
        lr=learning_rate,
        max_seq_len=args.max_seq_length,
        image_size=args.image_size,
        use_dora=args.use_dora,
        tasks=tasks,
    )


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
