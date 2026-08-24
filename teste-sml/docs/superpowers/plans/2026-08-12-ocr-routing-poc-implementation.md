# OCR Routing PoC Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir em `ocr-routing-poc/` uma PoC isolada e real que compare OCR+regras, Qwen3-VL base, Qwen3-VL+QLoRA e cascata QLoRA->LLM, com telemetria técnica, econômica e energética auditável.

**Architecture:** Uma execução congela a imagem e o texto de uma única engine OCR, passa o mesmo pacote local aos braços B/C, valida todas as saídas por schema e consistência e permite uma única chamada externa no braço D. Contratos imutáveis conectam adaptadores reais de OCR, GPU, PEFT e OpenRouter; manifestos append-only registram perfil, decisões, custos, exposição externa e método energético.

**Tech Stack:** Python 3.11+, pytest, pydantic 2, PyYAML, jsonschema, Pillow, pytesseract/PaddleOCR, PyTorch CUDA, Unsloth/Transformers/PEFT, OpenAI SDK/OpenRouter, pynvml, pandas.

## Addendum de execução de 12/08/2026 — Task 0 obrigatória

O plano original foi preservado abaixo, mas não deve ser executado literalmente antes desta Task 0. A auditoria de pré-banca demonstrou que R/B/C/D não permite comparar o LLM em todo o teste e que faltavam contratos de dados, splits, estatística e calibração.

### Task 0: gates metodológicos antes de código e coleta

**Artefatos de entrada:** todos os arquivos em `docs/methodology/2026-08-12-*` e `docs/methodology/dataset-manifest.schema.json`.

- [ ] Obter decisões registradas para modalidade do braço L, margem Δ, orçamento/poder, política LGPD/egress, limite de risco e adapter legado.
- [ ] Alterar os contratos futuros para `Arm={R,B,C,D,L}`, mantendo L sobre todo o `final_test`.
- [ ] Planejar batch runner idempotente por manifesto, com uma linha por documento×braço, resume e falhas no denominador.
- [ ] Implementar/validar schema do manifesto e splitter agrupado antes de manipular amostra oficial.
- [ ] Congelar normalizador, métrica primária, método de bootstrap e versões antes do teste.
- [ ] Reservar `router_calibration` separado e bloquear qualquer acesso de tuning ao `final_test`.
- [ ] Tratar recibos como população confirmatória e demais documentos como exploratórios.
- [ ] Substituir a métrica ampla de “local/soberania” por `no_external_transfer_rate`.
- [ ] Classificar adapter legado como exploratório ou executar plano separado de retrain OCR-específico autorizado.

**Gate:** nenhuma coleta ou execução oficial começa enquanto os itens decisórios de `docs/methodology/2026-08-12-open-decisions.md` estiverem abertos. Validações locais leves de schema/splitter são permitidas; API, Ollama, treino e GPU pesada permanecem proibidos nesta fase.

## Global Constraints

- Não modificar `src/`, `experiments/`, `schemas/`, `scripts/`, datasets ou adapters existentes.
- Não criar mocks, respostas simuladas ou fallback silencioso; testes unitários usam somente funções puras e fixtures estáticas anonimizadas.
- Entradas da PoC são PNG, JPEG ou WEBP de página única; PDF e múltiplas páginas são rejeitados.
- B e C recebem imagem + texto OCR; o fallback recebe somente texto OCR + schema.
- D reutiliza a única geração de C e realiza no máximo uma chamada externa.
- O adapter incompatível falha explicitamente e nunca degrada para o modelo base.
- Segredos são lidos do ambiente e nunca aparecem em manifesto, stdout ou exceções persistidas.
- Energia deve carregar `energy_method=nvml_sampled|duration_estimate`; medição e estimativa nunca são agregadas sem rótulo.
- Perfis obrigatórios: `research-local`, `elastic-cloud`, `research-center`.
- Este projeto não usa Git nesta fase; não executar comandos Git nem criar commits.

---

## File map

