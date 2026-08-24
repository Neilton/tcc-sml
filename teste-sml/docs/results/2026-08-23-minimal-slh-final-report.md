# Relatório final do caminho mínimo S-L-H

Data: 2026-08-23  
Dataset: CORD-v1, split oficial `test`, N=100  
Sample SHA-256: `dcef56bcad49a7a667adcf8458312dce5bce70e9f00314769bbcb2df15fd6e94`  
Estado: execução completa; avaliação confirmatória ainda limitada pela ausência de margem/poder ratificados pelo orientador

> **Extensão posterior:** Qianfan-OCR foi acrescentado como segundo braço local no mesmo `test` N=100, sem substituir S-Qwen. Obteve 42%, contra 53% do Gemini, diferença −11 p.p. e IC95% `[−20; −2]`. O relatório dos dois contrastes principais está em `2026-08-23-three-model-final-test.md`. H neste documento continua sendo H-Qwen.

## Desenho congelado

- **S:** Qwen3-VL-4B 4-bit, snapshot `24b9da6f9f8fddac102e2240fa0d073f98c65b75`, adapter DoRA SHA-256 `7060d937634296961e0ae0f5a7efc1faa0afed0301e9fc89d6bb5b2607e2cfc5`;
- **L:** `google/gemini-3.7-flash` via OpenRouter;
- **H:** aceitador logístico treinado somente na validação N=100, threshold de implantação `0,2599818946831821` congelado antes do teste;
- modalidade comum: imagem → JSON de total e itens, prompt e schema idênticos;
- falhas técnicas, JSON inválido e saída ausente permanecem no denominador.

H foi avaliado por replay offline pareado: o roteador tomou a decisão sem gold e, quando escolheu L, reutilizou a resposta externa real já coletada no braço `always-L`. Isso evita chamadas duplicadas e mantém a saída L exatamente pareada. Não é apresentado como execução online do tráfego H; o executor live existe no código, mas não foi usado no N=100 final.

## Resultado principal

| Métrica | S local | L externo | H híbrido | Oracle S/L |
|---|---:|---:|---:|---:|
| Documento integralmente correto | 32/100 (32%) | 53/100 (53%) | 53/100 (53%) | 57/100 (57%) |
| Total EM | 77/95 (81,1%) | 82/95 (86,3%) | 82/95 (86,3%) | — |
| Descrição EM | 169/251 (67,3%) | 211/251 (84,1%) | 211/251 (84,1%) | — |
| Quantidade EM | 195/220 (88,6%) | 197/220 (89,5%) | 197/220 (89,5%) | — |
| Valor EM | 201/246 (81,7%) | 228/246 (92,7%) | 228/246 (92,7%) | — |
| Falha técnica/parse | 0/100 | 2/100 | 2/100 | — |
| Mediana de geração | 31,69 s | 4,71 s | 4,71 s no replay | — |
| Máximo de geração | 183,81 s | 14,24 s | 14,24 s no replay | — |

S ficou 21 pontos percentuais abaixo de L. No bootstrap pareado com 10.000 reamostragens, `S−L = −0,21`, IC95% `[−0,31; −0,11]`. Portanto, os resultados rejeitam uma descrição informal de proximidade global neste teste; não constituem teste formal de não inferioridade porque a margem e o poder não foram ratificados antes da execução.

## Comparação pareada e complementaridade

| S × L | L correto | L incorreto | Total |
|---|---:|---:|---:|
| S correto | 28 | 4 | 32 |
| S incorreto | 25 | 43 | 68 |
| Total | 53 | 47 | 100 |

O oracle alcança 57% porque existem quatro documentos em que somente S acerta. Entretanto, L corrige 25 documentos em que S erra. A complementaridade é real, mas assimétrica: há apenas quatro oportunidades de preferir S por qualidade contra 25 oportunidades de preferir L.

## Roteador H

Na validação, o aceitador conservador reteve 1/100 documento local com risco seletivo 0% e qualidade híbrida de 63%. No teste, todos os 100 scores ficaram acima do threshold congelado. H escalou 100/100 documentos e se tornou exatamente `always-L`:

- qualidade H: 53%;
- cobertura local: 0%;
- `no_external_transfer_rate`: 0%;
- custo de API: US$ 0,086779875;
- economia de API frente a L: 0%;
- diferença H−L: 0, IC95% `[0; 0]`.

O resultado responde negativamente à hipótese de que features estruturais de uma única inferência seriam suficientes para roteamento seguro. Validade do JSON, presença de total e ausência de campos vazios eram quase constantes e não detectavam erro semântico. A implementação funcionou; o sinal não generalizou.

## Custo e cenário institucional

L consumiu 144.058 tokens de entrada e 17.471 de saída, com custo estimado de US$ 0,086779875, ou US$ 0,00086779875 por documento e US$ 0,001637356 por documento correto. Como H escalou todos os documentos, tem o mesmo custo de API e nenhuma retenção local no teste.

S teve custo de API zero e `no_external_transfer_rate=100%`, mas qualidade de 32% e mediana de 31,69 s na RTX 5060 Ti. Isso demonstra soberania operacional parcial e viabilidade técnica local, não equivalência de qualidade nem gratuidade: hardware, energia, amortização, capacidade, manutenção e revisão humana não foram convertidos em TCO.

Mantendo linearmente o mix de documentos, tokens e preço do `final_test`:

| Volume | S — API | L / H observado | Oracle contrafactual |
|---:|---:|---:|---:|
| 100 | US$ 0 | US$ 0,086779875 | US$ 0,0225105 |
| 10.000 | US$ 0 | US$ 8,68 | US$ 2,25 |
| 1.000.000 | US$ 0 | US$ 867,80 | US$ 225,11 |

O cenário do oracle não é uma economia alcançada: ele conhece o gold. O custo local de S também não é zero; apenas não foi convertido em dólares por ausência de medição completa de energia, amortização e operação.

## Conclusão das hipóteses mínimas

- **Qualidade local próxima de L:** não sustentada. S foi significativamente inferior na diferença pareada descritiva e no IC bootstrap.
- **Roteamento simples reduz custo preservando qualidade:** rejeitada neste desenho. H degenerou para `always-L` no teste.
- **Complementaridade S/L:** sustentada de forma limitada. O oracle melhora L de 53% para 57%, mas depende de informação indisponível em produção.
- **Valor do processamento local:** sustentado como capacidade operacional e opção de egress zero, mas condicionado a revisão/caso de uso compatível com 32% de completude integral.

O próximo trabalho cientificamente justificado não é ajustar retrospectivamente o threshold. É obter sinais de incerteza mais informativos — log-probabilidades, auto-consistência, representações internas ou verificador especializado — e repetir calibração/teste em novo split. Novos ajustes do modelo e TCO completo permanecem trabalhos futuros.

## Artefatos

- S: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-s-n100/`
- L: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-always-l-n100/`
- H: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-h-replay-n100/`
- router: `ocr-routing-poc/cord_pilot/runs/2026-08-23-router-calibration/frozen-router-final/`
- comparação e ICs: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/final_comparison.json`
- contingências: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/paired_contingency.json`
- tabela por documento: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/final_tables.csv`
- figuras: `ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/figures/`
