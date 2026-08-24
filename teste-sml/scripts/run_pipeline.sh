#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"

SEO_DATA="data/seo/train/seo.jsonl"
OCR_DATA="data/ocr/train/ocr.jsonl"
SEO_VAL_DATA="data/seo/val/seo.jsonl"
OCR_VAL_DATA="data/ocr/val/ocr.jsonl"
EPOCHS=3
EARLY_STOPPING_PATIENCE=2
MAX_STEPS=0
MODE="train"
SKIP_SMOKE=false
SKIP_EVAL=false

usage() {
  cat <<'USAGE'
Uso:
  bash scripts/run_pipeline.sh [--validate-only|--smoke-only] [opções]

Opções:
  --seo-data PATH       pares artigo original -> artigo SEO
  --ocr-data PATH       pares imagem -> transcrição/campos
  --seo-val-data PATH   validação SEO (não usada no treino)
  --ocr-val-data PATH   validação OCR (não usada no treino)
  --epochs N            épocas do treino completo (padrão: 3)
  --early-stopping-patience N  para após N épocas sem melhora (padrão: 2)
  --max-steps N         limita passos para piloto; 0 usa épocas
  --skip-smoke          não repete o smoke se já foi validado
  --skip-eval           treina sem executar O/B/C no conjunto de teste
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --seo-data) SEO_DATA="$2"; shift 2 ;;
    --ocr-data) OCR_DATA="$2"; shift 2 ;;
    --seo-val-data) SEO_VAL_DATA="$2"; shift 2 ;;
    --ocr-val-data) OCR_VAL_DATA="$2"; shift 2 ;;
    --epochs) EPOCHS="$2"; shift 2 ;;
    --early-stopping-patience) EARLY_STOPPING_PATIENCE="$2"; shift 2 ;;
    --max-steps) MAX_STEPS="$2"; shift 2 ;;
    --validate-only) MODE="validate"; shift ;;
    --smoke-only) MODE="smoke"; shift ;;
    --skip-smoke) SKIP_SMOKE=true; shift ;;
    --skip-eval) SKIP_EVAL=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[FALHA] flag desconhecida: $1" >&2; usage; exit 1 ;;
  esac
done

[[ -x .venv/bin/python ]] || {
  echo "[FALHA] .venv/bin/python não encontrado" >&2
  exit 1
}
PYTHON=".venv/bin/python"

echo "[1/5] Validando ambiente"
"$PYTHON" scripts/check_env.py

if [[ "$MODE" == "smoke" ]]; then
  echo "[2/5] Smoke multimodal"
  exec "$PYTHON" scripts/smoke_qlora.py
fi

echo "[2/5] Validando dataset multitarefa"
"$PYTHON" src/finetune_qlora.py \
  --seo-data "$SEO_DATA" \
  --ocr-data "$OCR_DATA" \
  --seo-val-data "$SEO_VAL_DATA" \
  --ocr-val-data "$OCR_VAL_DATA" \
  --validate-only

if [[ "$MODE" == "validate" ]]; then
  echo "[OK] ambiente e dados prontos para treino"
  exit 0
fi

if [[ "$SKIP_SMOKE" == "false" && ! -f adapters/smoke-qwen3-vl/adapter_config.json ]]; then
  echo "[3/5] Smoke multimodal"
  "$PYTHON" scripts/smoke_qlora.py
else
  echo "[3/5] Smoke já validado ou explicitamente ignorado"
fi

echo "[4/5] Treino multitarefa"
"$PYTHON" src/finetune_qlora.py \
  --seo-data "$SEO_DATA" \
  --ocr-data "$OCR_DATA" \
  --seo-val-data "$SEO_VAL_DATA" \
  --ocr-val-data "$OCR_VAL_DATA" \
  --epochs "$EPOCHS" \
  --early-stopping-patience "$EARLY_STOPPING_PATIENCE" \
  --max-steps "$MAX_STEPS"

echo "[OK] adapter: adapters/qwen3-vl-tcc-4b/"

if [[ "$SKIP_EVAL" == "false" ]]; then
  echo "[5/5] Avaliação offline O/B/C"
  "$PYTHON" experiments/run_all.py --arms O,B,C
  echo "[OK] métricas: results/results.csv"
fi