- `ocr-routing-poc/pyproject.toml`: dependências, pytest e entrypoint `ocr-routing-poc`.
- `ocr-routing-poc/README.md`: preflight, execução, dados enviados e interpretação.
- `ocr-routing-poc/config.example.yaml`: configuração documentada sem segredos.
- `ocr-routing-poc/configs/*.yaml`: três perfis de infraestrutura.
- `ocr-routing-poc/schemas/ocr_record.schema.json`: cópia versionada do contrato.
- `ocr-routing-poc/prompts/*.txt`: prompts locais e externo.
- `ocr-routing-poc/src/contracts.py`: enums e dataclasses compartilhados.
- `ocr-routing-poc/src/config.py`: carga/validação de YAML e ambiente.
- `ocr-routing-poc/src/ingest.py`: validação, orientação e hash da imagem.
- `ocr-routing-poc/src/ocr_engine.py`: Tesseract/Paddle reais.
- `ocr-routing-poc/src/rules_extractor.py`: braço R determinístico.
- `ocr-routing-poc/src/validator.py`: parse, schema, evidência e consistência.
- `ocr-routing-poc/src/router.py`: decisão pura do braço D.
- `ocr-routing-poc/src/slm_base.py`: inferência Qwen3-VL base na GPU.
- `ocr-routing-poc/src/slm_qlora.py`: inferência do adapter PEFT na GPU.
- `ocr-routing-poc/src/llm_fallback.py`: chamada OpenRouter com texto apenas.
- `ocr-routing-poc/src/energy.py`: NVML e estimativa rotulada.
- `ocr-routing-poc/src/telemetry.py`: manifesto, JSONL e CSV append-only.
- `ocr-routing-poc/src/training.py`: contrato/manifesto do job QLoRA.
- `ocr-routing-poc/src/runner.py`: execução R/B/C/D e reutilização de C.
- `ocr-routing-poc/src/cli.py`: `preflight`, `run`, `train`, `summarize`.
- `ocr-routing-poc/training/train_qlora.py`: job real PEFT/QLoRA.
- `ocr-routing-poc/training/export_adapter.py`: allowlist e hashes de exportação.
- `ocr-routing-poc/tests/`: unitários e integrações reais marcadas.

### Task 1: Package, contracts, schema and infrastructure profiles

**Files:**
- Create: `ocr-routing-poc/pyproject.toml`
- Create: `ocr-routing-poc/src/__init__.py`
- Create: `ocr-routing-poc/src/contracts.py`
- Create: `ocr-routing-poc/src/config.py`
- Create: `ocr-routing-poc/config.example.yaml`
- Create: `ocr-routing-poc/configs/research-local.yaml`
- Create: `ocr-routing-poc/configs/elastic-cloud.yaml`
- Create: `ocr-routing-poc/configs/research-center.yaml`
- Create: `ocr-routing-poc/schemas/ocr_record.schema.json`
- Test: `ocr-routing-poc/tests/test_config_contracts.py`

**Interfaces:**
- Produces: `Arm(str, Enum)={R,B,C,D}`, `RunStatus`, `SelectedTier`, `InfrastructureProfile`, `AppConfig`, `GenerationResult`, `RuleResult`, `ValidationReport`, `RouteDecision`, `StageTelemetry`, `ResultEnvelope`, `load_config(path: Path) -> AppConfig`, `sanitized_config(config: AppConfig) -> dict[str, Any]`.
- `InfrastructureProfile` fields: `profile_id, os, cpu, ram_gb, gpu, vram_gb, driver, cuda, backend, logical_location, currency, gpu_hourly_rate, rate_source, rate_date`.
- `AppConfig` fields: `profile, ocr, models, fallback, routing, telemetry, training` as frozen Pydantic models with `extra='forbid'`.
- `GenerationResult` fields: `raw_output: str`, `model_id: str`, `adapter_id: str|None`, `latency_ms: float`, `ttft_ms: float|None`, `tpot_ms: float|None`, `tokens_in: int`, `tokens_out: int`, `cost_usd: float`, `payload_bytes: int`, `vram_allocated_mb: float|None`, `vram_reserved_mb: float|None`, `backend: str`.
- `RuleResult` fields: `code: str`, `passed: bool`, `hard_gate: bool`, `detail: str`.
- `ValidationReport` fields: `json_parse_ok: bool`, `schema_ok: bool`, `consistency_ok: bool`, `confidence_score: float`, `rule_results: tuple[RuleResult,...]`, `parsed: dict[str,Any]|None`.
- `RouteDecision` fields: `action: Literal['accept_local','escalate']`, `reasons: tuple[str,...]`, `requires_external_call: bool`.
- `ResultEnvelope` fields: `run_id: str`, `result_id: str`, `source_result_id: str|None`, `document_id: str`, `arm: Arm`, `status: RunStatus`, `selected_tier: SelectedTier`, `decision: str`, `decision_reasons: tuple[str,...]`, `record: dict[str,Any]|None`, `validation: ValidationReport`, `telemetry: StageTelemetry`, `external_payload_bytes: int`, `errors: tuple[str,...]`.
- `StageTelemetry` fields: `ocr_ms: float`, `local_ms: float`, `api_ms: float`, `total_ms: float`, `tokens_in: int`, `tokens_out: int`, `api_cost_usd: float`, `vram_allocated_mb: float|None`, `vram_reserved_mb: float|None`, `energy_method: Literal['nvml_sampled','duration_estimate']`, `energy_kwh: float`.

