# TCC Confirmatory Experiment Completion Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produzir evidência confirmatória, pareada e reprodutível sobre qualidade, custo, latência, recursos, transferência externa e roteamento de R/B/C/L/D em extração estruturada de recibos.

**Architecture:** Um manifesto/gold congelado alimenta runners idênticos por braço no mesmo `final_test`. Um conjunto exclusivo `router_calibration` fixa o ponto de operação de D antes de abrir o teste final; logs append-only permitem recomputar métricas, estatística, TCO e figuras.

**Tech Stack:** Python 3, pytest, JSON Schema, PyArrow/Parquet, Pillow, Qwen3-VL/Transformers/PEFT/Unsloth, CUDA/NVML, Decimal, JSONL append-only e Markdown/DOCX.

## Global Constraints

- Projeto: `/home/neilton/dev/tcc-sml/teste-sml`; não usar Git/commits.
- Não executar API paga, OpenRouter, cloud, egress ou consultar/expor segredos sem nova autorização específica.
- Não alterar `data/raw`; derivados ficam em `ocr-routing-poc/cord_pilot/runs/` com diretório exclusivo por tentativa.
- Não usar `final_test` para prompt, normalização, schema, margem, threshold ou seleção de modelo.
- Falha, timeout, OOM, JSON inválido e saída parcial permanecem no denominador.
- Qualquer código novo segue TDD: teste RED, implementação mínima, PASS local determinístico.
- O piloto CORD-v1 N=5 é exploratório e não substitui nenhuma etapa abaixo.

## Estado de partida

- B e C executados em cinco documentos de `validation`: schema 5/5; documento integral 2/5; total 3/4 aplicável; descrição 6/8; quantidade B 6/8 e C 8/8; amount 7/8; ambos inventaram total no único caso não aplicável.
- Latência de geração observada: B mediana 9,93 s [6,52–15,45]; C 10,67 s [6,58–16,95]. É instrumentação sequencial, não benchmark.
- R, L, D, roteamento, TCO, energia e inferência estatística permanecem pendentes.
- Manifesto piloto: `ocr-routing-poc/cord_pilot/runs/2026-08-12-manifest/manifest.jsonl`; amostra: `validation-sample-n5.json`; nota: `docs/results/2026-08-12-cord-v1-exploratory-pilot.md`.

## Gate 0 — decisões humanas antes de implementação confirmatória

- [ ] **Registrar decisões em** `docs/methodology/confirmatory-decision-record.md` com responsável usuário+orientador, prazo antes da coleta oficial, evidência consultada e consequência:
  - Modalidade L: **opção 1** imagem multimodal, diretamente comparável a B/C; **opção 2** OCR/texto, exigindo braço B/C textual adicional. Sem escolha, L/D não podem ser comparados.
  - Modelo externo: slug, versão/snapshot, data, região, provider e política de retenção. Alias/preview não congelado reprova o gate.
  - Métrica primária: documento integralmente correto ou média ponderada de campos; publicar fórmula antes do poder estatístico.
  - “Próximo”: não-inferioridade ou equivalência; margem Δ numericamente justificada por custo do erro, literatura e revisão do orientador. Sem Δ, nenhuma alegação de proximidade.
  - LGPD/egress: base legal, minimização, controlador/operador/suboperador, transferência internacional, retenção/eliminação, ACL/criptografia e necessidade de RIPD. Sem aprovação, nenhum dado sai do ambiente local.
  - Orçamento: teto em BRL e USD, PTAX/data, tokens/documentos, retries e limite de desligamento.
  - População: recibos; fornecedores/templates incluídos, idiomas, qualidade e critérios de exclusão.
  - Adapter legado: **opção 1** braço de viabilidade rotulado legado; **opção 2** retrain OCR-específico com dados permitidos. Sem decisão, C não sustenta efeito causal.
- [ ] **Gate PASS:** registro assinado pelo usuário/orientador e hashificado; consequência de FAIL: permitir apenas preparação local, nunca coleta oficial.

## Task 1 — contrato de dados, gold e anotação

