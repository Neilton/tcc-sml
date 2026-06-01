# IMPLEMENTATION.md — Plano executável da PoC (provar a H1)

> Traduz o `PLAN.md` (estratégico, F0–F6) em **tarefas de engenharia concretas**: arquivos, comandos e critérios de pronto (DoD).
> Tese a provar (H1): a **cascata (braço D)** iguala estatisticamente o LLM de fronteira (braço A) em copy (SEO) e OCR, com **custo ≤ 30%**, **SAS ≥ 99%** e **latência local p95 sub-segundo** nas consultas não escaladas.
> Cada tarefa indica **[prova]** = qual hipótese/métrica ela alimenta. Não publicar número antes de medir.

---

## 0. Mapa de dependências (ordem de execução)

```
F0 Setup ──► F1 Baselines (A, B) ──► F2 Dados (SEO destilado + OCR gold)
                                          │
                                          ▼
                                   F3 Fine-tuning (C=3B, E=7B)
                                          │
                                          ▼
                                   F4 Cascata (D) + ablations
                                          │
                                          ▼
                              F5 Análise (TOST/SRH/Wilcoxon + TCO) ──► F6 Entregável (framework + Cap. 3/4)
```

Regra de ouro do experimento controlado: **uma variável por vez**. Mesmo conjunto de teste, mesmos prompts, mesma engine de OCR, mesma temperatura em todos os braços. O que muda entre braços é só a arquitetura (A/B/C/D/E).

---

## F0 — Setup e validação de ambiente

**Objetivo:** repo reproduzível + provar que o hardware Blackwell treina QLoRA antes de investir nas fases seguintes.

| # | Deliverable | Ação concreta | DoD (pronto quando) |
|---|---|---|---|
| F0.1 | `requirements.txt` | Fixar versões: `torch` (build **CUDA 12.8**, sm_120), `unsloth`, `bitsandbytes>=0.44`, `transformers`, `peft`, `trl`, `outlines` ou `xgrammar`, `jsonschema`, `pandas`, `scipy`, `statsmodels`, `matplotlib`, `pytesseract`, `paddleocr` (ou `python-doctr`), `openai` (cliente do OpenRouter). | `pip install -r requirements.txt` conclui sem erro de build na WSL. |
| F0.2 | Ambiente CUDA | Validar `torch.cuda.is_available()` e `torch.cuda.get_device_capability()` == `(12, 0)` (sm_120). Subir `.wslconfig` para ~48 GB de RAM. | Script imprime GPU = RTX 5060 Ti, capability 12.0. |
| F0.3 | Serving local | `ollama pull qwen3:4b-instruct-2507-q4_K_M` e `qwen3.5:9b`. | `ollama run qwen3:4b-instruct-2507-q4_K_M "ok"` responde. |
| F0.4 | Chave OpenRouter | `.env` (a partir de `.env.example`) com `OPENROUTER_API_KEY` + slugs `LLM_CEILING_MODEL`/`LLM_CASCADE_MODEL` (não commitar; já em `.gitignore`). | `src/llm_api.py --ping` retorna 200. |
| F0.5 | **Treino-fumaça QLoRA** | `scripts/smoke_qlora.py`: QLoRA 4-bit de Qwen3-4B-Instruct-2507, 20 passos, dataset dummy. | Treino completa sem OOM e salva adapter. **Gate: se falhar build Blackwell, parar e corrigir versões antes de F1.** |
| F0.6 | `schemas/seo_article.schema.json` | Campos derivados de `docs/template-case-study.md`: `title` (formato `A vs B: caso`), `meta_description` (≤155), `key_takeaways` (≥4), `headings` (H1/H2/H3 hierárquico), `tables` (≥2, cada uma com `source`), `faq` (≥6 itens), `jsonld` (`Article`+`FAQPage`). | `jsonschema` valida um exemplo gold sem erro. |
| F0.7 | `schemas/ocr_record.schema.json` | Estrutura campo→valor por tipo de doc (ex. recibo: `merchant`, `date`, `total`, `currency`, `items[]`). | `jsonschema` valida um gold de exemplo. |

**Comandos-chave**
```bash
cd teste-sml
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/check_env.py          # F0.2
python scripts/smoke_qlora.py        # F0.5 — gate Blackwell
```

> ⚠️ **Risco Blackwell (sm_120):** builds antigos de `bitsandbytes`/Unsloth não têm kernel sm_120. Se F0.5 falhar, fixar `torch` nightly CUDA 12.8 + Unsloth recente. Documentar versão exata que funcionou no `README.md` (reprodutibilidade — padrão Thais).

---

## F1 — Baselines (braços A e B)

