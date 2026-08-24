# Qianfan-OCR no CORD-v1 — gate N=5 e validação N=100

**Data:** 2026-08-23  
**Status:** execução exploratória concluída  
**Modelo:** `baidu/Qianfan-OCR`, revisão
`623bf5d20d446abdb36606aa4547cd0c18886fe5`, BF16

> **Extensão final:** o mesmo checkpoint/configuração foi executado posteriormente no split oficial `test`, N=100, e obteve 42% de documentos integralmente corretos. O relatório está em `2026-08-23-three-model-final-test.md`. Os 47% abaixo continuam sendo resultado de `validation`, não de `test`.

## Resultado principal

O Qianfan-OCR obteve 47/100 documentos integralmente corretos no mesmo sample,
prompt, schema e avaliador dos braços locais e de nuvem. Esse é o maior ponto
observado entre os modelos locais: Qwen3-VL-4B D obteve 41/100 e a ablação DoRA
42/100. O Qianfan também ficou acima do GPT-5.6 Luna, 43/100, e do GPT-5 Nano,
27/100; permaneceu abaixo do Gemini 2.5 Flash, 54/100, e do Gemini 3.7 Flash,
63/100.

| Métrica | Qianfan-OCR |
|---|---:|
| Documento integralmente correto | 47/100 (47,0%) |
| Total EM | 85/98 (86,7%) |
| Descrição EM | 174/221 (78,7%) |
| Quantidade EM | 189/210 (90,0%) |
| Valor EM | 178/220 (80,9%) |
| Falha técnica/parse | 0/100 |
| Mediana de geração | 3,67 s |
| Mínimo / máximo | 2,05 s / 17,16 s |

## Limite inferencial

O ganho pontual contra Qwen D foi +6 pp, mas McNemar exato resultou em
`p=0,2632`; contra DoRA, +5 pp e `p=0,3018`. Contra Gemini 2.5, o déficit foi
7 pp e `p=0,2295`. Esses resultados não estabelecem superioridade sobre Qwen
nem equivalência com Gemini 2.5. Gemini 3.7 permaneceu significativamente
melhor (`p=0,00249`). Qianfan superou significativamente o GPT-5 Nano
(`p=0,000180`).

## Rastreabilidade

Os artefatos completos estão fora do checkout Git, preservando o isolamento do
novo modelo:

- `../../../qianfan-ocr-comparison/RESULTADOS.md`
- `../../../qianfan-ocr-comparison/runs/2026-08-23-qianfan-ocr-cord-smoke-n5-bf16/`
- `../../../qianfan-ocr-comparison/runs/2026-08-23-qianfan-ocr-cord-validation-n100-bf16/`

Sample SHA-256:
`d73bc7e354c73256948327d920f3306a22ea7b9c9b242c16b3058d081fb2405c`.
Prompt SHA-256:
`2b4385249cc2885ef6cbf8bd849fa02206b924ea1bbba8cf6437694dfc75c6e2`.
Schema SHA-256:
`2a1c54806d7ffa0663815497299408e2b31b66ea2bfa29cb4171e1dce2eed9bf`.