**Files:**
- Create: `docs/methodology/confirmatory-dataset-gold-protocol.md`
- Create: `ocr-routing-poc/cord_pilot/schemas/confirmatory_manifest.schema.json`
- Create: `ocr-routing-poc/cord_pilot/schemas/confirmatory_gold.schema.json`
- Test: `ocr-routing-poc/cord_pilot/tests/test_confirmatory_schemas.py`

**Interfaces:** `document_id`, hashes original/normalizado, `source`, `license`, `pii_class`, `merchant_id`, `template_id`, `scenario`, `split`, `gold_ref`, `annotation_status`.

- [ ] Escrever teste que rejeita licença/hash/split/gold ausentes e aceita somente `train|model_val|router_calibration|pilot|final_test`; rodar `python -m pytest ocr-routing-poc/cord_pilot/tests/test_confirmatory_schemas.py -v` e confirmar RED.
- [ ] Implementar schemas com `additionalProperties:false`, tipos/enum explícitos e `FormatChecker`; confirmar PASS.
- [ ] Documentar protocolo de dupla anotação com dois anotadores cegos, manual por campo, `not_applicable`, ambiguidade monetária com `raw_value`, adjudicação, concordância por campo, congelamento por hash e proibição de inventar gold.
- [ ] Registrar proveniência, CC BY 4.0/CORD quando aplicável, PII, licença de derivados, política de acesso e eliminação.
- [ ] **Gate PASS:** 100% dos registros validam; discordâncias adjudicadas; gold congelado. FAIL vira relatório e impede splits finais.

## Task 2 — deduplicação e splits agrupados sem vazamento

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/confirmatory_split.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_confirmatory_split.py`
- Produce: `ocr-routing-poc/cord_pilot/runs/confirmatory-freeze/dataset-manifest.jsonl`
- Produce: `ocr-routing-poc/cord_pilot/runs/confirmatory-freeze/split-audit.json`

**Interfaces:** `assign_grouped_splits(records, seed, proportions) -> list[dict]`; unidade de grupo `(merchant_id, template_id, duplicate_group_id)`.

- [ ] Testar RED para hash overlap, grupo dividido e IDs duplicados.
- [ ] Implementar ordenação estável por SHA-256, agrupamento e relatório de contagens/cobertura; rodar PASS.
- [ ] Congelar `train`, `model_val`, `router_calibration`, `pilot`, `final_test`; avaliar separadamente templates conhecidos e não vistos.
- [ ] Auditar zero leakage por hash, documento original, fornecedor e template; hashificar manifesto/código/config.
- [ ] **Gate PASS:** zero leakage e população/slices mínimos definidos no Gate 0. Não abrir `final_test` ainda.

## Task 3 — catálogo de cenários e poder amostral

**Files:**
- Create: `docs/methodology/confirmatory-scenarios-and-power.md`
- Create: `ocr-routing-poc/cord_pilot/config/confirmatory_slices.json`
- Produce: `ocr-routing-poc/cord_pilot/runs/confirmatory-freeze/power-analysis.json`

- [ ] Definir slices: in-distribution normal; baixa qualidade/difícil; OOD/template novo; campo ausente; moeda ambígua; itens repetidos; irrecuperável para re-OCR/revisão humana.
- [ ] Calcular tamanho amostral pareado a partir da métrica e Δ decididas, taxa de discordância piloto e poder/alfa aprovados; registrar fórmula, software e sensibilidade, sem escolher Δ retrospectivamente.
- [ ] **Gate PASS:** `final_test` atende poder e cobertura de slices; FAIL exige ampliar dados ou reduzir a pergunta, nunca alterar Δ para caber na amostra.

## Task 4 — contrato comum dos braços R/B/C/L/D

**Files:**
- Create: `ocr-routing-poc/cord_pilot/config/confirmatory_common.json`
- Create: `ocr-routing-poc/cord_pilot/config/arms/{R,B,C,L,D}.json`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/arm_contract.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_arm_contract.py`

