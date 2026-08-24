# Qianfan-OCR — comparação isolada no CORD-v1

Este diretório mede o `baidu/Qianfan-OCR` como braço `QF`, sem alterar o
projeto `teste-sml`. O smoke usa exatamente os cinco documentos congelados do
diagnóstico Qwen3-VL-8B, o prompt `extract_total_items_v1.txt`, o schema CORD e
o avaliador já utilizados pelos demais braços.

## Protocolo congelado

- Inferência local e offline depois do download dos pesos.
- Checkpoint oficial `baidu/Qianfan-OCR` em BF16.
- Imagem original, sem redução ou OCR textual intermediário.
- Geração determinística, `max_new_tokens=512`, thinking desativado.
- Uma geração por documento e nenhuma tentativa de reparo.
- Falhas de JSON, schema ou runtime continuam no denominador.

## Ambiente

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
hf download baidu/Qianfan-OCR \
  --revision 623bf5d20d446abdb36606aa4547cd0c18886fe5 \
  --local-dir models/Qianfan-OCR
```

## Smoke CORD N=5

```bash
.venv/bin/python run_qianfan_cord_smoke.py
```

Quando o gate N=5 for atingido, a validação usa o sample N=100 já congelado:

```bash
.venv/bin/python run_qianfan_cord_smoke.py --size 100
```

Os artefatos são gravados em `runs/<run-id>/` como `QF-results.json`,
`QF-metrics.json`, `QF-metadata.json` e `validation-sample.json`.

O gate aprovado para justificar N=100 exige pelo menos `2/5` documentos
completos, igualando o Qwen3-VL-4B dedicado no smoke correspondente. Falhas de
schema ou runtime e as métricas por campo permanecem visíveis como diagnóstico,
mas não são removidas do denominador.

Se o gate não for atendido, o experimento encerra em N=5 e a busca por novos
checkpoints é fechada. O resultado continua exploratório e não constitui
evidência estatística de equivalência com LLMs de nuvem.

O gate foi atingido e a validação N=100 foi executada. A tabela completa, os
testes pareados e os limites de interpretação estão em
[`RESULTADOS.md`](RESULTADOS.md).