**Objetivo:** medir o teto (A=Gemini 3.5 Flash via OpenRouter) e o piso (B=SLM base sem ajuste) nas 2 tarefas, com toda a instrumentação ligada. **[prova]** estabelece os extremos para H1/H2.

| # | Deliverable | Ação | DoD |
|---|---|---|---|
| F1.1 | `src/llm_api.py` | Cliente OpenRouter (SDK `openai`): aceita o slug do modelo (teto ou topo da cascata); gera saída, registra tokens in/out, custo e latência (TTFT/TPOT). | Retorna `{output, tokens, cost_usd, ttft_ms, tpot_ms}`. |
| F1.2 | `src/slm_local.py` | Inferência Qwen3-4B-Instruct-2507 via Ollama; mesma assinatura de retorno; mede latência local e VRAM. | Igual a F1.1, sem custo de API. |
| F1.3 | `src/metrics.py` | Funções: `schema_adherence(out, schema)` → SAS; `f1_by_field(out, gold)`; `seo_score(out)` (composto); `cost`, `latency_pctl`. | Testes unitários em `tests/` passam. |
| F1.4 | `experiments/run_all.py` + `configs/A.yaml`, `B.yaml` | Roda braços A e B nas 2 tarefas sobre o conjunto de teste; grava `results/results.csv` (colunas: braço, tarefa, métrica, valor, repetição). | `results.csv` populado para A e B. |

**DoD da fase:** `results.csv` contém SAS, F1/score SEO, custo, latência p50/p95 para A e B, nas duas tarefas, com ≥3 repetições por consulta (temperatura baixa fixa).

---

## F2 — Dados (corpus das 2 tarefas)

**Objetivo:** construir os datasets que tornam o SLM especialista. **[prova]** pilar "curadoria > escala".

### Tarefa A (copy/SEO) — por destilação
| # | Ação | DoD |
|---|---|---|
| F2.A1 | `scripts/distill_seo.py`: o professor (`LLM_TEACHER_MODEL` = Gemini 3.5 Flash) gera N artigos SEO (temas variados: tech, saúde, finanças, viagem) **no schema** `seo_article`. | ≥ N artigos JSON válidos salvos em `data/seo/synthetic/`. |
| F2.A2 | Curadoria: filtrar artigos que não passam no `seo_score` mínimo. | `data/seo/train|val|test/` com split estrito (sem vazamento de tema). |
| F2.A3 | Gold de avaliação: conjunto de temas held-out + checklist SEO objetivo. | `data/seo/gold/` definido e congelado. |

### Tarefa B (OCR → estruturado) — datasets públicos + gold
| # | Ação | DoD |
|---|---|---|
| F2.B1 | `src/ocr_local.py`: pipeline imagem → **Tesseract** (baseline) e PaddleOCR/docTR → texto bruto. Engine **fixada** para todos os braços. | Texto bruto salvo em `data/ocr/raw_text/`. |
| F2.B2 | Baixar SROIE/FUNSD/CORD (ou anotar docs PT-BR: NF, comprovantes). | Imagens em `data/ocr/images/`. |
| F2.B3 | Gold estruturado campo→valor por documento. | `data/ocr/gold/` com split train/val/test estrito. |

**DoD da fase:** datasets das duas tarefas com splits estritos, gold congelado e versão registrada (hash/manifest) para reprodutibilidade.

---

## F3 — Fine-tuning QLoRA (braços C e E)

**Objetivo:** especializar o SLM e medir o ganho do ajuste. **[prova]** H2 (C>B) e curva de escala (E).

| # | Deliverable | Ação | DoD |
|---|---|---|---|
| F3.1 | `src/finetune_qlora.py` | QLoRA 4-bit (Unsloth) de **Qwen3-4B-Instruct-2507** nos dados de F2 (SEO + OCR). `gradient_checkpointing`, `paged_adamw_8bit`, seq 2048. | Adapter salvo; treino sem OOM (~6–8 GB). |
| F3.2 | Braço **C** | Rodar 3B+QLoRA no conjunto de teste; gravar em `results.csv`. | C medido nas 2 tarefas. |
| F3.3 | Braço **E** (escala) | QLoRA de **Qwen3.5-9B** (~10–13 GB, grad-checkpoint; `think=False`); medir. | E medido; comparável a C/A. |

**DoD da fase:** `results.csv` com C e E; variação de desempenho **antes vs depois** do ajuste documentada (isola o efeito QLoRA → H2).

---

## F4 — Cascata (braço D) + ablations

**Objetivo:** montar a arquitetura da tese e calibrar o roteador. **[prova]** H1 (o coração do TCC).