- [ ] Testar RED quando braços divergem indevidamente em entrada, schema, normalizador, prompt, `max_new_tokens`, retries, repair ou versão.
- [ ] Implementar `validate_arm_comparability(configs) -> ComparisonAudit` e confirmar PASS.
- [ ] Fixar: R OCR+regras; B VLM base; C mesmo VLM+adapter; L LLM-only em todo `final_test`; D C→validação/score→L/revisão. Todos produzem o mesmo schema confirmatório.
- [ ] Registrar processor, tokenizer/chat template, prompt, schema, parâmetros, dtype/quantização, attempts/retries/repair, snapshots e hashes. Se a modalidade L for textual, criar B/C textuais equivalentes e separar a análise multimodal.
- [ ] **Gate PASS:** auditoria de comparabilidade sem divergência não justificada.

## Task 5 — telemetria append-only e runner batch retomável

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/confirmatory_audit.py`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/confirmatory_batch.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_confirmatory_audit.py`

**Interfaces:** `create_attempt(run_root, attempt_id)` usa criação exclusiva; `append_document_result(record)` faz escrita atômica; `resume(manifest, run)` não duplica documento×braço.

- [ ] Testar RED para sobrescrita, colisão, JSONL parcial, resume e secret keys.
- [ ] Implementar diretório único, fsync/rename atômico e índice documento×braço; confirmar PASS.
- [ ] Registrar comando, cwd, exit code, timestamps UTC, outputs bruto/normalizado, erros, retries, custo faturado e hashes de dados/modelo/adapter/prompt/schema/código/config/ambiente; flags offline/egress e memória.
- [ ] **Gate PASS:** crash/restart preserva todas as linhas válidas e não sobrescreve tentativa.

## Task 6 — protocolo de latência, VRAM e energia

**Files:**
- Create: `docs/methodology/confirmatory-performance-protocol.md`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/performance.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_performance.py`

- [ ] Definir warm-up, número de repetições decidido no Gate 0, ordem contrabalanceada, cold/warm load, p50/p95, sincronização CUDA e falhas no denominador.
- [ ] Medir torch allocated/reserved e NVML; energia via NVML quando disponível, senão estimativa rotulada com método/limite. Nunca chamar estimativa de medição.
- [ ] Testar agregação determinística com fixtures e confirmar PASS.
- [ ] **Gate PASS:** protocolo idêntico entre braços locais; latência instrumentada separada de benchmark confirmatório.

## Task 7 — braço R e validação local dos runners

**Files:**
- Create/Modify: `ocr-routing-poc/cord_pilot/src/cord_pilot/arms/rules.py`
- Test: `ocr-routing-poc/cord_pilot/tests/arms/test_rules.py`

- [ ] Congelar OCR, versão, parâmetros e regras; testar campo ausente, moeda ambígua, itens repetidos, OCR vazio/truncado e prompt injection como dado.
- [ ] Executar apenas `pilot`, nunca `final_test`; registrar failures.
- [ ] **Gate PASS:** schema/telemetria completos e nenhuma seleção baseada em `final_test`.

## Task 8 — B/C locais e decisão do adapter

**Files:**
- Modify: `ocr-routing-poc/cord_pilot/src/cord_pilot/real_runtime.py`
- Test: `ocr-routing-poc/cord_pilot/tests/arms/test_local_vlm.py`
- Optional only after Gate 0 choice: `ocr-routing-poc/cord_pilot/config/train_ocr_qlora.json`

- [ ] TDD para snapshot/device/offload e igualdade B/C de processor/prompt/parâmetros.
- [ ] Se retrain aprovado, treinar apenas com `train`, selecionar em `model_val`, registrar tempo/VRAM/energia/custo e baixar adapter/config/métricas; reconhecer exposição cloud. Sem autorização cloud, permanecer local.
- [ ] Executar `pilot`; investigar regressões B→C sem consultar `final_test`.
- [ ] **Gate PASS:** runtime reproduzível e classificação do adapter explícita.

## Task 9 — autorização opt-in e braço L

**Files:**
- Create: `docs/methodology/external-run-authorization.md`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/arms/llm.py`
- Test: `ocr-routing-poc/cord_pilot/tests/arms/test_llm_contract.py`

