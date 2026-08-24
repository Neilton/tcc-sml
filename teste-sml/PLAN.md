# PLAN.md — Estudo experimental fundamentado (PoC do TCC)

> Estudo que define **os testes, os modelos, as técnicas, o fundamento e o porquê**, dimensionado para o hardware local detectado.
> Todas as referências citadas aqui foram **verificadas contra fonte primária** (2 rodadas de verificação — ver §11). Não citar nada não verificado.

---

## 0. Hardware real (detectado em 31/05/2026) e implicações

Detecção direta via `nvidia-smi` / `lscpu` / `free` na máquina:

| Componente | Valor detectado | Implicação para o experimento |
|---|---|---|
| GPU | **NVIDIA GeForce RTX 5060 Ti, 16 GB** (Blackwell, driver 591.74) | Treina QLoRA 3B (folgado) e 7B (viável); inferência até ~14B Q4 |
| CPU | **Intel Core i7-12700** (10C/20T, 12ª ger.) | OCR local, preparo de dados, serving CPU de fallback |
| RAM | **64 GB no host** (WSL2 enxerga 31 GB por padrão) | Subir `.wslconfig` para ~48 GB acelera preparo de dados |
| SO | Ubuntu 24.04 sob WSL2 (kernel 6.6) | CUDA funciona via passthrough; cuidado com build Blackwell |
| Nó de borda | **Mac Mini M4, 16 GB** (separado) | Inferência on-device (Metal); NÃO treina |

> ⚠️ **Gotcha Blackwell (sm_120):** a RTX 50xx exige PyTorch com **CUDA 12.8+** e versões recentes de `bitsandbytes`/Unsloth que compilem kernels para `sm_120`. Builds antigos falham. Fixar versões no `requirements.txt` e validar com um treino-fumaça antes da Fase 3.

**Veredito:** o hardware é adequado e *reforça a tese* — treino e inferência de SLMs especializados em GPU de consumidor de 16 GB, sem data center, com extensão para borda (Mac Mini). Confirma o "RTX 5060 Ti 16GB" original; o "5070 Ti" foi engano de digitação.

---

## 1. Pergunta e hipóteses

**Pergunta:** em que medida uma arquitetura modular (SLM local + QLoRA + cascata com roteamento por confiança) iguala um LLM de fronteira em tarefas específicas, com menor custo, latência e exposição de dados, rodando em hardware de consumidor?

- **H1 (central):** a cascata atinge qualidade **estatisticamente equivalente** ao LLM puro, com **custo ≤ 30%** e latência local sub-segundo na maioria das consultas.
- **H2:** SLM+QLoRA > SLM base em adesão ao esquema e qualidade.
- **H3:** na extração estruturada (Tarefa B), o gap de F1 SLM×LLM é **não significativo** (replica Zadenoori et al., 2025).
- **H4:** na geração SEO (Tarefa A), o SLM ajustado atinge ≥ 90% do score do LLM, escalando só os casos difíceis.

---

## 2. Tarefas (por que são mensuráveis e justas para a tese)

- **Tarefa A — Geração de conteúdo SEO:** tema → artigo otimizado. Tratada como **geração estruturada** (front-matter, H1/H2/H3, meta description, densidade de keyword, legibilidade, JSON-LD Article). Fundamento: SLM ajustado supera prompting de LLM em saída estruturada de domínio (Marquez Ayala et al., 2025, ServiceNow: +10% de qualidade).
- **Tarefa B — OCR → CSV/Markdown:** texto bruto de OCR → estrutura válida. Fundamento: paridade SLM×LLM em classificação/extração (Zadenoori et al., 2025) e SLMs como melhores executores de subtarefas estruturadas e repetitivas (Belcák et al., 2025, NVIDIA).

Ambas reduzem-se a **saída estruturada verificável** → comparação objetiva, sem julgamento subjetivo.

---

## 3. Modelos escolhidos e fundamento

| Papel | Modelo | Por quê (fundamento) | Cabe no 5060 Ti? |
|---|---|---|---|
| **SLM principal** | **Qwen3-4B-Instruct-2507** (não-thinking) | Forte em PT-BR e saída estruturada; instruct atualizado (ago/2025); roda nos 2 nós | QLoRA 4-bit folgado (~6-8 GB); inferência ~3.9 GB |
| **Braço de escala** | **Qwen3.5-9B** (raciocínio; rodado c/ `think=False`) | Mede ganho de escala; supera Qwen3-30B em benchmarks; ainda hardware de consumidor | QLoRA 4-bit viável; inferência ~8.4 GB |
| **Braço teórico (opc.)** | **Phi-3.5-mini** | Liga ao pilar "textbook quality / curadoria > escala" (phi) | Treina folgado |
| **LLM baseline / teto (braço A)** | **Gemini 3.5 Flash** (`google/gemini-3.5-flash`, via OpenRouter) | Teto de qualidade; multimodal (útil p/ OCR fim-a-fim) | N/A (nuvem) |
| **Topo da cascata (braço D)** | **DeepSeek v4 flash** (`deepseek/deepseek-v4-flash`, via OpenRouter) | Alvo barato do escalonamento (10-40x < teto); minimiza custo por consulta escalada | N/A (nuvem) |

