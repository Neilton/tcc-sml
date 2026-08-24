# Resultado — Qianfan-OCR no CORD-v1

## Extensão no teste final N=100

O mesmo checkpoint BF16 foi executado posteriormente nos 100 documentos do split oficial `test`, com o mesmo prompt, schema e normalizador. Qianfan obteve **42/100 (42%)**, contra **53/100 (53%)** do Gemini 3.7 Flash. A diferença Qianfan−Gemini foi **−11 pontos percentuais**, IC95% bootstrap pareado `[−20; −2]`, McNemar exato bilateral `p=0,0266037`.

Qwen3-VL-4B DoRA obteve 32/100 contra os mesmos 53/100 do Gemini: diferença **−21 pontos**, IC95% `[−31; −11]`, `p=0,000103716`. Esses são os dois contrastes principais. Qianfan×Qwen permanece apenas comparação descritiva.

| Modelo no `test` | Documento completo | Total | Descrição | Quantidade | Valor | Falha | Mediana |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qianfan-OCR BF16 | 42/100 | 78/95 | 190/251 | 198/220 | 193/246 | 0/100 | 4,12 s |
| Qwen3-VL-4B DoRA | 32/100 | 77/95 | 169/251 | 195/220 | 201/246 | 0/100 | 31,69 s |
| Gemini 3.7 Flash | 53/100 | 82/95 | 211/251 | 197/220 | 228/246 | 2/100 | 4,71 s |

Artefatos: `runs/2026-08-23-qianfan-ocr-cord-test-n100-bf16/` e `runs/2026-08-23-three-model-final-report/three_model_final_comparison.json`.

## Veredito executivo

O `baidu/Qianfan-OCR` em BF16 obteve **47/100 documentos integralmente
corretos** no mesmo conjunto CORD-v1 usado pelos braços Qwen, Gemini e OpenAI.
É o maior resultado pontual entre os modelos executados localmente neste
estudo: +6 pontos percentuais sobre o adapter Qwen3-VL-4B D e +5 pontos sobre
a ablação DoRA.

O Qianfan também ficou acima do GPT-5.6 Luna (47% contra 43%) e do GPT-5 Nano
(47% contra 27%). Ele permaneceu abaixo do Gemini 2.5 Flash (54%) e do Gemini
3.7 Flash (63%). A diferença pareada para o Gemini 3.7 foi significativa; as
diferenças para Qwen, Luna e Gemini 2.5 não foram conclusivas em N=100.

Esse resultado demonstra melhora relevante do melhor SLM/VLM local para esta
tarefa específica. Ele não demonstra equivalência estatística com Gemini 2.5,
pois não houve margem de equivalência pré-registrada nem teste TOST.

## Configuração auditada

| Item | Valor |
|---|---|
| Modelo | `baidu/Qianfan-OCR` |
| Revisão Hugging Face | `623bf5d20d446abdb36606aa4547cd0c18886fe5` |
| Tamanho local | 8,9 GB |
| Precisão | BF16 |
| GPU | NVIDIA GeForce RTX 5060 Ti, 16 GB |
| Torch | 2.13.0+cu130 |
| Transformers | 5.15.1 |
| Python | 3.12.3 |
| Prompt SHA-256 | `2b4385249cc2885ef6cbf8bd849fa02206b924ea1bbba8cf6437694dfc75c6e2` |
| Schema SHA-256 | `2a1c54806d7ffa0663815497299408e2b31b66ea2bfa29cb4171e1dce2eed9bf` |
| Sample N=100 SHA-256 | `d73bc7e354c73256948327d920f3306a22ea7b9c9b242c16b3058d081fb2405c` |
| Inferência | local, imagem original, thinking desativado, sem reparo |

O carregamento inicial em Transformers 5.15.1 alertou para um regex Mistral
incorreto no tokenizer. A primeira previsão foi interrompida e preservada em
`runs/diagnostic-invalid-tokenizer-regex-2026-08-23-n1`; ela não entra nas
métricas. A rodada válida usou `fix_mistral_regex=True` desde o carregamento.

## Gate N=5

