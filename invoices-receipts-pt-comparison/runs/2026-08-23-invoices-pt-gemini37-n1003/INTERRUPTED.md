# Execução interrompida por limite externo

Data: 2026-08-23

**Status posterior:** resolvida no mesmo dia após aumento do limite da chave. A
execução foi retomada com `--resume` e concluiu 1.003/1.003 documentos com
`run_status=complete`. Este arquivo permanece como trilha de auditoria da
interrupção; o resultado canônico final é `L-results.json`.

Braço: `google/gemini-3.7-flash` via OpenRouter.

Estado observado:

- seleção congelada: 1.003 documentos do `InvoicesReceiptsPT`;
- checkpoint alcançado: 662 registros;
- chamadas faturadas: 659;
- saídas com JSON válido: 656;
- saídas `invalid_json` do modelo: 3;
- falhas de infraestrutura consecutivas: 3;
- causa da interrupção: HTTP 403 `Key limit exceeded (total limit)`;
- custo acumulado informado pela API: US$ 0,514708125;
- tokens de entrada: 850.110;
- tokens de saída: 104.489;
- chamadas ainda necessárias: 344;
- custo adicional estimado pelo custo médio observado: aproximadamente US$ 0,269;
- custo total projetado: aproximadamente US$ 0,783.

O arquivo `L-results.interrupted-at-662.json` preserva integralmente o checkpoint
original. A chave não foi registrada nos artefatos.

## Regra de retomada

O código de retomada mantém congeladas as respostas `success` e `invalid_json`.
Somente os três `execution_error`, que não chegaram ao modelo, voltam para a fila.
Não há reparo de valores, preenchimento ou nova tentativa de respostas inválidas do
modelo.

Depois de elevar o limite total da chave OpenRouter, executar a partir desta pasta:

```bash
/home/neilton/dev/tcc-sml/teste-sml/.venv/bin/python invoice_comparison.py run \
  --arm L \
  --manifest manifests/invoices-receipts-pt-n1003.jsonl \
  --run-dir runs/2026-08-23-invoices-pt-gemini37-n1003 \
  --resume
```

A comparação final não deve ser publicada antes de o braço externo alcançar
`run_status=complete` e 1.003 IDs únicos.