Fundamento da faixa 1-7B: SLMs ajustados atingem paridade em tarefas restritas (Zadenoori 2025; Jhandi et al. 2025 — um opt-350m ajustado chega a 77,55% no ToolBench, superando generalistas grandes) e custam 10-30× menos em inferência saturada (Belcák et al. 2025).

---

## 4. Técnicas e fundamento

| Técnica | O que faz | Fundamento verificado |
|---|---|---|
| **QLoRA (4-bit)** | Fine-tuning barato do SLM em GPU de consumidor | Dettmers et al., 2023 (NeurIPS) |
| **Constrained decoding** (Outlines/XGrammar) | Garante JSON/CSV válido (SAS≈100%) e pode acelerar geração | Geng et al., 2025 (JSONSchemaBench): até **50% mais rápido**; Dong et al. (XGrammar 2024 / XGrammar-2 2026) |
| **Cascata + roteamento por confiança** | SLM resolve a maioria; LLM só nos casos difíceis | Chen et al. 2023 (FrugalGPT); Ong et al. 2024 (RouteLLM — métrica **PGR/APGR**); Hemadri et al. 2026 (R2V-Agent: 94,3% com 0,60% de escalonamento) |
| **Destilação** | LLM professor gera dados; SLM aluno aprende (Tarefa A) | Li et al. 2023 (phi); padrão "curadoria > escala" |
| **OCR local** | Texto bruto sem sair do perímetro (LGPD) | Tesseract / PaddleOCR / docTR |

> Correção de citação importante: **APGR = "Average Performance Gap Recovered"** (fração da lacuna fraco→forte recuperada pelo roteador), **não** "gain relative to cost". Usar a definição correta no TCC.

---

## 5. Os testes (desenho experimental)

Mesmo conjunto de teste submetido a **5 braços × 2 tarefas**:

| Braço | Configuração | Hipótese que testa |
|---|---|---|
| A | LLM puro (Gemini 3.5 Flash) | Teto de qualidade/custo |
| B | SLM base (sem FT) | Piso |
| C | SLM + QLoRA | H2 (ganho do FT) |
| D | **Cascata** (C → roteador → DeepSeek v4 flash) | **H1 (a tese)** |
| E (opc.) | Qwen3.5-9B + QLoRA | Curva de escala |

**Ablations:** (1) varredura do limiar de roteamento τ (0,0→1,0); (2) constrained decoding ligado vs desligado (efeito em SAS e latência); (3) com vs sem QLoRA.

---

## 6. Orçamento de VRAM no RTX 5060 Ti 16 GB

| Operação | Estimativa | Status |
|---|---|---|
| QLoRA 4-bit, Qwen3-4B-Instruct-2507, seq 2048, batch 2-4 | ~6-8 GB | ✅ folgado (gate validado) |
| QLoRA 4-bit, Qwen3.5-9B, seq 2048, batch 1-2 + grad-checkpoint | ~10-13 GB | ✅ viável |
| Inferência Q4: 3B / 7B / 14B | ~2,5 / ~5 / ~9 GB | ✅ todos cabem |

Estratégias se faltar VRAM no 7B: `gradient_checkpointing`, `paged_adamw_8bit`, reduzir seq len/batch, acumulação de gradiente. Preparo de dados e OCR vão para CPU/RAM.

---

## 7. Datasets

- **Tarefa A (SEO):** destilação — o professor (DeepSeek v4 flash, via OpenRouter; ~$0.001/artigo) gera N artigos SEO em temas variados → curadoria por `seo_score` → split train/val/test. Gold de avaliação = temas held-out + checklist SEO objetivo. (Teto/avaliação = Gemini; professor barato p/ volume.)
- **Tarefa B (OCR):** datasets públicos (**SROIE**, **FUNSD**, **CORD**, **DocILE**) ou documentos PT-BR anotados; pipeline imagem → OCR local → gold estruturado (campos→valores) para F1.

---

## 8. Métricas, TCO e estatística

**Qualidade:** SAS (Schema Adherence Score) — primária; score SEO composto (A); F1 por campo (B).
**Eficiência:** custo/1k consultas (USD); latência TTFT/TPOT (p50, p95); throughput (TPS); VRAM; % escalado.
**Economia — TCO + break-even:** custo local = (CapEx GPU amortizado + energia) vs custo de API por 1M tokens; plotar a **curva de break-even** (volume mensal em que o local supera a nuvem).
**Estatística:** TOST (equivalência D vs A); Scheirer-Ray-Hare (precedente Zadenoori, p=0,296); Wilcoxon signed-rank (latência).

**Critério de sucesso (falsificável):** cascata com (i) equivalência estatística a A; (ii) custo ≤ 30%; (iii) SAS ≥ 99%; (iv) p95 local sub-segundo nas não escaladas. Se falhar, documentar onde o SLM falha → vira o framework de decisão.

---

## 9. Fases de execução (o plano)

