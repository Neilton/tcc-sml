# Minimal S-L-H TCC Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fechar o caminho crítico do TCC com três papéis comparáveis — S local, L em nuvem e H com roteamento seletivo — produzindo evidência suficiente para responder se a escalada ocorre nos documentos em que o modelo maior agrega qualidade.

**Architecture:** O braço S executa o melhor candidato local já observado, Qwen3-VL-4B 4-bit com adapter DoRA, e produz JSON sob o contrato CORD congelado. Um roteador calibrado fora do teste calcula sinais estruturais/complexidade da saída S e decide entre aceitar localmente ou escalar ao Gemini 3.7 Flash. O braço L é executado como `always-L`; H foi avaliado por replay pareado das respostas reais de L, sem nova chamada quando a mesma resposta já havia sido coletada. Nos artefatos históricos, o adapter DoRA usa o rótulo de run `D`; esse identificador não nomeia o híbrido.

**Tech Stack:** Python 3.12 no `.venv` de `teste-sml`, `pyarrow`, `jsonschema`, `pytest`, Qwen3-VL 4-bit em CUDA, OpenRouter, `scikit-learn` para o classificador de roteamento e `matplotlib` para as figuras finais.

**Spec:** `teste-sml/docs/methodology/2026-08-12-router-calibration-protocol.md`, `teste-sml/docs/superpowers/specs/2026-08-12-ocr-routing-poc-design.md` e `tcc.md`.

## Global Constraints

- O escopo mínimo é S × L × H; H3, novo QLoRA/DoRA, R, energia sofisticada, TCO completo, múltiplos domínios e múltiplos LLMs ficam fora do caminho crítico.
- S é `unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit`, snapshot `24b9da6f9f8fddac102e2240fa0d073f98c65b75`, com adapter `qwen3-vl-cord-v1-total-items-all796-dora`, SHA-256 `7060d937634296961e0ae0f5a7efc1faa0afed0301e9fc89d6bb5b2607e2cfc5`.
- L é `google/gemini-3.7-flash` via OpenRouter, com a mesma imagem, prompt, schema e `max_tokens=512` usados no braço comparável.
- A calibração usa somente a validação oficial; o `final_test` é o split oficial `test` de 100 documentos e permanece fechado até o roteador estar congelado.
- A modalidade é imagem → JSON para S, L e H. Não será introduzido OCR textual nesta rota mínima.
- Nenhum parser, adapter ou roteador pode inventar, somar ou reparar campos ausentes; falha permanece no denominador.
- `document_complete_rate` é a métrica primária; qualidade por campo, schema, falha, latência, custo e egress são métricas secundárias/guardrails.
- O limiar inicial recomendado é `Q_min = 95%` da qualidade `always-L` observada na calibração, arredondada para baixo a duas casas decimais, com risco seletivo aceito de no máximo 10%. Esses valores são provisórios até ratificação do orientador; qualquer alteração deve ser registrada antes de abrir o `final_test`.
- A chave OpenRouter permanece somente no ambiente (`OPENROUTER_API_KEY`) e nunca aparece em logs, artefatos ou documentação.

## Estado de execução em 23 de agosto de 2026

| Tarefa | Estado | Evidência/limite |
|---|---|---|
| 1. congelar escopo | concluída | documento de congelamento e hashes preservados |
| 2. generalizar splits | concluída | runners aceitam `validation` e `test`; testes verdes |
| 3. executar S e L | concluída com nomenclatura S | validação e teste N=100 pareados |
| 4. features e oracle | concluída | features sem gold e labels somente na calibração |
| 5. calibrar/congelar H | concluída | threshold congelado antes do teste |
| 6. avaliar H | concluída por replay | 100/100 rotas para L; execução online N=100 não realizada |
| 7. métricas e curvas | concluída | bootstrap 10.000, tabelas e três figuras |
| 8. incorporar ao TCC | parcial | conteúdo/resultados/atlas concluídos; referências, template, declaração e PDF pendentes |

O checklist operacional atualizado é `docs/reviews/2026-08-23-submission-readiness-checklist.md`. As caixas abaixo preservam o roteiro original e não substituem essa reavaliação.

---

### Task 1: Congelar o escopo e auditar os artefatos existentes