| # | Deliverable | Ação | DoD |
|---|---|---|---|
| F4.1 | `src/router.py` | Confiança = (1) schema válido + (2) confiança ≥ τ + (3) score de qualidade mínimo. Decide aceitar SLM ou escalar. | Função `route(out, conf)` → `accept|escalate`. |
| F4.2 | Decodificação restrita | Integrar Outlines/XGrammar em `slm_local.py`: força JSON/CSV no schema. | SAS do SLM sobe para ~100% com gramática ligada. |
| F4.3 | `src/cascade.py` | Pipeline completo: pré-processo → SLM(C)+gramática → roteador → (aceita | DeepSeek v4 flash). Mede % escalado. | Braço **D** roda fim-a-fim nas 2 tarefas. |
| F4.4 | Ablation τ | Varredura `τ ∈ [0,1]` (passo 0.05); curva qualidade × custo × % escalado. | `results/figures/tau_sweep.png`. |
| F4.5 | Ablation gramática | Decodificação restrita on/off → efeito em SAS e latência (TTFT/TPOT). | Tabela on/off em `results.csv`. |
| F4.6 | Ablation QLoRA | C vs B já cobre; consolidar no relatório. | Documentado. |

**DoD da fase:** braço D medido; τ calibrado no conjunto de **validação** (não no teste); % escalado registrado.

---

## F5 — Análise estatística + TCO

**Objetivo:** transformar medições em evidência defensável. **[prova]** "sem degradação mensurável" e break-even econômico.

| # | Deliverable | Ação | DoD |
|---|---|---|---|
| F5.1 | `results/stats.ipynb` | **TOST** (equivalência D vs A) por tarefa; **Scheirer-Ray-Hare** (efeito arquitetura×tarefa); **Wilcoxon** (latência D vs A). | p-valores e intervalos de equivalência reportados. |
| F5.2 | TCO/break-even | Implementar Eq. 2–4 do Cap. 3: `C_API(V)=V·c_api`; `C_local(V)=C_fixo+V·c_var`; `V*=C_fixo/(c_api−c_var)`. Plotar curva. | `results/figures/breakeven.png` + V* numérico. |
| F5.3 | Figuras | Latência p95 por braço; SAS por braço; F1/score SEO; % escalado. | Figuras numeradas com "Fonte: autoria própria". |
| F5.4 | Tabela head-to-head | Preencher a tabela viva do `README.md` (D vs A) — padrão de `docs/template-case-study.md`. | Tabela com vencedor·Δ por métrica. |

**DoD da fase:** veredito sobre os 4 critérios falsificáveis de H1 (equivalência, custo ≤30%, SAS ≥99%, p95 sub-segundo). Se algum falhar → documentar **onde** o SLM falha (vira o framework de decisão).

---

## F6 — Entregável (framework + redação)

**Objetivo:** fechar a contribuição original do TCC.

| # | Deliverable | Ação | DoD |
|---|---|---|---|
| F6.1 | `docs/decision_framework.md` | Matriz técnico/econômico/regulatório calibrada pelos números medidos: quando SLM local, quando cascata, quando LLM puro (por SLA de latência, volume/custo, soberania). | Matriz preenchida com base em F5. |
| F6.2 | Cap. 3/4 do TCC | Cap. 3 já travado em `../tcc-01.md`; preencher **Cap. 4 (Desenvolvimento/Resultados)** com tabela própria vs baseline + figuras + análise de equivalência + limitações honestas. | Cap. 4 redigido a partir de `results/`. |
| F6.3 | Braço de borda | Rodar inferência no **Mac Mini M4** (Ollama/Metal); registrar latência on-device. | Linha "edge" no `results.csv`. |
| F6.4 | `README.md` | Specs exatas de hardware/versões + como reproduzir + tabela final. | Reprodutível por terceiro. |

---

## Definição de "tese provada" (resumo falsificável)

A H1 é **confirmada** se, no braço **D**, simultaneamente:
1. Qualidade estatisticamente equivalente a A (TOST não rejeita equivalência);
2. Custo ≤ 30% do de A;
3. SAS ≥ 99%;
4. Latência local p95 sub-segundo nas não escaladas.

Falha em qualquer critério **não invalida o trabalho**: documenta as condições em que o LLM permanece necessário — exatamente o que o framework de decisão (F6.1) entrega.

---

## Próximo passo sugerido
Começar por **F0.1–F0.5** (ambiente + treino-fumaça Blackwell). É o gate que destrava todo o resto; se a GPU não treinar QLoRA, ajusta-se versões antes de investir em dados e fine-tuning. Posso já gerar `requirements.txt`, `scripts/check_env.py`, `scripts/smoke_qlora.py` e os dois `schemas/*.json`.
