#!/usr/bin/env python3
"""F2.B1 — OCR local (soberania de dados): imagem → texto bruto.

Roda no perímetro (o dado não sai da máquina), gerando o texto que alimenta a
Tarefa B. A **engine é fixada** para todos os braços (variável controlada): o
que varia entre A/B/C/D é só o modelo de linguagem, nunca o OCR. Default:
Tesseract (baseline reprodutível); PaddleOCR/docTR opcional p/ layout difícil.

A engine externa (binário Tesseract / pesos PaddleOCR) é dependência de SO; a
lógica de despacho e cache é testável sem ela (ver `tests/test_ocr_local.py`).

Uso:
    python src/ocr_local.py data/ocr/images/recibo01.png
    OCR_ENGINE=paddle python src/ocr_local.py img.png
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

TESSERACT = "tesseract"
PADDLE = "paddle"
DEFAULT_LANG = "por"


def engine_name() -> str:
    """Engine fixada para a coleta (env `OCR_ENGINE`, default tesseract)."""
    return os.getenv("OCR_ENGINE", TESSERACT).lower()


def _ocr_tesseract(image_path: str, lang: str) -> str:
    import pytesseract
    from PIL import Image

    return pytesseract.image_to_string(Image.open(image_path), lang=lang)


_PADDLE_OCR = None


def _ocr_paddle(image_path: str, lang: str) -> str:
    global _PADDLE_OCR
    from paddleocr import PaddleOCR

    if _PADDLE_OCR is None:  # carga única (modelo é pesado)
        _PADDLE_OCR = PaddleOCR(use_angle_cls=True, lang="pt", show_log=False)
    result = _PADDLE_OCR.ocr(image_path, cls=True)
    lines = []
    for page in result or []:
        for line in page or []:
            # cada linha: [bbox, (texto, confiança)]
            if len(line) >= 2 and line[1]:
                lines.append(line[1][0])
    return "\n".join(lines)


def extract_text(
    image_path: str | Path,
    *,
    engine: str | None = None,
    lang: str = DEFAULT_LANG,
) -> str:
    """Extrai texto bruto de uma imagem com a engine fixada. Texto normalizado.

    Levanta `FileNotFoundError` se a imagem não existe e `ValueError` p/ engine
    desconhecida — falhas explícitas para não contaminar a Tarefa B em silêncio.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"imagem não encontrada: {path}")

    eng = (engine or engine_name()).lower()
    if eng == TESSERACT:
        raw = _ocr_tesseract(str(path), lang)
    elif eng == PADDLE:
        raw = _ocr_paddle(str(path), lang)
    else:
        raise ValueError(f"engine de OCR desconhecida: {eng!r} (use tesseract|paddle)")

    return normalize_text(raw)


def normalize_text(text: str) -> str:
    """Limpeza mínima e determinística: remove linhas vazias e espaços nas pontas."""
    lines = [ln.strip() for ln in (text or "").splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="OCR local (Tarefa B).")
    p.add_argument("image", help="caminho da imagem")
    p.add_argument("--engine", choices=[TESSERACT, PADDLE], help="sobrepõe OCR_ENGINE")
    p.add_argument("--lang", default=DEFAULT_LANG)
    args = p.parse_args(argv)
    try:
        print(extract_text(args.image, engine=args.engine, lang=args.lang))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"[FALHA] {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
