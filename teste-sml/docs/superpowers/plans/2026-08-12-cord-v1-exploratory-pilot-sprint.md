# CORD-v1 Exploratory Pilot Sprint Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Deadline:** 2026-08-16  
**Goal:** Produzir uma primeira evidência local, pequena e rastreável para extração de `total + items/menu` em recibos CORD-v1, explicitamente como piloto exploratório/preliminar e sem API, egress ou inferência de não inferioridade.

**Architecture:** Um módulo isolado em `ocr-routing-poc/cord_pilot/` lê os Parquets brutos sem modificá-los, materializa somente derivados versionados, normaliza o gold CORD para um contrato provisório e executa braços locais sobre uma amostra congelada. Manifestos, preflight, predições e métricas preservam hash, split original, exclusões e falhas no denominador.

**Tech Stack:** Python 3.12 do `.venv`, PyArrow, Pillow, jsonschema, pytest, hashlib, JSON/JSONL; Transformers/PEFT/PyTorch CUDA somente no checkpoint C.

## Global Constraints

- Fonte única: `data/raw/ocr/shaip/cord-v1`; nunca editar Parquet bruto.
- Preservar splits oficiais `train=800`, `validation=100`, `test=100`.
- Excluir todas as quatro linhas dos dois hashes conflitantes no train; elegível esperado `train=796`.
- IDs: `cord-v1:{split}:{image_id}:{sha256}`; hash completo obrigatório no manifesto.
- Gold automático é `gold_derivation=cord-v1`, limitado a `total + items/menu`; não é gold humano nem valida schema integral.
- Nenhuma decisão usa test; piloto inicia em validation e test só após freeze documentado.
- Sem OpenRouter, Ollama, cloud, egress, instalação, segredos, commits ou push.
- Todo código novo segue RED → implementação mínima → PASS.

## Caminho crítico e checkpoints

1. **A — 12/08:** materializador, mapping do gold, exclusões e manifesto validado.
2. **B — 13/08:** preflight local de imagem/schema/IDs/overlap/ambiente/modelo/adapter.
3. **C — 14/08:** congelar pequena amostra de validation; executar base e adapter se o preflight permitir, mantendo falhas no denominador.
4. **D — 15/08:** gerar predictions, summary e nota de resultados preliminares.
5. **E — 16/08:** somente após resultados observados, copiar DOCX, atualizar texto, renderizar e inspecionar todas as páginas.

### Task 1: Materializador read-only e contrato provisório

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/__init__.py`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/materialize.py`
- Create: `ocr-routing-poc/cord_pilot/schemas/cord_pilot_record.schema.json`
- Test: `ocr-routing-poc/cord_pilot/tests/test_materialize.py`

**Interfaces:**
- `normalize_ground_truth(raw: str) -> dict[str, object]`
- `scan_cord(raw_root: Path) -> list[CordRow]`
- `build_manifest(raw_root: Path, output_path: Path) -> ManifestSummary`
- `CordRow(split, image_id, image_sha256, document_id, image_bytes, raw_ground_truth, normalized_gold, exclusion_reason)`

- [ ] Escrever testes para mapping de `menu` e `total.total_price`, total ausente, ID composto, quatro exclusões e contagens 800/100/100 → 796/100/100.
- [ ] Rodar `.venv/bin/python -m pytest ocr-routing-poc/cord_pilot/tests/test_materialize.py -q` e confirmar RED por módulo ausente.
- [ ] Implementar leitura por batches, SHA-256 dos bytes, parser JSON e manifesto JSONL sem gravar imagens ou Parquet.
- [ ] Rodar o teste e confirmar PASS.
- [ ] Materializar em `ocr-routing-poc/cord_pilot/runs/2026-08-12-manifest/` e validar schema, IDs, contagens e exclusões.

