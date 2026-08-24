#!/usr/bin/env python3
"""Inferência local do adapter único Qwen3-VL para SEO ou OCR."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.finetune_qlora import OUT_DIR  # noqa: E402


def build_messages(task: str, source: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    if task == "seo":
        if not source or not source.get("article") or not source.get("primary_keyword"):
            raise ValueError("SEO exige article e primary_keyword")
        prompt = (
            "<TASK_SEO>\nRevise o artigo para escrita natural e SEO, preserve fatos e "
            "responda somente com JSON no schema solicitado.\nEntrada:\n"
            + json.dumps(source, ensure_ascii=False)
        )
        content = [{"type": "text", "text": prompt}]
    elif task == "ocr":
        prompt = (
            "<TASK_OCR>\nTranscreva todo o texto visível e extraia os campos. "
            "Responda somente com JSON; não invente dados ausentes."
        )
        content = [{"type": "image"}, {"type": "text", "text": prompt}]
    else:
        raise ValueError("task deve ser seo ou ocr")
    return [{"role": "user", "content": content}]


def document_pages(path: str | Path, *, dpi: int = 150, max_pages: int = 20) -> list[Any]:
    """Abre imagem ou renderiza PDF em PIL, limitado no trust boundary."""
    from PIL import Image

    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    if path.suffix.lower() != ".pdf":
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
            raise ValueError(f"formato não suportado: {path.suffix}")
        with Image.open(path) as image:
            return [image.convert("RGB")]

    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    if len(pdf) > max_pages:
        raise ValueError(f"PDF possui {len(pdf)} páginas; limite configurado: {max_pages}")
    scale = dpi / 72
    return [pdf[index].render(scale=scale).to_pil().convert("RGB") for index in range(len(pdf))]


def parse_json_output(text: str) -> dict[str, Any]:
    value = (text or "").strip()
    if value.startswith("```"):
        value = value.split("\n", 1)[-1]
        value = value.rsplit("```", 1)[0].strip()
    start, end = value.find("{"), value.rfind("}")
    if start < 0 or end < start:
        raise ValueError("modelo não retornou objeto JSON")
    parsed = json.loads(value[start:end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("saída JSON não é objeto")
    return parsed


def _generate(
    model: Any,
    processor: Any,
    messages: list[dict[str, Any]],
    image: Any = None,
    max_new_tokens: int = 3072,
) -> str:
    import torch

    prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    kwargs: dict[str, Any] = {
        "text": [prompt],
        "padding": True,
        "add_special_tokens": False,
        "return_tensors": "pt",
    }
    if image is not None:
        kwargs["images"] = [image]
    inputs = processor(**kwargs).to("cuda")
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            use_cache=True,
        )
    completion = generated[:, inputs["input_ids"].shape[1]:]
    return processor.batch_decode(completion, skip_special_tokens=True)[0]


def generate_validated(
    model: Any,
    processor: Any,
    task: str,
    *,
    source: Mapping[str, Any] | None = None,
    image: Any = None,
    max_new_tokens: int = 3072,
    raw_output: str | Path | None = None,
) -> dict[str, Any]:
    """Gera, valida contra schema e faz uma única tentativa de correção."""
    from jsonschema import Draft202012Validator

    schema_name = "seo_article" if task == "seo" else "ocr_record"
    schema = json.loads((_ROOT / "schemas" / f"{schema_name}.schema.json").read_text())
    messages = build_messages(task, source)
    raw_path = Path(raw_output) if raw_output else None
    last_error = ""
    for attempt in range(2):
        raw = _generate(model, processor, messages, image, max_new_tokens)
        if raw_path:
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            with raw_path.open("a", encoding="utf-8") as handle:
                handle.write(f"--- attempt {attempt + 1} ---\n{raw}\n")
        try:
            parsed = parse_json_output(raw)
            errors = list(Draft202012Validator(schema).iter_errors(parsed))
            if not errors:
                return parsed
            last_error = errors[0].message
        except Exception as exc:
            last_error = str(exc)
        if attempt == 0:
            messages.extend([
                {"role": "assistant", "content": [{"type": "text", "text": raw}]},
                {"role": "user", "content": [{"type": "text", "text": (
                    f"Corrija a saída. Erro: {last_error}. Responda somente com JSON válido."
                )}]},
            ])
    raise ValueError(f"saída inválida após uma correção: {last_error}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", required=True, choices=["seo", "ocr"])
    parser.add_argument("--adapter", default=OUT_DIR)
    parser.add_argument("--input", help="SEO: JSON com artigo/brief; OCR: imagem/PDF")
    parser.add_argument("--output", help="arquivo JSON para salvar a resposta validada")
    parser.add_argument("--raw-output", help="arquivo para diagnosticar respostas não validadas")
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--max-pages", type=int, default=20)
    parser.add_argument("--max-new-tokens", type=int, default=3072)
    args = parser.parse_args(argv)
    if not args.input:
        parser.error("--input é obrigatório")

    try:
        from unsloth import FastVisionModel

        model, processor = FastVisionModel.from_pretrained(
            model_name=args.adapter,
            load_in_4bit=True,
        )
        FastVisionModel.for_inference(model)
        if args.task == "seo":
            source = json.loads(Path(args.input).read_text(encoding="utf-8"))
            result: Any = generate_validated(
                model, processor, "seo", source=source,
                max_new_tokens=args.max_new_tokens, raw_output=args.raw_output,
            )
        else:
            result = [
                generate_validated(
                    model, processor, "ocr", image=page,
                    max_new_tokens=args.max_new_tokens, raw_output=args.raw_output,
                )
                for page in document_pages(args.input, dpi=args.dpi, max_pages=args.max_pages)
            ]
            if len(result) == 1:
                result = result[0]
        rendered = json.dumps(result, ensure_ascii=False, indent=2)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        return 0
    except Exception as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
