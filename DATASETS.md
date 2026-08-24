# Artefatos pesados não versionados

Este repositório contém apenas código, configurações, documentos e resultados (`runs/`).
Pesos de modelo, datasets brutos, adapters LoRA e as imagens dos pilotos ficam fora do git
(~52 GB no total). Abaixo, onde obter cada um.

Fonte de verdade das versões exatas usadas: `teste-sml/data/raw/MANIFEST.json`
(traz `repo_id`, `revision` fixado, licença, tamanho e contagem de registros de cada dataset).

## Datasets

| Caminho local | Origem | Licença |
|---|---|---|
| `teste-sml/data/raw/sroie` | https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE | CC-BY-4.0 |
| `teste-sml/data/raw/invoices_receipts_pt` | https://huggingface.co/datasets/Francisco-Cruz/InvoicesReceiptsPT | Apache-2.0 |
| `teste-sml/data/raw/clinocr_bench` | ver `MANIFEST.json` | ver `MANIFEST.json` |
| `teste-sml/data/raw/ocr`, `.../seo` | ver `MANIFEST.json` | ver `MANIFEST.json` |
| CORD-v1 (imagens dos pilotos) | https://huggingface.co/datasets/naver-clova-ix/cord-v1 | ver dataset card |

```bash
huggingface-cli download jsdnrs/ICDAR2019-SROIE --repo-type dataset \
  --revision bffe40c26759f3376ec2b3ae9031dbba54cd587c \
  --local-dir teste-sml/data/raw/sroie
```

## Modelos

| Caminho local | HuggingFace |
|---|---|
| `qianfan-ocr-comparison/models/Qianfan-OCR` | `baidu/Qianfan-OCR` |
| `glm-ocr-comparison/models/GLM-OCR` | `zai-org/GLM-OCR` |
| base do fine-tuning (4 bit) | `unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit` |
| baselines VL | `Qwen/Qwen3-VL-4B-Instruct`, `Qwen/Qwen3-VL-8B-Instruct` |
| PaddleOCR-VL | `PaddlePaddle/PaddleOCR` |

```bash
huggingface-cli download baidu/Qianfan-OCR --local-dir qianfan-ocr-comparison/models/Qianfan-OCR
```

## Adapters LoRA

`teste-sml/adapters/` (~3 GB) não sobe. São reproduzíveis pelos scripts de treino do
`teste-sml/` usando as configs versionadas. Se precisar dos pesos exatos do TCC, peça o
backup local — não estão publicados.

## Imagens dos pilotos

`*/runs/*/images/*.png` (796 arquivos, 1,7 GB) são recortes do CORD-v1. Os `runs/` mantêm
os JSONs de resultado, métricas e metadados; só os bitmaps foram omitidos. O nome de cada
arquivo é o hash do conteúdo, então o pareamento com o dataset original é determinístico.

## Ambientes

`.venv/` de cada subprojeto não sobe. Recrie com o `pyproject.toml`/`requirements.txt` de
cada pasta.