**Files:**
- Create: `teste-sml/docs/results/2026-08-23-minimal-slh-scope-freeze.md`
- Modify: `tcc.md:1-80` somente se o texto ainda declarar H3 como parte do caminho crítico
- Read: `teste-sml/docs/methodology/2026-08-12-router-calibration-protocol.md`
- Read: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-17-pilot-validation-n100/B-results.json`
- Read: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini37-validation-n100/L-results.json`

**Interfaces:**
- Consumes: manifests, hashes, métricas e resultados já produzidos.
- Produces: decisão congelada sobre S, L, H, splits, métrica primária e critérios de aceite.

- [x] **Step 1: Confirmar os pares existentes** — os runs DoRA e Gemini 3.7 têm os mesmos 100 documentos e hashes de sample, manifesto, prompt e schema.
- [x] **Step 2: Registrar o contrato** — modelo S, modelo L, modalidade imagem-only, prompt, schema, geração e política de falhas foram registrados.
- [x] **Step 3: Retirar H3 do caminho crítico** — novo QLoRA/DoRA, R, energia, TCO sofisticado, múltiplos domínios e múltiplos LLMs foram mantidos como extensões.
- [x] **Step 4: Fixar o critério técnico provisório** — `document_complete_rate` é primária; `Q_min=95%` de `always-L` e risco seletivo máximo de 10% aguardam ratificação do orientador.
- [x] **Step 5: Escrever a decisão** — hashes, custos, política de egress, cenário e limites foram salvos em `2026-08-23-minimal-slh-scope-freeze.md`.
- [ ] **Step 6: Verificar o gate** — não abrir o split oficial `test` enquanto esse documento não estiver completo e revisado.

### Task 2: Generalizar o runner para validação e teste oficial

**Files:**
- Modify: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/sample.py`
- Modify: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/local_pilot.py`
- Modify: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/openrouter_pilot.py`
- Modify: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_sample.py`
- Modify: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_local_pilot.py`
- Modify: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_openrouter_pilot.py`

**Interfaces:**
- Consumes: `manifest.jsonl` com `original_split` e locators Parquet.
- Produces: `freeze_sample(manifest_path, output_path, size, seed, split)`, `load_sample_documents(..., expected_split=None)` e CLIs com `--split {validation,test}`.

- [ ] **Step 1: Escrever testes de split** — provar que uma amostra `test` contém somente `original_split=test`, rejeita documento de validation e preserva a ordem determinada por `sha256(str(seed)+document_id)`.
- [ ] **Step 2: Executar os testes em vermelho** — rodar `cd /home/neilton/dev/tcc-sml/teste-sml && .venv/bin/python -m pytest ocr-routing-poc/cord_pilot/tests/test_sample.py ocr-routing-poc/cord_pilot/tests/test_local_pilot.py -q`; os novos testes devem falhar antes da implementação.
- [ ] **Step 3: Implementar `freeze_sample`** — parametrizar o split, manter `freeze_validation_sample` como wrapper compatível e gravar `split`, `size`, `seed`, algoritmo e `sample_sha256`.
- [ ] **Step 4: Implementar validação de split** — fazer `load_sample_documents` ler o split do sample e rejeitar qualquer linha fora dele; remover o literal que aceita somente validation.
- [ ] **Step 5: Expor `--split` nas CLIs** — permitir criar e consumir amostra oficial `test` sem alterar o manifesto bruto.
- [ ] **Step 6: Executar os testes em verde** — rodar a suíte específica e depois `cd /home/neilton/dev/tcc-sml/teste-sml && .venv/bin/python -m pytest ocr-routing-poc/cord_pilot/tests -q`.
- [ ] **Step 7: Materializar os dois samples** — criar `runs/2026-08-23-router-calibration-validation-n100/validation-sample.json` e `runs/2026-08-23-final-test-test-n100/test-sample.json`; registrar hashes sem abrir o conteúdo do teste para seleção.

### Task 3: Executar e validar B e L na calibração e no final_test

**Files:**
- Create: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-router-calibration-validation-n100/`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-test-n100/`
- Modify: nenhum código, salvo correção coberta pela Task 2

**Interfaces:**
- Consumes: samples congelados, manifesto, snapshot local, prompt/schema e `OPENROUTER_API_KEY`.
- Produces: B/L predictions, metadata, metrics, custos, latências e hashes pareados para calibração e teste.

