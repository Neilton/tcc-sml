# InvoicesReceiptsPT Qianfan-Gemini Comparison Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Execute an auditable paired external comparison of local `baidu/Qianfan-OCR` and `google/gemini-3.7-flash` on all 1,003 `InvoicesReceiptsPT` documents for `company`, `date`, and `total`.

**Architecture:** A frozen manifest pairs each image with its annotation and SHA-256. One resumable runner executes either model into separate versioned run directories. A deterministic evaluator normalizes only existing values, never repairs predictions, and produces field, document, latency, cost, and paired statistics.

**Tech Stack:** Python 3.12, pytest, Transformers/PyTorch, OpenRouter OpenAI-compatible client, JSON Schema, Pillow.

**Spec:** `/home/neilton/dev/tcc-sml/tcc.md`, section 6.2.1.

## Global Constraints

- Do not modify or overwrite any CORD-v1 run.
- Use exactly `baidu/Qianfan-OCR` and `google/gemini-3.7-flash`.
- The frozen output fields are exactly `company`, `date`, and `total`.
- Parsing may unwrap native JSON or a Markdown JSON fence but may not invent, repair, or complete values.
- Missing gold values remain in the corpus and are reported as non-applicable plus hallucination checks.
- All 1,003 documents are external evaluation; none may train or calibrate a router in this experiment.

---

### Task 1: Frozen manifest, contract, and evaluator

**Files:**
- Create: `invoice_comparison.py`
- Create: `tests/test_invoice_comparison.py`
- Create: `schemas/invoice_common.schema.json`
- Create: `prompts/extract_company_date_total.txt`

**Interfaces:**
- Produces `build_manifest(data_root) -> list[dict]`, `parse_output(raw, schema) -> tuple`, `evaluate_predictions(predictions) -> dict`, and `compare_arms(local, external) -> dict`.

- [x] Write failing tests for 1,003 one-to-one image/annotation pairs, decimal/date/company normalization, missing-gold hallucination, strict parsing, and paired contingency.
- [x] Run `pytest -q` and confirm failure because `invoice_comparison` does not exist.
- [x] Implement only the tested deterministic functions and frozen schema/prompt.
- [x] Run `pytest -q` and confirm all tests pass.

### Task 2: Resumable isolated model runners

**Files:**
- Modify: `invoice_comparison.py`
- Modify: `tests/test_invoice_comparison.py`

**Interfaces:**
- Produces CLI subcommands `manifest`, `run --arm qianfan|gemini`, `evaluate`, and `compare`.
- Checkpoints include model, prompt/schema/manifest hashes, completed IDs, failures, latency, tokens, and cost without API credentials.

- [x] Write failing tests for run-directory overwrite protection, resume compatibility, and direct JSON-only prediction records.
- [x] Run the focused tests and verify the expected failures.
- [x] Implement Qianfan BF16 generation using the existing local model snapshot and Gemini generation through the existing OpenRouter client.
- [x] Run all tests and verify they pass.

### Task 3: Smoke and full execution

**Files:**
- Create: `runs/2026-08-23-invoices-pt-smoke-n5/*`
- Create: `runs/2026-08-23-invoices-pt-qianfan-n1003/*`
- Create: `runs/2026-08-23-invoices-pt-gemini37-n1003/*`

**Interfaces:**
- Consumes frozen manifest/schema/prompt and emits immutable per-arm result/metadata files.

- [x] Build and hash the 1,003-document manifest.
- [x] Execute N=5 on Qianfan and Gemini; require the RTX 5060 Ti for Qianfan and the exact OpenRouter model response for Gemini.
- [x] Validate IDs, statuses, parser behavior, hashes, and no credential persistence.
- [x] Execute both N=1,003 arms with checkpoint/resume and monitor to completion.

### Task 4: Paired report and TCC status update

**Files:**
- Create: `runs/2026-08-23-invoices-pt-final-comparison/comparison.json`
- Create: `RESULTADOS.md`
- Modify: `/home/neilton/dev/tcc-sml/tcc.md` only after the full runs complete.

**Interfaces:**
- Produces normalized field accuracy, document-complete accuracy, missing-gold hallucination, failures, latency, tokens/cost, paired contingency, McNemar exact p-value, and paired bootstrap confidence interval.

- [x] Generate the report from preserved per-document outputs.
- [x] Verify denominator=1,003 and identical IDs/order in both arms.
- [x] Run all tests and artifact audits.
- [x] Update the TCC section from “possibility” to observed result only if both arms are complete; otherwise retain exploratory/partial status.