### Task 2: Preflight determinístico

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/preflight.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_preflight.py`

**Interfaces:** `run_preflight(manifest_path: Path, raw_root: Path, model_path: Path, adapter_path: Path) -> dict[str, object]`; `assert_cuda_runtime() -> CudaGateReport`; `audit_model_devices(model, probe_tensors) -> ModelDeviceReport`.

- [ ] Testar IDs únicos, imagem decodificável, zero overlap de hash entre splits, schema do gold, arquivos obrigatórios do adapter e gate CUDA com dependências injetáveis.
- [ ] Confirmar RED.
- [ ] Implementar gate leve que exige `torch.cuda.is_available()`, dispositivo CUDA, capability, memória e compatibilidade básica de PyTorch/CUDA antes do load; registrar erro literal.
- [ ] Implementar validações locais e coleta sanitizada de Python, bitsandbytes, Unsloth, Transformers, PyTorch/CUDA, GPU, modelo e hashes de adapter; não carregar pesos neste passo.
- [ ] Confirmar PASS e gravar `preflight.json`.
- [ ] No load real, registrar dispositivo de todos os parâmetros/buffers, `hf_device_map` e principais tensores após transferência; abortar qualquer parâmetro/bloco/tensor de inferência em CPU ou offload sem flag explícita aprovada.
- [ ] Capturar VRAM `allocated`/`reserved` e NVML `used` nos marcos `before_load`, `after_load`, `during_generation` e `after_generation`.
- [ ] Gate: interromper inferência se imagem/schema/IDs/overlap/CUDA falharem; incompatibilidade bitsandbytes/Unsloth/Transformers/CUDA/RTX 5060 Ti bloqueia o braço e preserva o erro literal.
- [ ] Logs e resultados devem dizer: “inferência do modelo em GPU; pré/pós-processamento e I/O em CPU”; nunca “100% GPU”.

### Gate leve adicional de engenharia — obrigatório antes do Task 2/load

- [ ] Manifesto registra e testa locator exato `parquet_relpath + row_group + row_offset`, além de split físico, `image_id` e SHA-256; runner não faz rescan ambíguo.
- [ ] Normalizador monetário CORD preserva `raw_value`, usa `Decimal`, retorna `normalization_error` em ambiguidade/anomalia e mede denominador aplicável.
- [ ] Mapping congelado: `nm→description`, `cnt|num→quantity`, `unitprice→unit_price`, `price→amount`; matching de itens é por ordem no piloto e essa limitação é reportada.
- [ ] Schema/prompt exclusivos de `total+items`, uma geração sem reparo e raw output restrito preservado.
- [ ] Pacote possui `pyproject.toml` e entrypoint/importação testados.
- [ ] B/C compartilham processor, prompt e parâmetros com hashes; snapshot base fixo `24b9da6f9f8fddac102e2240fa0d073f98c65b75` e adapter SHA-256 `bace4499372ff2652f92360b9b43583064567a10dc26904ed48606cbb712e235`.
- [ ] Hard gate offline: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, telemetria desativada e `local_files_only=True`; nenhum import OpenRouter/Ollama.
- [ ] Registrar SHA-256 dos seis Parquets e metadados locais de origem/licença.
- [ ] Smoke sequencial em um único documento validation: carregar/gerar/liberar B, depois carregar/gerar/liberar C; só então liberar amostra de cinco.
- [ ] Todo resultado declara que o fluxo é imagem→Qwen3-VL multimodal, não evidência de OCR textual→SLM.

### Task 3: Freeze de amostra e runner local

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/sample.py`
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/runner.py`
- Test: `ocr-routing-poc/cord_pilot/tests/test_sample_runner.py`

**Interfaces:**
- `freeze_sample(manifest_path, split='validation', size=5, seed=20260816) -> FrozenSample`
- `run_document(record, arms, output_dir) -> list[PredictionEnvelope]`

- [ ] Testar amostra determinística que rejeita `test` sem arquivo de freeze e envelope que mantém JSON inválido/OOM/erro no denominador.
- [ ] Confirmar RED; implementar freeze e escrita append-only.
- [ ] Confirmar PASS.
- [ ] Executar base CUDA na amostra validation; executar adapter somente se preflight passar. OCR/regras entram apenas se interfaces reais estiverem disponíveis.
- [ ] Não iniciar geração até `CudaGateReport.passed` e `ModelDeviceReport.passed`; medir VRAM/NVML nos quatro marcos obrigatórios.
- [ ] Se houver bloqueio, preservar erro literal por documento/arm e parar o braço, sem fabricar previsão.

### Task 4: Métricas e nota preliminar

**Files:**
- Create: `ocr-routing-poc/cord_pilot/src/cord_pilot/evaluate.py`
- Create: `ocr-routing-poc/cord_pilot/tests/test_evaluate.py`
- Generate: `ocr-routing-poc/cord_pilot/runs/<run_id>/summary.json`
- Generate: `docs/results/2026-08-16-cord-v1-exploratory-pilot.md`

**Interfaces:** `evaluate(predictions: Iterable[PredictionEnvelope]) -> PilotMetrics` com `total_exact_match`, `item_field_exact_match`, `document_complete_rate`, `failure_rate`, latência e N.

- [ ] Testar normalização Decimal, campos aplicáveis, total ausente e falhas no denominador.
- [ ] Confirmar RED; implementar; confirmar PASS.
- [ ] Gerar resultados rastreáveis e nota marcada “piloto exploratório/preliminar”, informando braços ausentes, amostra, ausência de gold integral e ausência de LLM baseline.
- [ ] Gate: não usar linguagem de equivalência/não inferioridade.

### Task 5: Cópia de primeira revisão do TCC

**Files:**
- Preserve: `../material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - final.docx`
- Create: `../material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx`

- [ ] Gate: iniciar somente depois de existirem resultados observados de Task 4.
- [ ] Copiar o original e atualizar introdução, problema/hipóteses, fundamentação, método, implementação, resultados preliminares, limitações e plano final.
- [ ] Marcar resultados ausentes como pendentes e caracterizar CORD como gold derivado limitado.
- [ ] Adicionar seção **“Implicações práticas e limites de transferência”**, sem usar o piloto como validação dos domínios citados:
  - cenários como hipótese arquitetural: regulatório/financeiro, seguros/atendimento, logística/compliance e saúde somente para apoio administrativo de extração/pré-preenchimento, nunca diagnóstico autônomo;
  - **H-T1:** schemas estáveis/layouts repetitivos poderiam permitir redução de custo/egress com SLM ajustado e qualidade aceitável; hipótese futura não confirmada;
  - **H-T2:** roteamento por incerteza poderia concentrar revisão/modelo maior em casos difíceis; hipótese futura não testada;
  - **H-T3:** transferência depende de gold, document shift e custo do erro; métricas de recibos não se transferem a exame clínico;
  - salvaguardas clínicas: risco elevado, referência clínica, gestão de risco, transparência, validação independente e análise regulatória própria.
- [ ] Citar a [FDA Clinical Decision Support Software Guidance, final de janeiro de 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software), o [FDA Step 6](https://www.fda.gov/medical-devices/digital-health-center-excellence/step-6-software-function-intended-provide-clinical-decision-support) e o [programa FDA de avaliação regulatória de novos usos de IA](https://www.fda.gov/medical-devices/medical-device-regulatory-science-research-programs-conducted-osel/regulatory-evaluation-new-artificial-intelligence-ai-uses-improving-and-automating-medical-practices) apenas como referências regulatórias dos EUA e ilustração de risco, não como lei brasileira.
- [ ] Citar Chuang et al., [*Self-Prompting Small Language Models for Privacy-Sensitive Clinical Information Extraction*](https://arxiv.org/abs/2605.04221), explicitamente como preprint não revisado por pares sobre extração clínica textual em 1.200 notas odontológicas; não como evidência para imagem médica ou diagnóstico.
- [ ] Manter LGPD/ANPD no contexto brasileiro e declarar que enquadramento sanitário brasileiro exigiria estudo específico fora do escopo.
- [ ] Usar apenas linguagem condicional: “poderia”, “hipótese de transferência” e “exigiria estudo próprio”.
- [ ] Renderizar a cópia para PNG com o renderer de documentos.
- [ ] Inspecionar visualmente todas as páginas e corrigir clipping, tabelas, quebras e hierarquia.

## Critérios de sucesso até 16/08

- Manifesto reproduzível com 1.000 linhas originais, quatro exclusões conflitantes e 996 elegíveis; train elegível 796.
- Zero alteração nos Parquets brutos e zero hash overlap entre splits após exclusões.
- Mapping CORD→`total+items` versionado, com total ausente contabilizado.
- Preflight sanitizado e testes locais PASS.
- Ao menos braço base local executado ou bloqueio literal reproduzível; adapter executado somente se compatível.
- Resultados preliminares com falhas no denominador e limitações explícitas.
- DOCX de revisão criado e visualmente validado somente após evidência observada.

## Gates de parada

- Contagem diferente de 800/100/100, conflito adicional ou overlap entre splits: parar antes do piloto.
- Falta de licença/proveniência mínima do CORD: manter materialização como inventário, não executar inferência.
- CUDA/modelo/adapter incompatível: registrar erro literal e não contornar com API/Ollama.
- Qualquer necessidade de olhar test para escolher regra/prompt: parar e usar train/validation.
