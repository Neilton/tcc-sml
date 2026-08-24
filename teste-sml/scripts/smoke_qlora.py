#!/usr/bin/env python3
"""Treino-fumaça multimodal Qwen3-VL na RTX 5060 Ti."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src import finetune_qlora as FT  # noqa: E402


def _seo_item() -> dict:
    return {
        "input": {
            "article": "Este é um artigo curto sobre café especial.",
            "primary_keyword": "café especial",
            "secondary_keywords": ["grãos de café"],
            "search_intent": "informacional",
        },
        "output": {
            "title": "Café Especial: Guia Prático para Escolher Bons Grãos",
            "keywords": ["café especial", "grãos de café"],
            "meta_description": (
                "Aprenda como escolher café especial, avaliar bons grãos e preparar "
                "uma bebida equilibrada em casa com técnicas simples."
            ),
            "key_takeaways": ["Origem importa", "Torra muda o sabor", "Moagem deve ser fresca", "Água afeta a bebida"],
            "headings": [
                {"level": 1, "text": "Café especial"},
                {"level": 2, "text": "Como escolher"},
            ],
            "body": "Café especial combina origem conhecida, torra adequada e preparo cuidadoso.",
            "tables": [
                {"caption": "Torra", "source": "autoria própria", "rows": [["clara", "frutada"]]},
                {"caption": "Moagem", "source": "autoria própria", "rows": [["média", "coado"]]},
            ],
            "faq": [
                {"question": f"Pergunta {i}", "answer": f"Resposta {i}"}
                for i in range(1, 7)
            ],
            "jsonld": [{"@type": "Article"}, {"@type": "FAQPage"}],
        },
    }


def _ocr_item(image: Path) -> dict:
    return {
        "input": {"image": str(image)},
        "output": {
            "transcription": "PADARIA SOL\n12/03/2026\nTOTAL R$ 24,90",
            "doc_type": "receipt",
            "merchant": "PADARIA SOL",
            "date": "2026-03-12",
            "currency": "BRL",
            "total": 24.9,
            "items": [],
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=FT.MODEL_NAME)
    parser.add_argument("--max-steps", type=int, default=2)
    parser.add_argument("--output", default="adapters/smoke-qwen3-vl")
    args = parser.parse_args(argv)

    from PIL import Image, ImageDraw

    with tempfile.TemporaryDirectory() as tmp:
        image_path = Path(tmp) / "receipt.png"
        image = Image.new("RGB", (640, 360), "white")
        ImageDraw.Draw(image).multiline_text(
            (40, 60),
            "PADARIA SOL\n12/03/2026\nTOTAL R$ 24,90",
            fill="black",
            spacing=20,
        )
        image.save(image_path)
        examples = [
            FT.format_ocr_example(_ocr_item(image_path)),
            FT.format_seo_example(_seo_item()),
        ] * 2
        return FT.train_qlora(
            examples,
            eval_examples=examples[:2],
            model_name=args.model,
            out_dir=args.output,
            max_steps=args.max_steps,
            batch_size=1,
            gradient_accumulation=1,
            max_seq_len=2048,
            image_size=448,
        )


if __name__ == "__main__":
    raise SystemExit(main())