- [ ] Preparar comando opt-in sem executar: `python -m cord_pilot.confirmatory_batch --arm L --split pilot --authorization docs/methodology/external-run-authorization.md`.
- [ ] Exigir autorização nova contendo orçamento, slug/snapshot/data/região, egress/LGPD e nomes de variáveis presentes; nunca registrar valores de segredos.
- [ ] Testar localmente, com fixtures, 401/429/5xx/timeout/parcial/custo ausente e retries congelados.
- [ ] Após autorização, executar `pilot`; abortar automaticamente ao teto de custo.
- [ ] **Gate PASS:** comparabilidade e usage accounting completos. Sem autorização, L/D ficam bloqueados legitimamente.

## Task 10 — roteador calibrado e baselines

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/router.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_router.py`
- Produce: `ocr-routing-poc/cord_pilot/runs/router-freeze/router-config.json`

- [ ] Definir score de confiança usando apenas sinais disponíveis antes do gold final; calibrar em `router_calibration`.
- [ ] Selecionar threshold/ponto de operação por orçamento/risco do Gate 0; nenhum threshold universal.
- [ ] Implementar baselines always-local, always-LLM, random same-budget e oracle somente como teto; encaminhar irrecuperáveis a re-OCR/revisão humana.
- [ ] Congelar hash do roteador antes do `final_test`; reportar risk-coverage, false accept e unnecessary escalation.
- [ ] **Gate PASS:** configuração imutável e independente do teste final.

## Gate 1 — autorização para abrir final_test

- [ ] Confirmar Gates 0–10 PASS; gold/splits/configs/prompts/modelos/router hashes congelados; poder suficiente; orçamento e LGPD autorizados; pilotos sem falha sistêmica.
- [ ] Proibir abertura se qualquer artefato mudar após inspeção do teste, se houver leakage ou se L não cobrir todo o conjunto.
- [ ] Registrar decisão e timestamp em `runs/confirmatory-freeze/final-test-open.json`.

## Task 11 — execução pareada final R/B/C/L/D

- [ ] Executar todos os braços no mesmo `final_test`, com ordem contrabalanceada e manifests congelados.
- [ ] Não excluir OOM, timeout, JSON inválido ou custo ausente; pausar diante de corrupção, egress não autorizado ou budget stop.
- [ ] Validar completude documento×braço e hashes; qualquer repetição deve ter motivo e attempt novo.
- [ ] **Gate PASS:** matriz completa e auditável; FAIL permanece resultado ou exige repetição integral pré-especificada, nunca cherry-picking.

## Task 12 — métricas, estatística e análise de erros

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/confirmatory_metrics.py`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/confirmatory_statistics.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_confirmatory_metrics.py`
- Produce: `results/confirmatory/{per_document,aggregate,statistics,error_taxonomy}.json`

- [ ] TDD para exact match normalizado por campo, macro-F1 somente aplicável, documento integral, alucinação em ausente e falhas no denominador.
- [ ] Calcular custo total e por documento correto; load/p50/p95; VRAM; energia medida/estimada; egress bytes, `no_external_transfer_rate`, taxa de revisão humana; risk-coverage/false accept/escalation.
- [ ] IC e bootstrap pareado agrupado por fornecedor/template; testes pareados; não-inferioridade/equivalência somente com Δ pré-registrado; múltiplas comparações corrigidas; sensibilidade a failures, templates e moeda.
- [ ] Analisar slices/cenários, discordância dos anotadores, erros irrecuperáveis, regressões B→C e roteamento incorreto.
- [ ] **Gate PASS:** resultados recomputáveis dos logs e revisão estatística independente. Sem isso, não redigir conclusão.

## Task 13 — produtos, capítulos e defesa

**Files/Products:**
- Create: `docs/results/confirmatory-results.md`
- Modify copy only: capítulo 4/5 do DOCX versionado
- Create: `docs/reproducibility/confirmatory-appendix.md`
- Produce: `results/confirmatory/figures/` e `defense/confirmatory-package/`

- [ ] Gerar tabelas SLM×LLM com N/denominadores/IC; curvas cost-quality e risk-coverage; custo/latência/VRAM/energia/egress; matriz cenário×braço.
- [ ] Atualizar capítulos 4/5 somente com resultados observados; separar hipótese, protocolo e evidência; documentar limites, failures e validade externa.
- [ ] Empacotar manifestos/gold congelado, configs, resultados pareados, audit logs, hashes, ambiente, estatística e roteiro de defesa.
- [ ] **Gate PASS:** nenhuma conclusão excede a população, modalidade, modelos e hardware estudados.

## Cronograma e caminho crítico

| Fase | Duração estimada | Dependência | Paralelização segura | Produto |
|---|---:|---|---|---|
| Gate 0 | 2–5 dias | usuário/orientador | LGPD e estatística em paralelo | decisões assinadas |
| Dados/gold/splits | 1–3 semanas | Gate 0 população | anotação e engenharia, sem compartilhar test | gold/manifests |
| Poder/contratos/telemetria | 3–6 dias | protocolo de dados | código e revisão metodológica | configs/runners |
| Pilotos R/B/C | 2–4 dias | runners | braços sequenciais na GPU | pilotos locais |
| Autorização + piloto L/D | 2–5 dias | LGPD/orçamento | testes locais antes da autorização | L/router freeze |
| Final test | 2–4 dias | Gate 1 | análise bloqueada até fechar execução | matriz pareada |
| Estatística/erros | 4–7 dias | final test | estatística e taxonomia em paralelo | resultados |
| Redação/defesa | 4–7 dias | Gate estatístico | figuras e apêndice em paralelo | TCC/pacote |

**Rota mínima confirmatória:** recibos, modalidade imagem para B/C/L, R/B/C/L no mesmo final_test; métrica/Δ/poder pré-registrados; custo/latência/egress; D pode ser reportado como extensão se o roteador não estiver pronto, sem alegar benefício de cascata.

**Rota completa/publicável:** rota mínima + retrain OCR-específico, D calibrado, revisão humana/re-OCR, templates não vistos, energia, TCO por três infraestruturas e análise robusta agrupada.

## Checklist de alegações finais

- [ ] **Viabilidade operacional:** execução reproduzível, schema/logs completos, failures reportadas; o N=5 já sustenta apenas esta afirmação preliminar.
- [ ] **Proximidade SLM/LLM:** L cobre todo final_test; comparabilidade, métrica, Δ, poder, IC e teste pareado PASS.
- [ ] **Benefício do roteamento:** D supera baselines relevantes em curva qualidade–custo/risk-coverage sob orçamento; falsos aceites e revisão humana reportados.
- [ ] **Custo/egress:** custo por documento correto, energia/TCO, bytes e `no_external_transfer_rate` medidos com política autorizada; não confundir local com conformidade.
- [ ] **Limites de validade:** população, templates, modalidade, modelo/snapshot, adapter, contaminação, anotação, hardware, falhas e transferência para outros domínios explicitados.
- [ ] Se qualquer item falhar, redigir a falha como resultado e restringir a conclusão; não ocultar, excluir ou redefinir a hipótese após o teste.

## Comandos de verificação e handoff

```bash
cd /home/neilton/dev/tcc-sml/teste-sml
python -m pytest ocr-routing-poc/cord_pilot/tests -q
python -m cord_pilot.confirmatory_split --manifest ocr-routing-poc/cord_pilot/runs/confirmatory-freeze/dataset-manifest.jsonl --audit
python -m cord_pilot.confirmatory_batch --arm R --split pilot
python -m cord_pilot.confirmatory_batch --arm B --split pilot
python -m cord_pilot.confirmatory_batch --arm C --split pilot
```

Os comandos L/D e `final_test` são deliberadamente opt-in e só podem ser executados após os gates e autorizações correspondentes. O handoff deve entregar hashes, saídas dos testes, registro dos gates, caminhos de runs e bloqueios remanescentes.
