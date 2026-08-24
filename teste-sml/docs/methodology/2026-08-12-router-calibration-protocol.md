# Protocolo de calibração do roteador

## Status e separação

Até concluir este protocolo, o roteador é **heurístico**. Pesos e limiar são escolhidos exclusivamente em `router_calibration`; `final_test` não pode orientar score, prompt, regras ou limiar.

## Desfechos

- **accept_local correto:** saída local integralmente correta;
- **false accept:** roteador aceita local, mas o documento não é integralmente correto;
- **necessary escalation:** escala um caso local incorreto/irrecuperável;
- **unnecessary escalation:** escala um caso que C resolveria corretamente;
- **coverage:** proporção aceita localmente;
- **risk:** proporção de erros entre os aceitos localmente.

Produzir curva risk–coverage por limiar, com IC agrupado. O limiar operacional deve respeitar um limite de risco aprovado; esse limite ainda exige decisão do usuário/orientador.

## Baselines do roteamento

Comparar o roteador com:

1. `always_local`;
2. `always_external`/LLM-only, respeitando elegibilidade de egress;
3. `random_same_budget`, média de várias seeds, com a mesma taxa de escalonamento;
4. `oracle`, limite superior retrospectivo que escolhe a resposta correta e nunca representa política implantável.

## Recoverability

Antes de egress, classificar a falha:

- `recoverable_by_text_fallback`: evidência está no OCR, mas a extração local falhou;
- `requires_local_reocr_or_multimodal`: OCR vazio, truncado ou sem evidência presente na imagem;
- `requires_human_review`: imagem/documento ambíguo, ilegível ou regras de negócio não resolvem;
- `egress_blocked`: política proíbe transferência.

Casos sem evidência no OCR não podem ser enviados ao LLM textual como suposto reparo. A saída correta é re-OCR/multimodal local ou revisão humana.

## Congelamento e teste

Congelar versão do score, pesos, regras, limiar, normalizador e conjunto de calibração. No `final_test`, medir risk–coverage, false accepts, unnecessary escalations, qualidade final, custo e `no_external_transfer_rate` sem recalibração.