- [ ] **Step 1: Rodar B na validation** — executar `cd /home/neilton/dev/tcc-sml/teste-sml && PYTHONPATH=ocr-routing-poc/cord_pilot/src .venv/bin/python -m cord_pilot.local_pilot --arm B --split validation --size 100 --seed 20260823 --run-id 2026-08-23-router-calibration-validation-n100 --project-root .`.
- [ ] **Step 2: Rodar L na mesma validation** — executar `cd /home/neilton/dev/tcc-sml/teste-sml && PYTHONPATH=ocr-routing-poc/cord_pilot/src .venv/bin/python -m cord_pilot.openrouter_pilot --run-id 2026-08-23-router-calibration-validation-n100 --sample-path ocr-routing-poc/cord_pilot/runs/2026-08-23-router-calibration-validation-n100/validation-sample.json --model google/gemini-3.7-flash --max-tokens 512`.
- [ ] **Step 3: Validar a calibração** — confirmar que B e L têm os mesmos 100 `document_id`, hashes de manifesto/prompt/schema e nenhuma chave nos JSONs.
- [ ] **Step 4: Rodar B no final_test** — executar o mesmo comando B com `--split test`, `--run-id 2026-08-23-final-test-test-n100` e o sample `test-sample.json`; não calcular tuning a partir das métricas resultantes.
- [ ] **Step 5: Guardar o B final fechado** — calcular apenas hashes e validar completude; o conteúdo gold do test não será usado até o roteador estar congelado.
- [ ] **Step 6: Rodar L always-L no final_test somente após a calibração** — usar o mesmo comando OpenRouter com o sample test e `--run-id 2026-08-23-final-test-always-l-n100`; este braço mede o teto de qualidade/custo, mas não orienta o roteador.
- [ ] **Step 7: Reconciliar falhas** — qualquer timeout, API error, invalid JSON, OOM ou output ausente permanece no denominador e deve aparecer no relatório de execução.

### Task 4: Implementar o oracle e os sinais observáveis do roteador

**Files:**
- Create: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/router.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_router.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/scripts/build_router_dataset.py`

**Interfaces:**
- Consumes: `B-results.json`, `L-results.json`, sample/manifest e imagens do documento.
- Produces: `build_features(prediction) -> dict[str, float]`, `build_oracle_label(local_row, external_row) -> int` e dataset tabular com `document_id`, features, label e hashes de origem.

- [ ] **Step 1: Escrever testes de features** — verificar features sem gold: status/schema B, presença de total, quantidade prevista de itens, quantidade de valores, consistência numérica entre total e itens quando parseável, largura/altura/aspect ratio da imagem e indicador de campo ausente.
- [ ] **Step 2: Escrever testes do oracle** — retornar `1` somente quando `document_complete` do L for verdadeiro e o de B for falso; retornar `0` para empate, ambos corretos ou ambos incorretos.
- [ ] **Step 3: Executar testes em vermelho** — rodar `.venv/bin/python -m pytest ocr-routing-poc/cord_pilot/tests/test_router.py -q`.
- [ ] **Step 4: Implementar as features** — extrair exclusivamente dados disponíveis antes do gold; nunca usar `provenance.gold` para a decisão do roteador.
- [ ] **Step 5: Implementar o oracle retrospectivo** — usar gold somente na construção do rótulo de calibração e marcar o artefato como `oracle_analysis_only`.
- [ ] **Step 6: Gerar o dataset de calibração** — salvar `router_calibration_dataset.jsonl` com `feature_schema`, hashes B/L, sample hash e distribuição das classes.
- [ ] **Step 7: Executar testes em verde** — confirmar que a remoção do gold das features não altera o label nem causa leakage.

### Task 5: Treinar, calibrar e congelar o roteador

**Files:**
- Create: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/router_model.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_router_model.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/scripts/calibrate_router.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-router-calibration/`

**Interfaces:**
- Consumes: dataset produzido pela Task 4.
- Produces: `router.joblib`, `router_config.json`, `threshold_sweep.json`, `router_calibration_metrics.json` e `router_manifest.json`.

