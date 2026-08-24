# Validação externa: Qianfan-OCR versus Gemini 3.7 Flash

Data da execução: 23 de agosto de 2026.

## Escopo e protocolo

Foram avaliados os mesmos 1.003 documentos do `InvoicesReceiptsPT`, na mesma
ordem, com os campos congelados `company`, `date` e `total`. O braço local foi
`baidu/Qianfan-OCR`, executado em BF16 na NVIDIA GeForce RTX 5060 Ti. O braço
externo foi `google/gemini-3.7-flash`, confirmado nas respostas da API do
OpenRouter. Nenhum documento deste conjunto foi usado para treinamento ou
calibração de roteador.

O parser aceitou somente JSON direto ou JSON dentro de cerca Markdown. Não
houve reparo, preenchimento ou inferência posterior de valores. Campos sem gold
foram mantidos e reportados separadamente. Uma data anotada como
`2020-11-1810` foi classificada como gold não normalizável e não foi inferida.

## Resultado principal

| Métrica | Qianfan-OCR local | Gemini 3.7 Flash | Diferença local − externo |
|---|---:|---:|---:|
| documento completo | 417/1.003 (41,58%) | 696/1.003 (69,39%) | −27,82 p.p. |
| empresa — exata | 388/942 (41,19%) | 668/942 (70,91%) | −29,72 p.p. |
| empresa — F1 médio de tokens | 63,07% | 86,06% | −22,99 p.p. |
| data | 955/990 (96,46%) | 964/990 (97,37%) | −0,91 p.p. |
| total | 958/1.002 (95,61%) | 981/1.002 (97,90%) | −2,30 p.p. |
| falhas de formato/execução | 0/1.003 | 4/1.003 (0,40%) | — |
| latência mediana | 2,96 s | 4,76 s | local 37,78% menor |
| latência p95 | 3,49 s | 6,63 s | local 47,40% menor |
| custo de API observado | US$ 0 | US$ 0,78443925 | — |
| transferência externa de imagens | 0/1.003 | 1.003/1.003 | — |

A qualidade documental do Qianfan correspondeu a 59,91% da taxa obtida pelo
Gemini. Portanto, esta execução não demonstra paridade nem não inferioridade do
modelo local. A principal fonte da diferença foi o campo `company`; em `date` e
`total`, as diferenças absolutas ficaram abaixo de 2,3 pontos percentuais.

## Comparação pareada

| Situação no mesmo documento | Quantidade |
|---|---:|
| ambos corretos | 393 |
| somente Qianfan correto | 24 |
| somente Gemini correto | 303 |
| ambos incorretos | 283 |

A diferença pareada de documento completo foi −0,2782, com IC95% bootstrap
`[−0,3091; −0,2473]`. O teste exato de McNemar produziu
`p = 1,2038 × 10⁻⁶²`. O resultado indica diferença estatisticamente detectável
a favor do Gemini neste corpus e contrato; não é evidência de superioridade
universal.

A união oracular dos acertos alcançaria 720/1.003 (71,78%), ganho máximo de
2,39 pontos percentuais sobre `always-Gemini`. Os 24 acertos exclusivos do
Qianfan confirmam complementaridade, mas seu volume é pequeno diante dos 303
acertos exclusivos do Gemini. Consequentemente, um roteador Qianfan–Gemini
precisaria de sinais seletivos capazes de identificar esses casos; esta execução
não treinou nem validou tal roteador.

## Custo, latência e soberania

O Gemini consumiu 1.293.618 tokens de entrada, 159.644 tokens de saída e
US$ 0,78443925, equivalentes a aproximadamente US$ 0,000782 por documento e
US$ 0,001127 por documento integralmente correto. O custo observado ficou 9,88%
abaixo da projeção preliminar de US$ 0,8704. O Qianfan não teve custo de API e
manteve todas as imagens no perímetro local, mas energia, depreciação, operação
e TCO da GPU não foram medidos e não podem ser tratados como custo zero.

O Qianfan apresentou mediana de 2,96 s contra 4,76 s do Gemini. Essa comparação
descreve o ambiente observado — inferência local contra API com rede — e não um
benchmark universal de infraestrutura.

## Cobertura incompleta do gold

O corpus contém 61 documentos sem `company`, 12 sem `date` e um sem `total`.
Nesses casos, o Qianfan preencheu respectivamente 60, 9 e 1 campos; o Gemini,
43, 4 e 0. Essas ocorrências são denominadas `predicted_when_gold_unannotated`,
não alucinação confirmada, pois ausência de anotação não prova ausência do valor
na imagem.

## Limitações

- O corpus é português, não brasileiro, e não replica `items/menu` do CORD-v1.
- O experimento mede transferência externa nos três campos comuns e não
  substitui os resultados CORD-v1.
- Não houve gold duplo, adjudicação humana nova, margem de não inferioridade
  pré-registrada ou análise de poder específica para este corpus.
- O conjunto integral foi usado somente para avaliação; não há avaliação
  independente de um roteador treinado nele.
- O custo local não inclui energia, hardware, manutenção ou operação.
- A métrica exata de empresa penaliza abreviações e expansões; por isso o F1 de
  tokens é apresentado como medida secundária, sem substituir a métrica primária.

## Proveniência dos artefatos

- manifesto SHA-256: `1fdef64efa4c6bbf5c15a34df57371921010827d3e91466957cb3223f8fd6174`;
- Qianfan SHA-256: `1791d6f01278e1032a9471852dc098c8ab715ba92b3bb0a5fc751a089ca14f38`;
- Gemini SHA-256: `d146013f92e6e5eb88917e42c60216415d2b5a9f66fa94c6af5ed7493b633ab5`;
- comparação SHA-256: `09b08ec692f7cbc5d8033c1bd72fc1200bd17877ca20daaed92d98b3f9ab2190`.

Arquivos canônicos:

- `manifests/invoices-receipts-pt-n1003.jsonl`;
- `runs/2026-08-23-invoices-pt-qianfan-n1003/QF-results.json`;
- `runs/2026-08-23-invoices-pt-gemini37-n1003/L-results.json`;
- `runs/2026-08-23-invoices-pt-final-comparison/comparison.json`.