| Modelo | Documento completo | Total EM | Descrição EM | Quantidade EM | Valor EM | Falha | Mediana |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qianfan-OCR BF16 | 2/5 (40,0%) | 2/4 (50,0%) | 5/8 (62,5%) | 6/8 (75,0%) | 6/8 (75,0%) | 0/5 | 4,40 s |
| Qwen3-VL-8B base 4-bit | 1/5 (20,0%) | 3/4 (75,0%) | 5/8 (62,5%) | 6/8 (75,0%) | 7/8 (87,5%) | 0/5 | 9,56 s |
| GLM-OCR BF16 | 1/5 (20,0%) | 2/4 (50,0%) | 4/8 (50,0%) | 1/8 (12,5%) | 3/8 (37,5%) | 1/5 | 3,18 s |

O gate aprovado era alcançar pelo menos 2/5 documentos completos. Como foi
atingido, a execução avançou para N=100.

## Validação exploratória N=100

| Modelo | Documento completo | Total EM | Descrição EM | Quantidade EM | Valor EM | Falha | Mediana |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gemini 3.7 Flash | 63/100 (63,0%) | 88/98 (89,8%) | 201/221 (91,0%) | 200/210 (95,2%) | 199/220 (90,5%) | 0/100 | 4,74 s |
| Gemini 2.5 Flash | 54/100 (54,0%) | 87/98 (88,8%) | 180/221 (81,4%) | 181/210 (86,2%) | 185/220 (84,1%) | 3/100 | 4,53 s |
| **Qianfan-OCR local** | **47/100 (47,0%)** | **85/98 (86,7%)** | **174/221 (78,7%)** | **189/210 (90,0%)** | **178/220 (80,9%)** | **0/100** | **3,67 s** |
| GPT-5.6 Luna | 43/100 (43,0%) | 81/98 (82,7%) | 161/221 (72,9%) | 191/210 (91,0%) | 181/220 (82,3%) | 0/100 | 4,43 s |
| Qwen3-VL-4B DoRA | 42/100 (42,0%) | 83/98 (84,7%) | 162/221 (73,3%) | 189/210 (90,0%) | 188/220 (85,5%) | 0/100 | 27,62 s |
| Qwen3-VL-4B adapter D | 41/100 (41,0%) | 82/98 (83,7%) | 161/221 (72,9%) | 188/210 (89,5%) | 189/220 (85,9%) | 0/100 | 13,55 s |
| GPT-5 Nano | 27/100 (27,0%) | 82/98 (83,7%) | 134/221 (60,6%) | 174/210 (82,9%) | 170/220 (77,3%) | 0/100 | 6,12 s |

No Qianfan, a média de geração foi 4,34 s, o p95 por nearest-rank foi 9,14 s,
o mínimo 2,05 s e o máximo 17,16 s. Os 100 documentos produziram JSON válido e
compatível com o schema. Nos dois documentos sem total aplicável, o modelo
inventou um total; a taxa de alucinação de total foi, portanto, 2/2.

## Comparações pareadas de completude

| Comparação contra Qianfan | Ambos corretos | Só Qianfan | Só comparado | Ambos errados | McNemar exato |
|---|---:|---:|---:|---:|---:|
| Qwen3-VL-4B D | 34 | 13 | 7 | 46 | `p=0,2632` |
| Qwen3-VL-4B DoRA | 37 | 10 | 5 | 48 | `p=0,3018` |
| Gemini 3.7 Flash | 42 | 5 | 21 | 32 | `p=0,00249` |
| Gemini 2.5 Flash | 38 | 9 | 16 | 37 | `p=0,2295` |
| GPT-5.6 Luna | 32 | 15 | 11 | 42 | `p=0,5572` |
| GPT-5 Nano | 23 | 24 | 4 | 49 | `p=0,000180` |

Leitura correta:

- Qianfan tem o melhor ponto observado entre os modelos locais, mas N=100 não
  tornou conclusiva a diferença contra D ou DoRA.
- Qianfan superou significativamente o GPT-5 Nano nesta amostra.
- Qianfan e Luna ficaram estatisticamente indistinguíveis sob o teste de
  diferença, o que não prova equivalência.
- Gemini 3.7 permaneceu significativamente melhor.
- A distância pontual para Gemini 2.5 caiu para 7 pontos percentuais, mas a
  ausência de significância não autoriza declarar paridade.

## Artefatos

- N=5: `runs/2026-08-23-qianfan-ocr-cord-smoke-n5-bf16/`
- N=100: `runs/2026-08-23-qianfan-ocr-cord-validation-n100-bf16/`
- Runner: `run_qianfan_cord_smoke.py`
- Testes: `tests/test_qianfan_cord_smoke.py`
