# Comparação exploratória: Qwen3-VL local versus Gemini Flash no CORD-v1

Data da coleta: 2026-08-22  
Dataset: CORD-v1, split `validation`, N=100  
Amostra: seed `20260816`, SHA-256 `d73bc7e354c73256948327d920f3306a22ea7b9c9b242c16b3058d081fb2405c`  
Modelos externos: `google/gemini-3.7-flash` e `google/gemini-2.5-flash` via OpenRouter

## Desenho

O braço L recebeu as mesmas 100 imagens usadas pelos braços B e C, na mesma
ordem, com o mesmo prompt e o mesmo schema de total e itens primários. B é o
Qwen3-VL-4B base local; C é o mesmo modelo com o adapter legado. L recebeu as
imagens por egress autorizado ao OpenRouter. A saída foi validada localmente
contra `pilot_prediction.schema.json` e falhas foram mantidas no denominador.

Depois, D foi treinado como um adapter CORD dedicado: 636 exemplos de treino e
160 de validação interna, ambos derivados somente dos 796 exemplos elegíveis do
`train` oficial. O `validation` oficial permaneceu fechado durante o treino;
D foi então executado na mesma amostra congelada de 100 documentos.

O preço usado para estimativa foi US$ 0,375 por milhão de tokens de entrada e
US$ 1,875 por milhão de tokens de saída, conforme o snapshot consultado na
[página do modelo no OpenRouter](https://openrouter.ai/google/gemini-3.7-flash).
O custo é uma estimativa por tokens, não uma fatura.

## Resultados

| Métrica | B — Qwen base | C — Qwen + adapter legado | D — Qwen + adapter CORD | L37 — Gemini 3.7 | L25 — Gemini 2.5 |
|---|---:|---:|---:|---:|---:|
| Documento integralmente correto | 39/100 (39,0%) | 36/100 (36,0%) | 41/100 (41,0%) | 63/100 (63,0%) | 54/100 (54,0%) |
| Total EM | 82/98 (83,7%) | 78/98 (79,6%) | 82/98 (83,7%) | 88/98 (89,8%) | 87/98 (88,8%) |
| Descrição EM | 147/221 (66,5%) | 159/221 (71,9%) | 161/221 (72,9%) | 201/221 (91,0%) | 180/221 (81,4%) |
| Quantidade EM | 186/210 (88,6%) | 185/210 (88,1%) | 188/210 (89,5%) | 200/210 (95,2%) | 181/210 (86,2%) |
| Valor EM | 189/220 (85,9%) | 171/220 (77,7%) | 189/220 (85,9%) | 199/220 (90,5%) | 185/220 (84,1%) |
| Falha técnica/parse | 0/100 | 0/100 | 0/100 | 0/100 | 3/100 |
| Mediana de geração | 9,06 s | 10,94 s | 13,55 s | 4,74 s | 4,53 s |

O braço L consumiu 144.008 tokens de entrada e 17.123 de saída, com custo
estimado total de US$ 0,0861, ou aproximadamente US$ 0,000861 por documento.

O braço L25 (`google/gemini-2.5-flash`) consumiu 205.376 tokens de entrada e
21.322 de saída. Com os preços informados na execução (US$ 0,30/M de entrada
e US$ 2,50/M de saída), o custo estimado foi US$ 0,1149, ou US$ 0,001149 por
documento. Houve três respostas não parseáveis como JSON; elas permaneceram
como falhas no denominador.

## Comparação adicional: GPT-5.6 Luna versus GPT-5 Nano

Foi executado um segundo par de referências OpenAI no mesmo sample N=100. Para
evitar truncamento observado no smoke do Nano, ambos usaram `reasoning=low` e
`max_tokens=2048`.

| Métrica | OpenAI GPT-5.6 Luna | OpenAI GPT-5 Nano |
|---|---:|---:|
| Documento integralmente correto | 43/100 (43,0%) | 27/100 (27,0%) |
| Total EM | 81/98 (82,7%) | 82/98 (83,7%) |
| Descrição EM | 161/221 (72,9%) | 134/221 (60,6%) |
| Quantidade EM | 191/210 (91,0%) | 174/210 (82,9%) |
| Valor EM | 181/220 (82,3%) | 170/220 (77,3%) |
| Falha técnica/parse | 0/100 | 0/100 |
| Mediana de geração | 4,43 s | 6,12 s |

O Luna consumiu 279.321 tokens de entrada e 15.674 de saída, com custo
estimado de US$ 0,0747. O Nano consumiu 208.542 tokens de entrada e 46.645 de
saída, com custo estimado de US$ 0,0291.

## Comparação pareada por documento

Na métrica de documento integralmente correto:

| Comparação | Ambos corretos | Apenas o primeiro correto | Apenas o segundo correto | Ambos errados | McNemar exato |
|---|---:|---:|---:|---:|---:|
| B versus L | 33 | 6 | 30 | 31 | p = 0,0000696 |
| C versus L | 30 | 6 | 33 | 31 | p = 0,0000143 |
| B versus D | 39 | 0 | 2 | 59 | p = 0,5000 |
| C versus D | 29 | 7 | 12 | 52 | p = 0,3593 |
| D versus L | 35 | 6 | 28 | 31 | p = 0,0001951 |
| B versus L25 | 32 | 7 | 22 | 39 | p = 0,0081 |
| C versus L25 | 31 | 5 | 23 | 41 | p = 0,0009 |
| D versus L25 | 34 | 7 | 20 | 39 | p = 0,0192 |
| L37 versus L25 | 49 | 14 | 5 | 32 | p = 0,0636 |
| GPT-5.6 Luna versus GPT-5 Nano | 22 | 21 | 5 | 52 | p = 0,0025 |

O Gemini foi correto em muito mais documentos nos pares discordantes contra D.
A diferença observada na taxa integral foi de +22 pontos percentuais contra D;
contra o adapter legado C, D ganhou cinco pontos percentuais, mas a diferença
não foi estatisticamente convincente nesta amostra exploratória.

O Gemini 2.5 ficou abaixo do 3.7 em completude (54% contra 63%), descrição,
quantidade e valor, mas ainda superou B, C e D em completude. A comparação
pareada L37 versus L25 favorece o 3.7 (14 contra 5 nos pares discordantes),
sem atingir `p < 0,05` nesta amostra.

Na comparação OpenAI, o GPT-5.6 Luna superou o Nano em completude por 16 pontos
percentuais (43% contra 27%). A diferença pareada também favoreceu o Luna: nos
26 casos discordantes, ele foi correto em 21 e o Nano em 5.

## Conclusão honesta

Esta rodada prova que o Qwen3-VL local consegue executar a tarefa e entregar
resultado estruturado sem um LLM externo. O adapter dedicado D também mostra
que alinhar o treino ao contrato CORD melhora o resultado sobre o adapter C
legado: 41% contra 36% em completude e 72,9% contra 71,9% em descrição.

Ela ainda não demonstra proximidade de equivalência entre os modelos: no
critério mais estrito, o Gemini atingiu 63%, contra 41% de D. D ficou mais
próximo em total (83,7% versus 89,8%) e valor (85,9% versus 90,5%), mas a
diferença em descrição (72,9% versus 91,0%) e em documento completo continua
grande. A evidência atual sustenta “viabilidade local e ganho com adaptação
específica”, mas não sustenta “Qwen3-VL se aproxima do Gemini” em qualidade
global.

Esta é uma comparação exploratória sobre o `validation` congelado, não um
teste confirmatório de não inferioridade. Para uma alegação de proximidade,
ainda seria necessário pré-definir uma margem Δ, fazer análise de poder e
repetir a comparação em um `final_test` independente e representativo.

O teste histórico também mostra que o `google/gemini-2.5-flash` é o modelo
Flash mais antigo com endpoint ativo confirmado nesta execução; o
`google/gemini-2.0-flash-001` foi consultado, mas retornou 404 por ausência de
endpoint no OpenRouter.

## Artefatos

- L: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini37-validation-n100/L-results.json`
- L metadata: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini37-validation-n100/L-metadata.json`
- L25: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini25-validation-n100/L-results.json`
- L25 metadata: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini25-validation-n100/L-metadata.json`
- GPT-5.6 Luna: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gpt56luna-validation-n100/L-results.json`
- GPT-5 Nano: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gpt5nano-validation-n100/L-results.json`
- B: `ocr-routing-poc/cord_pilot/runs/2026-08-17-pilot-validation-n100/B-results.json`
- C: `ocr-routing-poc/cord_pilot/runs/2026-08-17-pilot-validation-n100/C-results.json`
- D: `ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/D-results.json`
- D metrics: `ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/D-metrics.json`
- Adapter D: `adapters/qwen3-vl-cord-v1-total-items/training_manifest.json`