- [ ] **Step 1: Escrever testes do modelo** — verificar treino determinístico com `random_state=20260823`, probabilidade entre 0 e 1 e rejeição de dataset sem as duas classes do oracle.
- [ ] **Step 2: Implementar o baseline de complexidade** — usar somente item-count previsto, dimensões/aspect ratio e validade estrutural; não usar quantidade de itens do gold.
- [ ] **Step 3: Implementar regressão logística** — normalizar features numéricas, guardar `feature_names`, scaler, coeficientes e seed no artefato.
- [ ] **Step 4: Implementar `select_threshold`** — varrer thresholds de 0,00 a 1,00 em passos de 0,01 e escolher o menor custo de escalada que atinja `Q_min` e risco seletivo ≤ 0,10 na partição de calibração.
- [ ] **Step 5: Comparar os baselines** — calcular `always_local`, `always_L`, `random_same_budget`, complexidade, regressão logística e `oracle`; random deve usar as seeds 20260823, 20260824 e 20260825.
- [ ] **Step 6: Congelar o artefato** — gravar threshold, pesos, seeds, Q_min, risco máximo, hashes e timestamp; nenhum valor do `final_test` pode entrar no arquivo.
- [ ] **Step 7: Executar testes em verde** — rodar `.venv/bin/python -m pytest ocr-routing-poc/cord_pilot/tests/test_router_model.py -q` e auditar o JSON com `rg -n -i "api_key|secret|token"` sem expor valores sensíveis.

### Task 6: Executar D com escalada real e medir orçamento