- [ ] **Step 1: Write failing contract tests**

```python
def test_three_profiles_load_and_sanitize(tmp_path):
    for name in ("research-local", "elastic-cloud", "research-center"):
        cfg = load_config(ROOT / "configs" / f"{name}.yaml")
        assert cfg.profile.profile_id == name
        assert cfg.profile.gpu_hourly_rate >= 0
        assert "OPENROUTER_API_KEY" not in json.dumps(sanitized_config(cfg))

def test_unknown_config_key_is_rejected(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("profile: {profile_id: research-local, unexpected: true}")
    with pytest.raises(ValidationError):
        load_config(path)
```

- [ ] **Step 2: Run tests and confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_config_contracts.py -q`

Expected: FAIL during import because `src.contracts` and `src.config` do not exist.

- [ ] **Step 3: Implement exact contracts and config loader**

```python
class Arm(str, Enum):
    R = "R"; B = "B"; C = "C"; D = "D"

class InfrastructureProfile(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    profile_id: Literal["research-local", "elastic-cloud", "research-center"]
    os: str; cpu: str; ram_gb: float; gpu: str; vram_gb: float
    driver: str; cuda: str; backend: str; logical_location: str
    currency: str; gpu_hourly_rate: float; rate_source: str; rate_date: date

class GenerationResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    raw_output: str; model_id: str; adapter_id: str | None = None
    latency_ms: float; ttft_ms: float | None; tpot_ms: float | None
    tokens_in: int; tokens_out: int; cost_usd: float; payload_bytes: int
    vram_allocated_mb: float | None; vram_reserved_mb: float | None; backend: str

def load_config(path: Path) -> AppConfig:
    return AppConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
```

Copy the existing `schemas/ocr_record.schema.json` byte-for-byte, then set its `$id` to `https://teste-sml/ocr-routing-poc/schemas/ocr_record.schema.json` and add a top-level custom property `x-schema-version: "ocr-routing-poc/1"`.

- [ ] **Step 4: Run Task 1 tests and schema check**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_config_contracts.py -q && ../.venv/bin/python -m json.tool schemas/ocr_record.schema.json > /dev/null`

Expected: PASS; all three profiles load and the schema parses.

### Task 2: Image ingestion and frozen local OCR

**Files:**
- Create: `ocr-routing-poc/src/ingest.py`
- Create: `ocr-routing-poc/src/ocr_engine.py`
- Create: `ocr-routing-poc/tests/fixtures/receipt-anonymized.png`
- Create: `ocr-routing-poc/tests/fixtures/receipt-anonymized.txt`
- Test: `ocr-routing-poc/tests/test_ingest_ocr.py`

**Interfaces:**
- Produces: `IngestedImage(document_id: str, source_path: Path, image: PIL.Image.Image, width: int, height: int, sha256: str)`.
- Produces: `OcrResult(text: str, engine: str, engine_version: str, language: str, latency_ms: float)`.
- Produces: `ingest_image(path: Path, max_bytes: int, max_pixels: int) -> IngestedImage`, `run_ocr(image: IngestedImage, engine: Literal['tesseract','paddle'], language: str, timeout_seconds: float) -> OcrResult`.

- [ ] **Step 1: Write failing ingestion tests**

```python
def test_ingest_hash_is_stable():
    first = ingest_image(FIXTURE, max_bytes=5_000_000, max_pixels=20_000_000)
    second = ingest_image(FIXTURE, max_bytes=5_000_000, max_pixels=20_000_000)
    assert first.document_id == f"sha256:{first.sha256}"
    assert first.sha256 == second.sha256

def test_pdf_is_rejected(tmp_path):
    path = tmp_path / "x.pdf"; path.write_bytes(b"%PDF-1.4")
    with pytest.raises(UnsupportedDocumentError, match="PNG, JPEG ou WEBP"):
        ingest_image(path, max_bytes=5_000_000, max_pixels=20_000_000)
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_ingest_ocr.py -q`

Expected: FAIL because ingestion interfaces are missing.

- [ ] **Step 3: Implement safe ingestion and real OCR dispatch**

```python
def ingest_image(path: Path, max_bytes: int, max_pixels: int) -> IngestedImage:
    if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise UnsupportedDocumentError("aceitos somente PNG, JPEG ou WEBP")
    raw = path.read_bytes()
    if len(raw) > max_bytes: raise DocumentLimitError("arquivo excede max_bytes")
    with Image.open(io.BytesIO(raw)) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
    if image.width * image.height > max_pixels: raise DocumentLimitError("imagem excede max_pixels")
    digest = hashlib.sha256(raw).hexdigest()
    return IngestedImage(f"sha256:{digest}", path.resolve(), image, image.width, image.height, digest)
```

`run_ocr` must call real `pytesseract.image_to_string` or cached `PaddleOCR.ocr`, measure with `time.perf_counter`, normalize blank lines, and raise `OcrExecutionError` on timeout/tool failure.

- [ ] **Step 4: Run unit then real OCR integration**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_ingest_ocr.py -q`

Run: `cd ocr-routing-poc && RUN_REAL_OCR=1 ../.venv/bin/python -m pytest tests/test_ingest_ocr.py -m real_ocr -q`

Expected: PASS; integration text contains the fixture's anonymized merchant and total.

### Task 3: Rules arm, validation evidence and deterministic routing

**Files:**
- Create: `ocr-routing-poc/src/rules_extractor.py`
- Create: `ocr-routing-poc/src/validator.py`
- Create: `ocr-routing-poc/src/router.py`
- Test: `ocr-routing-poc/tests/test_validation_routing.py`

**Interfaces:**
- Consumes the `RuleResult`, `ValidationReport` and `RouteDecision` contracts declared in Task 1.
- Produces: `ValidationReport(json_parse_ok, schema_ok, consistency_ok, confidence_score, rule_results, parsed)`.
- Produces: `extract_with_rules(ocr_text: str) -> dict[str, Any]`, `validate_output(raw: str|dict, ocr_text: str, schema: Mapping, tolerance: Decimal, weights: Mapping[str,float]) -> ValidationReport`, `route(report: ValidationReport, threshold: float, local_error: str|None) -> RouteDecision`.

- [ ] **Step 1: Write failing tests for hard gates and arithmetic**

```python
def test_invalid_json_escalates():
    report = validate_output("not-json", OCR_TEXT, SCHEMA, Decimal("0.02"), WEIGHTS)
    decision = route(report, threshold=0.80, local_error=None)
    assert decision.action == "escalate"
    assert "json_parse_failed" in decision.reasons

def test_consistent_record_is_accepted():
    raw = {"transcription": OCR_TEXT, "doc_type": "receipt", "merchant": "Loja Exemplo",
           "date": "2026-08-01", "currency": "BRL", "total": 12.34}
    report = validate_output(raw, OCR_TEXT, SCHEMA, Decimal("0.02"), WEIGHTS)
    assert route(report, 0.80, None).action == "accept_local"
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_validation_routing.py -q`

Expected: FAIL on missing modules.

- [ ] **Step 3: Implement deterministic evidence**

Use codes exactly: `json_parse_failed`, `schema_failed`, `merchant_not_evidenced`, `date_not_evidenced`, `total_not_evidenced`, `invalid_date`, `invalid_total`, `items_total_mismatch`, `local_execution_failed`, `confidence_below_threshold`. Hard gates always escalate; otherwise compute `sum(weight for passed criterion) / sum(weights)`.

`extract_with_rules` must populate only values evidenced in OCR text, normalize decimal commas and ISO dates, and return an incomplete dict when evidence is absent.

- [ ] **Step 4: Run validator/router tests**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_validation_routing.py -q`

Expected: PASS with decision reason order stable.

### Task 4: Energy, cost and append-only telemetry

**Files:**
- Create: `ocr-routing-poc/src/energy.py`
- Create: `ocr-routing-poc/src/telemetry.py`
- Test: `ocr-routing-poc/tests/test_energy_telemetry.py`

**Interfaces:**
- Produces: `PowerSample(monotonic_s: float, watts: float)`, `EnergyReport(method, energy_kwh, average_watts, duration_seconds, sample_interval_seconds, coverage_ratio, components, assumption_source)`.
- Produces: `integrate_nvml(samples: Sequence[PowerSample], duration_s: float, interval_s: float) -> EnergyReport`, `estimate_energy(duration_s: float, assumed_watts: float, source: str) -> EnergyReport`.
- Produces: `RunWriter.create(output_root: Path, run_id: str)`, `.write_manifest(dict)`, `.append_event(dict)`, `.append_result(ResultEnvelope)`, `.write_summary()`.

- [ ] **Step 1: Write failing trapezoid and redaction tests**

```python
def test_energy_trapezoid_constant_100w_for_hour():
    report = integrate_nvml([PowerSample(0,100), PowerSample(3600,100)], 3600, 3600)
    assert report.method == "nvml_sampled"
    assert report.energy_kwh == pytest.approx(0.1)

def test_manifest_rejects_secret(tmp_path):
    writer = RunWriter.create(tmp_path, "run-1")
    with pytest.raises(SecretLeakError):
        writer.write_manifest({"OPENROUTER_API_KEY": "secret"})
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_energy_telemetry.py -q`

Expected: FAIL on missing modules.

- [ ] **Step 3: Implement energy evidence and atomic append**

```python
def estimate_energy(duration_s: float, assumed_watts: float, source: str) -> EnergyReport:
    return EnergyReport(method="duration_estimate", energy_kwh=assumed_watts*(duration_s/3600)/1000,
        average_watts=assumed_watts, duration_seconds=duration_s, sample_interval_seconds=None,
        coverage_ratio=0.0, components=["gpu_estimate"], assumption_source=source)
```

Use `os.open(..., O_APPEND|O_CREAT|O_WRONLY)` for JSONL and write manifest/CSV via temporary file plus `os.replace`. Scan keys recursively for `key|token|secret|password|authorization` before persistence.

- [ ] **Step 4: Run telemetry tests**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_energy_telemetry.py -q`

Expected: PASS; JSONL remains valid after two appends.

### Task 5: Real base and QLoRA GPU adapters

**Files:**
- Create: `ocr-routing-poc/prompts/extraction_system.txt`
- Create: `ocr-routing-poc/src/slm_base.py`
- Create: `ocr-routing-poc/src/slm_qlora.py`
- Test: `ocr-routing-poc/tests/test_local_models.py`

**Interfaces:**
- Consumes: `IngestedImage`, `OcrResult`, model config and `GenerationResult` from Task 1.
- Produces: `BaseSlm.load(config) -> BaseSlm`, `.generate(image, ocr_text, schema) -> GenerationResult`; `QloraSlm.load(config) -> QloraSlm`, same `.generate`.

- [ ] **Step 1: Write import/config tests and real markers**

```python
def test_qlora_requires_adapter_files(tmp_path):
    with pytest.raises(AdapterLoadError, match="adapter_config.json"):
        QloraSlm.load(ModelConfig(base_model="x", adapter_path=tmp_path))

@pytest.mark.real_gpu
def test_real_base_and_adapter_report_cuda(real_config, fixture_image, ocr_text):
    base = BaseSlm.load(real_config.models.base)
    tuned = QloraSlm.load(real_config.models.qlora)
    assert base.generate(fixture_image, ocr_text, SCHEMA).backend == "cuda"
    assert tuned.generate(fixture_image, ocr_text, SCHEMA).adapter_id
```

- [ ] **Step 2: Confirm RED without loading models**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_local_models.py -m 'not real_gpu' -q`

Expected: FAIL on missing adapters.

- [ ] **Step 3: Implement shared Qwen3-VL prompt and separate loaders**

The prompt must include `<TASK_OCR>`, the frozen OCR text, instruction to use the image only to resolve OCR ambiguity, and the exact schema. Use `FastVisionModel.from_pretrained(..., load_in_4bit=True)`, `FastVisionModel.for_inference`, deterministic `model.generate(do_sample=False)`, CUDA peak memory reset/read, and no fallback between loaders.

- [ ] **Step 4: Run non-GPU then real GPU checks**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_local_models.py -m 'not real_gpu' -q`

Run: `cd ocr-routing-poc && RUN_REAL_GPU=1 ../.venv/bin/python -m pytest tests/test_local_models.py -m real_gpu -q`

Expected: PASS; C reports the adapter path/hash and CUDA memory.

### Task 6: Real external fallback with text-only privacy boundary

**Files:**
- Create: `ocr-routing-poc/prompts/fallback_system.txt`
- Create: `ocr-routing-poc/src/llm_fallback.py`
- Test: `ocr-routing-poc/tests/test_llm_fallback.py`

**Interfaces:**
- Produces: `FallbackClient.from_env(config) -> FallbackClient`, `.generate(ocr_text: str, schema: Mapping[str,Any]) -> GenerationResult`.
- The client uses `OPENROUTER_API_KEY`, `LLM_CASCADE_MODEL`, `PRICE_CASCADE_IN`, `PRICE_CASCADE_OUT`; output includes `payload_bytes`, tokens and `cost_usd`.

- [ ] **Step 1: Write failing privacy-boundary test**

```python
def test_payload_builder_accepts_no_image():
    sig = inspect.signature(FallbackClient.generate)
    assert list(sig.parameters) == ["self", "ocr_text", "schema"]

def test_missing_key_fails_before_network(monkeypatch, config):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(FallbackConfigurationError):
        FallbackClient.from_env(config)
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_llm_fallback.py -m 'not real_api' -q`

Expected: FAIL on missing client.

- [ ] **Step 3: Implement one-shot streamed OpenRouter call**

Use the OpenAI-compatible client with `response_format=json_schema`, temperature 0, one SDK retry maximum, streamed usage, and price calculation from environment. Never accept image/path/bytes in the method signature. Persist no reasoning field.

- [ ] **Step 4: Run local and opt-in API test**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_llm_fallback.py -m 'not real_api' -q`

Run: `cd ocr-routing-poc && RUN_REAL_API=1 ../.venv/bin/python -m pytest tests/test_llm_fallback.py -m real_api -q`

Expected: PASS; real response has tokens, latency, model and nonnegative calculated cost.

### Task 7: Runner, CLI and four-arm reuse semantics

**Files:**
- Create: `ocr-routing-poc/src/runner.py`
- Create: `ocr-routing-poc/src/cli.py`
- Test: `ocr-routing-poc/tests/test_runner_cli.py`

**Interfaces:**
- Produces: `RunRequest(image_path: Path, arms: tuple[Arm,...], run_id: str, config_path: Path)`.
- Produces: `run_document(request: RunRequest, services: Services) -> list[ResultEnvelope]`.
- `Services(ocr, rules, base, qlora, fallback, writer, energy)` is explicit dependency wiring; production CLI constructs only real services.

- [ ] **Step 1: Write failing pure state-machine tests without service substitutes**

```python
def test_plan_d_requires_one_c_generation():
    plan = plan_arms((Arm.D,))
    assert plan.execution_order == (Arm.C, Arm.D)
    assert plan.generation_counts == {Arm.C: 1}

def test_d_action_comes_from_validated_c():
    action = decide_d(C_VALIDATION_REPORT, threshold=0.80, local_error=None)
    assert action.action == "accept_local"
    assert action.requires_external_call is False
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_runner_cli.py -q`

Expected: FAIL on missing runner.

- [ ] **Step 3: Implement exact arm state machine**

Implement `plan_arms(arms: tuple[Arm,...]) -> ExecutionPlan` and `decide_d(report: ValidationReport, threshold: float, local_error: str|None) -> RouteDecision` as pure functions. Order requested arms as R/B/C/D. Cache OCR by `document_id` and cache C generation within the process. Emit D as a distinct envelope referencing `source_result_id` of C. Catch failures per arm, sanitize them, and continue. The real-service behavior is verified in Task 10. CLI commands:

```text
ocr-routing-poc preflight --config configs/research-local.yaml --arms R,B,C,D --image PATH
ocr-routing-poc run --config CONFIG --image PATH --arms R,B,C,D --run-id ID
ocr-routing-poc train --config configs/elastic-cloud.yaml --train-jsonl PATH --val-jsonl PATH --output DIR
ocr-routing-poc summarize --run-dir outputs/ID
```

- [ ] **Step 4: Run CLI unit checks**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_runner_cli.py -q`

Run: `cd ocr-routing-poc && ../.venv/bin/python -m src.cli --help`

Expected: PASS; help exposes exactly four commands.

### Task 8: Elastic PEFT/QLoRA job and allowlisted export

**Files:**
- Create: `ocr-routing-poc/src/training.py`
- Create: `ocr-routing-poc/training/train_qlora.py`
- Create: `ocr-routing-poc/training/export_adapter.py`
- Test: `ocr-routing-poc/tests/test_training_export.py`

**Interfaces:**
- Produces: `TrainingManifest(dataset_hashes, base_model_revision, profile, parameters, timings, vram, energy, cost, metrics)`.
- Produces: `validate_training_data(path: Path, allowed_classes: set[str]) -> DatasetManifest`, `export_adapter(source: Path, destination: Path, manifest: TrainingManifest) -> ExportManifest`.
- Export allowlist: `adapter_model.safetensors`, `adapter_config.json`, `training_manifest.json`, `metrics.json`, `config.sanitized.json`, `hashes.sha256`.

- [ ] **Step 1: Write failing data-policy and allowlist tests**

```python
def test_dataset_requires_declared_allowed_class(tmp_path):
    with pytest.raises(DataPolicyError):
        validate_training_data(tmp_path / "train.jsonl", {"public","synthetic","anonymized","permitted"})

def test_export_rejects_optimizer_state(adapter_dir, tmp_path):
    (adapter_dir / "optimizer.pt").write_bytes(b"x")
    exported = export_adapter(adapter_dir, tmp_path / "export", MANIFEST)
    assert "optimizer.pt" not in exported.files
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_training_export.py -q`

Expected: FAIL on missing training modules.

- [ ] **Step 3: Implement real training CLI around shared dataset format**

Each JSONL row must contain `data_class`, `source`, `input.image`, `output`, `consent_or_license_ref`, and `sha256`. Reject undeclared classes. Training uses Unsloth QLoRA 4-bit, rank 16, deterministic seed, validation loss, NVML sampler, CUDA peak memory, phase timers and configured hourly tariff. Export copies only allowlisted files and writes SHA-256 for each.

- [ ] **Step 4: Run unit and opt-in real GPU smoke train**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_training_export.py -q`

Run: `cd ocr-routing-poc && RUN_REAL_GPU=1 ../.venv/bin/python -m src.cli train --config configs/research-local.yaml --train-jsonl tests/fixtures/train-public.jsonl --val-jsonl tests/fixtures/val-public.jsonl --output outputs/training-smoke --max-steps 2`

Expected: adapter export contains exactly the six allowlisted files; manifest records duration, VRAM, energy method and cost.

### Task 9: Experiment summary and academic metrics

**Files:**
- Create: `ocr-routing-poc/src/summary.py`
- Test: `ocr-routing-poc/tests/test_summary.py`

**Interfaces:**
- Produces: `summarize(results: Sequence[ResultEnvelope], training: TrainingManifest|None, amortization_documents: int) -> ExperimentSummary`.
- Required fields: `documents, sas_by_arm, field_accuracy_by_arm, fallback_documents, fallback_bytes, local_only_documents, local_retention_rate, api_cost_usd, api_cost_usd_per_document, gpu_hourly_rate, gpu_billable_hours, gpu_cost_usd_per_document, training_wall_seconds, training_gpu_cost_usd, training_cost_amortized_per_document, vram_max_mb, energy_kwh, energy_method`.

- [ ] **Step 1: Write failing denominator and retention tests**

```python
def test_summary_uses_unique_documents_as_denominator():
    summary = summarize(RESULTS_TWO_DOCS_FOUR_ARMS, None, 1000)
    assert summary.documents == 2
    assert summary.fallback_documents == 1
    assert summary.local_retention_rate == pytest.approx(0.5)

def test_training_cost_requires_positive_amortization():
    with pytest.raises(ValueError, match="amortization_documents"):
        summarize([], TRAINING, 0)
```

- [ ] **Step 2: Confirm RED**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_summary.py -q`

Expected: FAIL on missing summary module.

- [ ] **Step 3: Implement grouped metrics without mixing methods**

Count external volume as UTF-8 bytes actually placed in API user messages. Count local retention only on D, where accepted C means local. Reject aggregation when energy reports mix methods; instead emit `energy_by_method` groups. Separate inference GPU cost, API cost and amortized training cost.

- [ ] **Step 4: Run summary tests**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest tests/test_summary.py -q`

Expected: PASS; summary CSV columns match the interface exactly.

### Task 10: Real end-to-end verification, documentation and handoff

**Files:**
- Create: `ocr-routing-poc/README.md`
- Create: `ocr-routing-poc/tests/test_end_to_end_real.py`
- Modify: `ocr-routing-poc/pyproject.toml`

**Interfaces:**
- Consumes all prior public interfaces; introduces no new production interface.
- README must state data exposure, three profiles, preflight, commands, artifacts, cost denominators, energy limitations and failure meanings.

- [ ] **Step 1: Write real E2E acceptance test**

```python
@pytest.mark.real_e2e
def test_four_arms_emit_auditable_results(real_config, fixture_image, tmp_path):
    completed = subprocess.run([sys.executable, "-m", "src.cli", "run", "--config", str(real_config),
        "--image", str(fixture_image), "--arms", "R,B,C,D", "--run-id", "e2e-real",
        "--output-root", str(tmp_path)], check=True, capture_output=True, text=True)
    rows = [json.loads(x) for x in (tmp_path/"e2e-real"/"results.jsonl").read_text().splitlines()]
    assert {row["arm"] for row in rows} == {"R","B","C","D"}
    assert all("validation" in row and "telemetry" in row for row in rows)
    assert "OPENROUTER_API_KEY" not in (tmp_path/"e2e-real"/"manifest.json").read_text()
```

- [ ] **Step 2: Run complete non-billable suite**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m pytest -m 'not real_gpu and not real_api and not real_ocr and not real_e2e' -q`

Expected: PASS with no network/model load.

- [ ] **Step 3: Write README and marker configuration**

Register pytest markers `real_ocr`, `real_gpu`, `real_api`, `real_e2e`. Document that `RUN_REAL_API=1` authorizes one billed fallback call and that cloud training does not eliminate data exposure or compliance obligations.

- [ ] **Step 4: Run preflight and real E2E**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m src.cli preflight --config configs/research-local.yaml --arms R,B,C,D --image tests/fixtures/receipt-anonymized.png`

Run: `cd ocr-routing-poc && RUN_REAL_OCR=1 RUN_REAL_GPU=1 RUN_REAL_API=1 ../.venv/bin/python -m pytest tests/test_end_to_end_real.py -m real_e2e -q`

Expected: PASS; output contains four arms, C adapter evidence, D decision reasons, cost, external bytes, local-retention metric and energy method.

- [ ] **Step 5: Verify artifacts and policy boundaries**

Run: `cd ocr-routing-poc && ../.venv/bin/python -m src.cli summarize --run-dir outputs/e2e-real`

Run: `cd ocr-routing-poc && rg -n 'OPENROUTER_API_KEY=|Bearer |api[_-]?key.*[^$}]' outputs README.md configs || true`

Expected: summary succeeds; secret scan returns no matches.

## Final handoff checklist

- [ ] Non-billable test suite passes.
- [ ] Real OCR, GPU, adapter and one fallback call pass with explicit opt-in.
- [ ] `manifest.json`, `events.jsonl`, `results.jsonl` and `summary.csv` are readable and internally consistent.
- [ ] C records adapter hash; D records whether text left the perimeter and exact UTF-8 byte count.
- [ ] Training smoke export contains only the allowlist and hashes verify.
- [ ] Training/inference report duration, observed VRAM, energy method, tariff and separated costs.
- [ ] README states that cloud training and API fallback create data exposure and obligations.
- [ ] No existing pipeline file was changed.
- [ ] No existing pipeline file or repository metadata was changed.
