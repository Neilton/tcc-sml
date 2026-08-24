# Teste final com três modelos: Qianfan, Qwen e Gemini

Data: 23 de agosto de 2026  
Dataset: CORD-v1, split oficial `test`, N=100  
Sample SHA-256: `dcef56bcad49a7a667adcf8458312dce5bce70e9f00314769bbcb2df15fd6e94`

## Desenho

O teste preserva três papéis distintos:

- **Qianfan-OCR:** modelo local BF16 especializado em inteligência documental;
- **Qwen3-VL-4B DoRA:** modelo multimodal geral local, adaptado ao CORD por treinamento eficiente;
- **Gemini 3.7 Flash:** referência externa generalista.

Os contrastes principais são somente Qianfan×Gemini e Qwen×Gemini. Qianfan×Qwen é apresentado descritivamente para caracterizar duas estratégias locais, sem teste de hipótese de superioridade entre elas.

Qianfan usou a revisão `623bf5d20d446abdb36606aa4547cd0c18886fe5`, BF16, imagem original, `max_new_tokens=512`, thinking desativado e nenhum reparo ou preenchimento de dados. Os três braços usaram os mesmos 100 documentos, prompt SHA-256 `2b4385249cc2885ef6cbf8bd849fa02206b924ea1bbba8cf6437694dfc75c6e2`, schema SHA-256 `2a1c54806d7ffa0663815497299408e2b31b66ea2bfa29cb4171e1dce2eed9bf` e normalizador.

## Resultado por modelo

| Métrica | Qianfan-OCR local | Qwen DoRA local | Gemini 3.7 externo |
|---|---:|---:|---:|
| Documento integralmente correto | **42/100 (42%)** | 32/100 (32%) | **53/100 (53%)** |
| Total EM | 78/95 (82,1%) | 77/95 (81,1%) | 82/95 (86,3%) |
| Descrição EM | 190/251 (75,7%) | 169/251 (67,3%) | 211/251 (84,1%) |
| Quantidade EM | 198/220 (90,0%) | 195/220 (88,6%) | 197/220 (89,5%) |
| Valor EM | 193/246 (78,5%) | 201/246 (81,7%) | 228/246 (92,7%) |
| Falha técnica/parse | 0/100 | 0/100 | 2/100 |
| Mediana de geração | **4,12 s** | 31,69 s | 4,71 s |
| Média de geração | 5,09 s | 40,84 s | 5,15 s |
| p95 nearest-rank | 12,10 s | 95,77 s | 7,43 s |
| Mínimo / máximo | 2,42 / 15,80 s | 15,49 / 183,81 s | 3,24 / 14,24 s |

Qianfan reduziu descritivamente a distância de qualidade para o Gemini e aproximou a latência mediana do serviço externo. Seu perfil de campo não domina o Qwen: melhorou descrição e quantidade, mas ficou abaixo do Qwen em valores de itens. Nos cinco documentos sem total aplicável, Qianfan e Qwen inventaram total em 5/5; Gemini, em 4/5. Portanto, nenhum dos três está pronto para aceite automático irrestrito desse campo.

## Contraste 1 — Qianfan × Gemini

| Pareamento | Documentos |
|---|---:|
| ambos corretos | 37 |
| somente Qianfan correto | 5 |
| somente Gemini correto | 16 |
| ambos incorretos | 42 |

- diferença Qianfan−Gemini: **−11 pontos percentuais**;
- IC95% bootstrap pareado, 10.000 reamostragens: **[−20; −2] p.p.**;
- McNemar exato bilateral: `p=0,0266037`.

O Qianfan aproximou o melhor braço local da referência, mas permaneceu inferior ao Gemini no teste. O intervalo inteiramente negativo e o McNemar bilateral não sustentam paridade ou equivalência.

## Contraste 2 — Qwen × Gemini

| Pareamento | Documentos |
|---|---:|
| ambos corretos | 28 |
| somente Qwen correto | 4 |
| somente Gemini correto | 25 |
| ambos incorretos | 43 |

- diferença Qwen−Gemini: **−21 pontos percentuais**;
- IC95% bootstrap pareado, 10.000 reamostragens: **[−31; −11] p.p.**;
- McNemar exato bilateral: `p=0,000103716`.

O ajuste DoRA demonstra que um modelo geral pode ser especializado e executar localmente, mas não aproximou sua qualidade integral da referência externa neste teste.

## Interpretação metodológica

O Qianfan já havia sido selecionado e configurado na validação antes do congelamento do roteador original, mas foi omitido do primeiro `final_test` por o runner isolado aceitar somente `validation`. A execução no teste foi feita posteriormente, sem alterar modelo, prompt, schema ou normalizador. Ela é uma extensão retrospectiva auditável, não deve ser rebatizada como braço originalmente pré-registrado.

O roteador H existente continua sendo **H-Qwen**, pois foi calibrado com características da saída do Qwen. Não se pode aplicar esse artefato ao Qianfan. Um eventual **H-Qianfan** exigirá calibração própria em `validation`, threshold novo e avaliação em um conjunto ainda não usado para selecionar a política.

## Artefatos

- Qianfan test: `../../../qianfan-ocr-comparison/runs/2026-08-23-qianfan-ocr-cord-test-n100-bf16/`;
- comparação: `../../../qianfan-ocr-comparison/runs/2026-08-23-three-model-final-report/three_model_final_comparison.json`;
- Qwen: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-s-n100/`;
- Gemini: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-always-l-n100/`.