**Files:**
- Create: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/dynamic_router.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_dynamic_router.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/scripts/run_dynamic_router.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-final-test-router-d-n100/`

**Interfaces:**
- Consumes: B final fechado, `router.joblib`/config congelados, sample test e API L.
- Produces: `D-results.json`, `D-metrics.json`, `D-metadata.json`, `routing_decisions.jsonl` e custos reais por chamada.

- [ ] **Step 1: Escrever testes de decisão** — verificar `local` quando score atende threshold, `LLM` quando score não atende e egress é permitido, e `human` quando gate falha ou egress é proibido.
- [ ] **Step 2: Implementar o executor externo unitário** — reutilizar o contrato de `openrouter_pilot.py`, mas expor uma função para processar um documento por vez e registrar somente modelo, tokens, custo e latência.
- [ ] **Step 3: Implementar o roteador dinâmico** — calcular features do B, carregar artefato congelado, tomar decisão sem gold e chamar L somente para `route=LLM`.
- [ ] **Step 4: Preservar a proveniência** — cada decisão deve conter `document_id`, score, threshold, features, rota, motivo, timestamp, custo, latência e hash do artefato do roteador.
- [ ] **Step 5: Executar smoke N=5** — usar cinco documentos da validation, sem alterar o artefato; verificar que a rota e o JSON combinado são determinísticos sob o mesmo input.
- [ ] **Step 6: Executar D no test N=100** — rodar somente após o smoke e após congelar o router; chamadas externas devem ocorrer apenas nos documentos classificados como L.
- [ ] **Step 7: Reconciliar D** — garantir que cada documento tenha exatamente uma saída final B ou L, que a taxa de escalada coincida com as decisões e que todos os erros estejam no denominador.

### Task 7: Calcular métricas pareadas, oracle e curvas

**Files:**
- Create: `teste-sml/ocr-routing-poc/cord_pilot/src/cord_pilot/router_metrics.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/tests/test_router_metrics.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/scripts/report_router_results.py`
- Create: `teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/`

**Interfaces:**
- Consumes: B/L/D final, calibration artifacts, API usage metadata e métricas existentes.
- Produces: `final_comparison.json`, `paired_contingency.json`, `risk_coverage.csv`, `quality_cost.csv`, `latency_vram.csv`, `final_tables.csv` e PNGs das figuras.

- [ ] **Step 1: Escrever testes de métricas** — validar `coverage`, `selective_risk`, `false_accept_rate`, `unnecessary_escalation_rate`, `quality_gain_recovered`, custo por documento e custo por documento correto em fixtures pequenas.
- [ ] **Step 2: Implementar a tabela pareada** — alinhar por `document_id` B/L/D e calcular `document_complete`, campos, falhas, latência, tokens, custo e egress.
- [ ] **Step 3: Implementar o oracle** — calcular a curva superior selecionando L somente quando L supera B; não apresentá-la como política implantável.
- [ ] **Step 4: Implementar intervalos** — usar bootstrap pareado com `random_state=20260823` e 10.000 reamostragens para diferenças B-L, D-L e D-B; reportar IC95%.
- [ ] **Step 5: Implementar as curvas** — gerar risk×coverage, quality×cloud-calls, quality×cost e fallback×quality com dados observados, sem números hipotéticos.
- [ ] **Step 6: Auditar os números** — reconciliar os totais dos CSV/PNG com os JSONs-fonte e registrar qualquer documento divergente no atlas de erros.
- [ ] **Step 7: Executar todos os testes** — rodar `.venv/bin/python -m pytest ocr-routing-poc/cord_pilot/tests -q`; esperado: toda a suíte verde.

### Task 8: Incorporar resultados ao TCC e fechar a Definition of Done

**Files:**
- Modify: `tcc.md`
- Create: `teste-sml/docs/results/2026-08-23-minimal-bld-final-report.md`
- Modify: `teste-sml/docs/case-studies/2026-08-22-cord-v1-qwen3vl-vs-gemini37.md`
- Modify: `teste-sml/docs/reviews/2026-08-12-pre-banca-perguntas-em-aberto.md`
- Create: `teste-sml/docs/reviews/2026-08-23-submission-readiness-checklist.md`

**Interfaces:**
- Consumes: relatório final, tabelas, figuras, atlas de erros, hashes e definição de escopo.
- Produces: capítulos com resultados reais, resumo/abstract coerentes e checklist de submissão auditável.

- [ ] **Step 1: Atualizar resultados** — substituir a predominância de protocolo futuro pelos resultados B/L/D, mantendo o piloto N=5 como contexto e separando validação de final_test.
- [ ] **Step 2: Atualizar discussão** — responder H1/H2 como `aceita`, `rejeitada` ou `inconclusiva` conforme IC/margem, sem transformar ausência de significância em equivalência.
- [ ] **Step 3: Inserir o atlas de erros** — mostrar pelo menos exemplos de descrição, total, item adicional, schema inválido, falso aceite e escalada desnecessária.
- [ ] **Step 4: Inserir figuras** — adicionar risk×coverage, quality×cost, fallback×quality, latência/VRAM e matriz pareada SLM×LLM; cada figura deve ter fonte e denominador.
- [ ] **Step 5: Atualizar resumo e abstract** — usar somente números finais confirmados e declarar o escopo B/L/D, CORD-v1 e limitações.
- [ ] **Step 6: Auditar referências** — conferir RouteLLM, Semantic Uncertainty, FrugalGPT, QLoRA, LoRA, CORD, Qwen e todas as fontes efetivamente citadas no texto.
- [ ] **Step 7: Fechar elementos institucionais** — incluir declaração oficial de IA, aplicar template MBA/USP, corrigir sumário, lista de figuras e lista de tabelas.
- [ ] **Step 8: Renderizar e inspecionar** — gerar PDF pelo template final e inspecionar página por página; corrigir qualquer quebra, tabela, legenda, referência ou página em branco antes de marcar pronto.
- [ ] **Step 9: Marcar Definition of Done** — somente marcar submissão pronta quando escopo, contrato, final_test, L, B, oracle, router, D, métricas, ICs, atlas, figuras, texto, referências, declaração, template e PDF estiverem verdes.

## Definition of Done consolidada

- [ ] Escopo B × L × D congelado e H3 fora do caminho crítico.
- [ ] Prompt, schema, normalizador, snapshots, geração e modalidade congelados.
- [ ] Validation usada para oracle/calibração; official test N=100 usado somente após o router congelado.
- [ ] B e L executados sobre a mesma amostra e com hashes pareados.
- [ ] Oracle calculado apenas como teto analítico.
- [ ] Baselines `always-local`, `always-L`, `random_same_budget`, complexidade e regressão logística calculados.
- [ ] Router calibrado fora do final_test com threshold, Q_min e risco registrados.
- [ ] D executado com escalada real somente nos documentos selecionados.
- [ ] Qualidade, cobertura, risco, custo, latência, VRAM, egress e falhas calculados.
- [ ] IC95% e análise pareada produzidos.
- [ ] Atlas de erros e figuras finais produzidos a partir dos artefatos reais.
- [ ] H1 e H2 respondidas explicitamente no TCC.
- [ ] Resumo, abstract, referências, declaração de IA, template, sumário, figuras, tabelas e PDF revisados.

## Fora do caminho crítico

Novo QLoRA/DoRA, R OCR+regras, energia medida, TCO sofisticado, SROIE/InvoicesReceiptsPT/ClinOCR, Qwen3-VL-8B, GLM-OCR, PaddleOCR-VL, Gemini adicionais e modelos alternativos permanecem registrados como extensões ou trabalhos futuros. Eles não devem bloquear a submissão da rota B × L × D.
