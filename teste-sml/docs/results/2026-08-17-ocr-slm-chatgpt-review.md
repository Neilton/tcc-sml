# Revisão OCR: SLM versus gold, com análise qualitativa do ChatGPT

**Data:** 2026-08-17  
**Status:** piloto exploratório; não é ainda benchmark executado contra a API do ChatGPT.

## Escopo

Foram revisadas as execuções dos braços B e C no piloto CORD-v1 de cinco documentos do split `validation`.

- **B:** Qwen3-VL base.
- **C:** Qwen3-VL com adapter QLoRA.
- **Entrada:** imagem do recibo e prompt multimodal congelado.
- **Gold:** CORD-v1, escopo `total+items/menu`.
- **Critério objetivo:** comparação da saída parseada com o gold, incluindo campos não aplicáveis.
- **Revisão ChatGPT:** leitura interpretativa dos resultados e dos erros; não constitui uma execução independente do ChatGPT nos mesmos documentos.

## Resultado quantitativo registrado

| Métrica | B: base | C: adapter |
|---|---:|---:|
| Documentos integralmente corretos | 2/5 (40%) | 2/5 (40%) |
| Total correto, quando aplicável | 3/4 (75%) | 3/4 (75%) |
| Descrição dos itens | 6/8 (75%) | 6/8 (75%) |
| Quantidade dos itens | 6/8 (75%) | 8/8 (100%) |
| Valor dos itens | 7/8 (87,5%) | 7/8 (87,5%) |
| Falhas técnicas | 0/5 | 0/5 |
| Latência mediana | 9,93 s | 10,67 s |

## Revisão qualitativa

1. O documento 50 foi extraído integralmente de forma correta nos dois braços.
2. O documento 87 também foi extraído integralmente de forma correta nos dois braços.
3. O documento 84 apresentou falha de lista/estrutura nos dois braços; o problema não é apenas formatação JSON.
4. O documento 15 manteve a lista ordenada, mas não atingiu correção integral nos campos comparados.
5. O documento 49 não possuía total aplicável. Os dois braços produziram um total mesmo assim. Este é um erro semântico grave de invenção, não uma simples diferença de normalização.

## Interpretação para o TCC

O piloto demonstra que o pipeline local executa com sucesso e que o adapter melhorou especificamente a recuperação de quantidades: 75% para 100%. Não demonstra, com `N=5`, equivalência, não inferioridade, generalização ou proximidade com ChatGPT.

A comparação válida com ChatGPT ainda exige executar um modelo de referência nos mesmos cinco documentos, com prompt, schema, parâmetros, modelo/snapshot, respostas brutas e custos registrados. Sem essa execução, a afirmação correta é **“SLM versus gold, revisado qualitativamente pelo ChatGPT”**, e não **“SLM próximo do ChatGPT”**.

## Artefatos-fonte

- `ocr-routing-poc/cord_pilot/runs/2026-08-12-pilot-n5/B-results.json`
- `ocr-routing-poc/cord_pilot/runs/2026-08-12-pilot-n5/C-results.json`
- `ocr-routing-poc/cord_pilot/runs/2026-08-12-pilot-n5/B-metrics.json`
- `ocr-routing-poc/cord_pilot/runs/2026-08-12-pilot-n5/C-metrics.json`
- `docs/results/2026-08-12-cord-v1-exploratory-pilot.md`

