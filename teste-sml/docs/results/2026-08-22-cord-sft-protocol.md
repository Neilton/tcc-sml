# CORD-v1: adapter Qwen3-VL específico para total + items

## Objetivo

Treinar um adapter separado do adapter legado C para o mesmo contrato usado nos
braços B e L: imagem CORD-v1 → `{"total": ..., "items": [...]}`.

O adapter legado C não é uma comparação justa para esta tarefa: seu manifesto
declara tarefas `seo` e `ocr`, e o OCR usa `schemas/ocr_record.schema.json`,
enquanto o piloto CORD usa `pilot_prediction.schema.json` e o escopo
`total+items/menu`.

## Dataset

- Fonte: manifesto materializado em `ocr-routing-poc/cord_pilot/runs/2026-08-12-manifest/manifest.jsonl`.
- Apenas exemplos elegíveis do `train` oficial: 796.
- Divisão interna determinística, seed 42, 80/20: 636 treino e 160 validação do modelo.
- `validation` oficial e `test` oficial não foram usados.
- Imagens são materializadas com hash SHA-256, sem modificar o Parquet bruto.
- Gold preserva os valores textuais originais e `null` quando ausente.

Artefato gerado:

`ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/`

## Treino

Validação do pipeline, sem GPU:

```bash
.venv/bin/python src/finetune_qlora.py \
  --cord-train-data ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/train.jsonl \
  --cord-val-data ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/model_val.jsonl \
  --validate-only --epochs 3
```

Treino QLoRA dedicado:

```bash
.venv/bin/python src/finetune_qlora.py \
  --cord-train-data ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/train.jsonl \
  --cord-val-data ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/model_val.jsonl \
  --output adapters/qwen3-vl-cord-v1-total-items \
  --epochs 3 --early-stopping-patience 2 \
  --gradient-accumulation 8 --image-size 448 --max-seq-length 4096 \
  --lr 2e-6
```

## Critério de comparação

Depois do treino, o adapter dedicado deve executar exatamente a mesma amostra
congelada de 100 documentos usada por B, C e Gemini L. A comparação deve
reportar completude documental, métricas por campo, falhas técnicas, latência e
os pares discordantes. Nenhum resultado de treino ou validação interna será
tratado como prova final de proximidade.