- **F0 — Setup:** repo (`schemas/`, `src/`, `requirements.txt`); ambiente CUDA 12.8 + Unsloth/bitsandbytes Blackwell; treino-fumaça p/ validar `sm_120`; Ollama com Qwen3-4B-Instruct-2507 + Qwen3.5-9B; chave OpenRouter (Gemini 3.5 Flash + DeepSeek v4 flash).
- **F1 — Baselines:** rodar A (Gemini 3.5 Flash) e B (SLM base) nas 2 tarefas; instrumentar custo/latência/SAS.
- **F2 — Dados:** destilar dataset SEO; montar/anotar gold OCR; splits estritos.
- **F3 — Fine-tuning:** QLoRA 3B (→ braço C); medir; depois 7B (braço E).
- **F4 — Cascata:** roteador + constrained decoding (→ braço D); ablations (τ, gramática).
- **F5 — Análise:** TOST/SRH/Wilcoxon; TCO/break-even; figuras.
- **F6 — Entregável:** `docs/decision_framework.md` + redação Cap. 3 e 4 do TCC; rodar braço de borda no Mac Mini M4.

---

## 10. Riscos e mitigação

- **Build Blackwell falha** → fixar CUDA 12.8+/Unsloth recente; treino-fumaça em F0.
- **SEO parcialmente subjetivo** → ancorar em métricas objetivas + JSON-LD; LLM-as-judge só secundário.
- **OCR ruim contamina B** → fixar engine OCR igual em todos os braços (isola a variável = modelo de linguagem).
- **Vazamento train/test** → splits estritos.
- **WSL com 31 GB** → subir `.wslconfig`.
- **Generalização limitada** → relatar escopo honestamente (2 tarefas, domínios testados).

---

## 11. Referências verificadas (fonte primária — usar no TCC)

**Confirmadas e prontas para citar (ABNT):**
- DETTMERS, T. et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS, 2023. arXiv:2305.14314.
- CHEN, L.; ZAHARIA, M.; ZOU, J. FrugalGPT. TMLR, 2024. arXiv:2305.05176.
- ONG, I. et al. RouteLLM: Learning to Route LLMs with Preference Data. arXiv:2406.18665, 2024. *(métrica PGR/APGR = Performance Gap Recovered)*
- LUO, Y. et al. RouteLMT: Learned Sample Routing for Hybrid LLM Translation Deployment. arXiv:2604.22520, 2026. (ACL 2026 Industry)
- ZADENOORI, M. A. et al. Does Model Size Matter? A Comparison of Small and Large Language Models for Requirements Classification. arXiv:2510.21443, 2025. *(gap F1 ~2%, p=0,296, Scheirer-Ray-Hare)*
- GENG, S. et al. JSONSchemaBench / Generating Structured Outputs from Language Models. arXiv:2501.10868, 2025. *(constrained decoding até 50% mais rápido)*
- DONG, Y. et al. XGrammar. arXiv:2411.15100, 2024. // XGrammar-2. arXiv:2601.04426, 2026.
- HEMADRI, R. V. et al. R2V-Agent: Teaching SLMs When to Ask for Help. arXiv:2605.16604, 2026.
- BELCÁK, P. et al. Small Language Models are the Future of Agentic AI. arXiv:2506.02153, 2025. (NVIDIA)
- JHANDI, P. et al. Small Language Models for Efficient Agentic Tool Calling. arXiv:2512.15943, 2025.
- PHAM, N. T. et al. SLM-Bench. Findings of EMNLP 2025 / arXiv:2508.15478. *(era "Phan" — corrigido para PHAM)*
- MARQUEZ AYALA, O. et al. Fine-Tune an SLM or Prompt an LLM? The Case of Generating Low-Code Workflows. arXiv:2505.24189, 2025. (ServiceNow; +10%)
- ZHANG, H.; HUANG, J. Challenging GPU Dominance: When CPUs Outperform for On-Device LLM Inference. arXiv:2505.06461, 2025. *(achado de dispositivo único — citar como demonstração específica)*
- HAN, D. et al. Enhancing Reasoning Capabilities of Small Language Models with Blueprints and Prompt Template Search. arXiv:2506.08669, 2025.
- MASRI, Y. et al. Benchmarking SLMs and SRLMs on System Log Severity Classification. arXiv:2601.07790, 2026.
- PACKER, C. et al. MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560, 2023.
- RIDA, A. TRACER: Trace-Based Adaptive Cost-Efficient Routing for LLM Classification. arXiv:2604.14531, 2026. *(gating = "parity gate")*
- MISHRA, S. et al. SoK: Agentic RAG. arXiv:2603.07379, 2026.
- LIU, J. et al. Hierarchical Memory Orchestration for Personalized Persistent Agents. arXiv:2604.01670, 2026.

**❌ NÃO citar como está (defeito confirmado):**
- "Gemma 4, Phi-4, and Qwen3: Accuracy–Efficiency Tradeoffs" (Manik & Wang, arXiv 2604.07035) — ID e autores reais, **título inventado**. Título real: *Unified Deployment-Aware Evaluation of Open Reasoning Language Models*.

**⏳ Ainda não verificados (não citar até confirmar):** Marlin kernels (IST-DASLab?), LoRAX/LoRA Exchange (Predibase?), Banking77 (PolyAI?).
