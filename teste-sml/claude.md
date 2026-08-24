# teste-sml — Prova prática da tese (PoC experimental do TCC)

> Documento de contexto vivo. Guarda TUDO o que vamos construir aqui para provar a tese do TCC.
> Tese-mãe e referências verificadas estão em `../tcc.md`, `../claude.md` e `../material-apoio/`.
> Regra de integridade: só citar paper **verificado** (ver `../material-apoio` + relatório de verificação). Nunca citar relatório de deep-research como fonte; sempre a fonte primária.

---

## 1. Objetivo

Provar empiricamente, com dados próprios, que uma **arquitetura modular baseada em Small Language Models (SLM, 1-7B) com fine-tuning (QLoRA) e cascata com roteamento por confiança** consegue igualar (ou chegar perto) a qualidade de um LLM de fronteira em tarefas específicas, com **custo muito menor, menor latência e sem expor dados a terceiros** (soberania / LGPD).

Tarefa-alvo escolhida (domínio do produto): **um assistente de conteúdo que faz duas coisas**:

- **Tarefa A — Geração de conteúdo de blog otimizado para SEO**: dado um tema (e palavras-chave opcionais), produzir um artigo estruturado e otimizado para SEO, qualquer que seja o assunto.
- **Tarefa B — Compreensão de dados de OCR e estruturação**: dado texto bruto vindo de OCR (ruidoso), entender o conteúdo e estruturá-lo como **CSV** e **Markdown** válidos.

As duas tarefas foram escolhidas porque **ambas reduzem a saída estruturada mensurável** (schema adherence), que é a métrica-âncora da tese. Isso permite comparar SLM x LLM de forma objetiva, sem julgamento subjetivo.

> Observação metodológica importante: geração de texto "criativo" puro é onde SLM mais perde para LLM (literatura). Por isso a Tarefa A é tratada como **geração ESTRUTURADA e otimizável** (front-matter, headings, meta tags, JSON-LD, densidade de keyword, legibilidade), não como redação livre. Assim ela vira mensurável e justa para a tese.

---

## 2. Ligação com a tese (o que cada tarefa prova)

| Pilar da tese (../tcc.md) | Como este PoC prova |
|---|---|
| Curadoria de dados > escala (phi, linha 174-175) | Fine-tuning do SLM com dados de alta qualidade destilados de um LLM (distilação) |
| QLoRA democratiza fine-tuning (Dettmers 2023) | Treinar o SLM em GPU de consumidor (24GB / Colab) |
| Cascata reduz custo sem degradar qualidade (FrugalGPT; RouteLLM) | Braço D (cascata) vs braço A (LLM puro) |
| Schema adherence como métrica (linha 139) | JSON/CSV/Markdown válido medido em todos os braços |
| Soberania de dados / LGPD (linha 136, 190) | SLM roda 100% local; OCR roda local (Tesseract/PaddleOCR) |
| Framework de decisão técnico/econômico/regulatório (contribuição) | Saída final = matriz de decisão calibrada pelos números medidos |

Hipótese central testável (H1): **a cascata (braço D) alcança qualidade estatisticamente equivalente ao LLM puro (braço A) com custo <= 30% e latência local sub-segundo na maioria das consultas.**

Sub-hipóteses:
- H2: SLM+QLoRA (C) supera SLM base (B) em schema adherence e qualidade de tarefa.
- H3: na Tarefa B (extração estruturada), o SLM atinge paridade com o LLM (gap de F1 nao significativo), replicando Zadenoori et al. (2025).
- H4: na Tarefa A (SEO), o SLM fine-tunado atinge >= 90% do score SEO do LLM, escalando ao LLM só os casos difíceis.

---

## 3. Arquitetura modular (cascata SLM -> LLM)

```
                         ┌───────────────────────────────────────┐
   ENTRADA               │  PRÉ-PROCESSAMENTO                     │
   - tema/keywords (A)   │  - Tarefa A: monta prompt + schema    │
   - imagem/doc (B) ───► │  - Tarefa B: OCR local (Tesseract/    │  ← soberania (local)
                         │    PaddleOCR) -> texto bruto          │
                         └───────────────────┬───────────────────┘
                                             │
                         ┌───────────────────▼───────────────────┐
                         │  TIER 0: SLM LOCAL (1-7B) + QLoRA      │  ← custo ~0, privado
                         │  geração com CONSTRAINED DECODING      │
                         │  (Outlines/XGrammar) -> saída no schema│
                         └───────────────────┬───────────────────┘
                                             │
                            ┌────────────────▼────────────────┐
                            │  ROTEADOR / VERIFICADOR          │  ← FrugalGPT/RouteLLM/R2V
                            │  schema válido? & confiança>=τ?  │
                            │  & score de qualidade mínimo?    │
                            └───┬───────────────────────┬──────┘
                          aceita│                       │escala (difícil/ambíguo)
                                ▼                       ▼
                     ┌──────────────────┐   ┌───────────────────────────┐
                     │ SAÍDA do SLM     │   │ TIER 1: LLM via OpenRouter │  ← só quando precisa
                     │ (maioria)        │   │ (DeepSeek v4 flash)        │
                     └──────────────────┘   └───────────────────────────┘
```

- **Constrained decoding** (Outlines / XGrammar / llguidance) garante saída sintaticamente válida (JSON front-matter, CSV, JSON-LD). Validado por JSONSchemaBench (Geng et al., 2025).
- **Roteador**: confiança = (1) schema válido + (2) confiança auto-reportada/limiar τ + (3) score de qualidade mínimo da tarefa. Inspirado em RouteLLM (entropia), RouteLMT (ganho marginal Δ), R2V-Agent (risco step-level).

---

## 4. Modelos candidatos

SLM (open-weight, 1-7B, rodam local via Ollama/vLLM; bom PT-BR):
- **Qwen3-4B-Instruct-2507** (principal, não-thinking) e **Qwen3.5-9B** (escala) — candidatos travados
- **Llama-3.2-3B-Instruct**
- **Phi-3.5-mini-instruct** (3.8B)
- **Gemma-2-2B / 9B-it**

OCR (local, Tarefa B): **Tesseract** (baseline) e **PaddleOCR** ou **docTR** (melhor em layout). Opcional: VLM **Qwen3-VL** para OCR+compreensão fim-a-fim (braço extra).

LLM de fronteira via **OpenRouter** (gateway único, API compatível com OpenAI — SDK `openai`):
- **Braço A (teto de qualidade)**: `google/gemini-3.5-flash`.
- **Topo da cascata (braço D — alvo do escalonamento)**: `deepseek/deepseek-v4-flash` (10-40x mais barato; minimiza o custo de cada escalonamento).
- **Professor da destilação SEO (F2.A1)**: `deepseek/deepseek-v4-flash` (~45x mais barato que o teto; ~$0.001/artigo). O schema vai embutido no prompt (o modo json_schema estrito do OpenRouter falha p/ schema complexo); a curadoria descarta o que não aderir. O Gemini fica reservado à avaliação do braço A.

> Decisão de desenho: A (teto) e o topo da cascata são modelos **diferentes** — A mede o teto de qualidade; a cascata escala para o LLM barato. Isso fortalece o argumento de custo/TCO sem confundir as variáveis (o roteador, não o modelo de destino, é a variável da tese).

---

## 5. Dados

### Tarefa A (SEO) — via distilação (prova o pilar "curadoria > escala")
- Gerar N artigos SEO de alta qualidade com o LLM de fronteira em temas variados (tech, saúde, finanças, viagem, etc.).
- Curar/filtrar (remover ruins) -> dataset de fine-tuning QLoRA.
- Gold para avaliação: conjunto de temas held-out + checklist SEO objetivo.

### Tarefa B (OCR -> estruturado) — datasets públicos + gold anotado
- Candidatos: **SROIE** (recibos), **FUNSD** (formulários), **DocILE**, **CORD**; ou documentos PT-BR (notas fiscais, comprovantes) anotados manualmente.
- Pipeline: imagem -> OCR local -> texto bruto -> (gold) CSV/JSON estruturado.
- Gold = estrutura correta por documento (campos -> valores) para medir F1 por campo.

---

## 6. Técnicas
- **Fine-tuning**: QLoRA 4-bit via **Unsloth** (rápido, GPU consumidor) ou PEFT+TRL.
- **Constrained decoding**: Outlines / XGrammar / llguidance — garante schema adherence e pode acelerar geração.
- **Roteamento**: limiar de confiança + validação de schema; varredura de τ (0.0–1.0) como ablation.
- **Distilação**: LLM professor gera dados; SLM aluno aprende (Tarefa A).

---

## 7. Braços experimentais (o que comparamos)

Rodar o MESMO conjunto de teste por todas as configurações, nas duas tarefas:

| # | Configuração | Papel |
|---|---|---|
| A | LLM de fronteira via API | Teto de qualidade e de custo |
| B | SLM base (sem fine-tuning) | Piso |
| C | SLM + QLoRA | Ganho do fine-tuning |
| D | **Cascata** (C -> roteador -> A) | **A tese** |
| E (opc.) | SLM 7B + QLoRA / VLM p/ OCR | Curva de escala |

---

## 8. Métricas e testes estatísticos

Operacionaliza as definições da tese (../tcc.md linha 149) + catálogo de `../material-apoio/resumo.md`.

**Qualidade**
- Tarefa A (SEO): score SEO composto = cobertura/posição de keyword + meta description (<=155 chars) + estrutura de headings (H1/H2/H3) + legibilidade (Flesch) + word count alvo + JSON-LD Article válido. (+ LLM-as-judge com cautela como métrica secundária.)
- Tarefa B (OCR): **schema adherence rate** (CSV/JSON válido) + **F1 por campo** vs gold.

**Eficiência / custo**
- Custo / 1.000 consultas (USD): API medido; local = energia + amortização de GPU.
- Latência **TTFT** e **TPOT**, p50 e **p95**.
- Throughput (TPS), VRAM footprint. (Energia/CO2 opcional.)
- **% de consultas escaladas** ao LLM (braço D).
- **TCO** projetado por volume (10k, 100k, 1M consultas/mês).

**Testes estatísticos** (para "sem degradação mensurável")
- **TOST / teste de equivalência** entre D e A.
- **Scheirer-Ray-Hare** (ANOVA não-paramétrica) — precedente: Zadenoori et al. (2025), p=0,296.
- **Wilcoxon signed-rank** para latência (distribuições assimétricas).

---

## 9. Critério de sucesso (falsificável)
A tese é confirmada se, no braço **D (cascata)**:
1. Qualidade **estatisticamente equivalente** a A (TOST não rejeita equivalência), e
2. **Custo <= 30%** do custo de A, e
3. **Schema adherence >= 99%**, e
4. **Latência p95 local sub-segundo** na maioria das consultas não escaladas.

Se não atingir, o resultado ainda é válido cientificamente: documenta **onde** o SLM falha e **quando** o LLM ainda é necessário (isso vira parte do framework de decisão — contribuição do TCC).

---

## 10. Stack / ferramentas
- Serving local: **Ollama** (rápido p/ prototipar) / **vLLM** ou **SGLang** (throughput).
- Fine-tuning: **Unsloth** (QLoRA) / PEFT + TRL.
- Saída estruturada: **Outlines** / **XGrammar** / **llguidance** + `jsonschema`.
- OCR: **Tesseract**, **PaddleOCR**/**docTR**.
- LLM API: **OpenRouter** via SDK `openai` (mesmo cliente p/ Gemini Flash e DeepSeek).
- Análise: Python, pandas, scipy/statsmodels (testes), matplotlib (figuras).

---

## 11. Estrutura do repositório (a construir)
```
teste-sml/
├── claude.md                 # este documento (contexto vivo)
├── README.md                 # resumo + diagrama + como reproduzir + tabela de resultados
├── requirements.txt
├── schemas/
│   ├── seo_article.schema.json     # front-matter + JSON-LD Article
│   └── ocr_record.schema.json      # estrutura CSV/JSON da Tarefa B
├── data/
│   ├── seo/{raw,synthetic,gold}/   # distilação SEO + held-out
│   └── ocr/{images,raw_text,gold}/ # docs + texto OCR + gold estruturado
├── src/
│   ├── ocr_local.py          # Tesseract/PaddleOCR -> texto bruto
│   ├── slm_local.py          # inferência SLM (Ollama/vLLM) + constrained decoding
│   ├── llm_api.py            # chamada ao LLM de fronteira
│   ├── router.py             # confiança + limiar τ + validação schema
│   ├── cascade.py            # pipeline completo (braço D)
│   ├── finetune_qlora.py     # QLoRA (Unsloth)
│   ├── seo_metrics.py        # score SEO composto
│   └── metrics.py            # schema adherence, F1, custo, latência, TCO
├── experiments/
│   ├── run_all.py            # roda braços A-E nas 2 tarefas
│   └── configs/              # 1 yaml por braço
├── results/
│   ├── results.csv
│   ├── stats.ipynb           # TOST, Scheirer-Ray-Hare, Wilcoxon
│   └── figures/
└── docs/
    └── decision_framework.md # entregável: matriz de decisão calibrada
```

---

## 12. Hardware alvo
GPU de consumidor (RTX 3090/4090 24GB) ou Google Colab. Reforça o argumento de **democratização** (../tcc.md linha 182). Registrar specs exatas no README (reprodutibilidade — padrão do TCC de referência da Thais).

---

## 13. Roadmap em fases
- **F0 — Setup**: repo, schemas (SEO + OCR), ambiente, escolher SLM + LLM.
- **F1 — Baselines**: rodar braço A (LLM) e braço B (SLM base) nas 2 tarefas; medir tudo.
- **F2 — Dados**: distilar dataset SEO; montar/anotar gold OCR.
- **F3 — Fine-tuning**: QLoRA -> braço C; medir.
- **F4 — Cascata**: roteador + constrained decoding -> braço D; varredura de τ (ablation).
- **F5 — Análise**: testes estatísticos, TCO, figuras.
- **F6 — Entregável**: `decision_framework.md` + redação dos Cap. 3 e 4 do TCC.

---

## 14. Riscos e mitigação
- SEO é parcialmente subjetivo -> ancorar em métricas objetivas + JSON-LD; LLM-as-judge só secundário.
- OCR ruim contamina a Tarefa B -> fixar engine OCR igual em todos os braços (isola a variável = o modelo de linguagem).
- Vazamento de dado de teste no fine-tuning -> separação estrita train/val/test.
- Custo local difícil de medir -> modelo de TCO explícito (energia + amortização), documentado.
- Generalização limitada -> relatar honestamente escopo (2 tarefas, domínios testados).

---

## 15. Entregável final
Um **framework de decisão** (matriz técnico/econômico/regulatório) calibrado pelos números medidos, respondendo: para conteúdo SEO e para extração de OCR, **quando usar SLM local, quando cascata, quando LLM puro** — em função de SLA de latência, volume/custo e exigência de soberania de dados. Esse é o Capítulo 4/5 do TCC e a contribuição original.

---

## 16. Boas práticas herdadas (de ../claude.md)
Pergunta única e testável; experimento controlado de uma variável; baseline explícito; métricas definidas antes dos resultados; limiar de aceitação; tabelas/figuras numeradas com fonte; limitações honestas; reprodutibilidade total (código + dados + specs). Padrão-referência: TCC Thais Hanashiro (mesmo programa/orientador).

---

## 17. Hardware (definido) — arquitetura de dois tiers
Reforça os pilares de democratização (../tcc.md linha 182) e edge/soberania (linha 177).

| Nó | Specs | Papel |
|---|---|---|
| **Workstation** | Intel i7 12ª geração + **NVIDIA RTX 5060 Ti 16GB** (Blackwell) + 64GB RAM | Treino QLoRA + serving local principal (nó corporativo on-premise) |
| **Edge** | **Apple Mac Mini M4, 16GB** memória unificada | Inferência na borda (on-device), via Ollama/llama.cpp (Metal) |

Capacidades (medido):
- 5060 Ti 16GB: QLoRA 4-bit do 4B (folgado) e do 9B (viável); inferência Q4 com sobra (4B ~3.9 GB, 9B ~8.4 GB VRAM no Ollama).
- Mac Mini M4 16GB: inferência 4B Q4 confortável, 9B Q4 funciona (mais lento). NÃO treina (sem CUDA).
- Registrar specs exatas no README (reprodutibilidade).

## 18. DECISÕES TRAVADAS
- **SLM principal**: Qwen3-4B-Instruct-2507 (ollama `qwen3:4b-instruct-2507-q4_K_M`; unsloth `unsloth/Qwen3-4B-Instruct-2507`). Não-thinking.
- **Braço de escala**: Qwen3.5-9B (ollama `qwen3.5:9b`; unsloth `unsloth/Qwen3.5-9B`). Modelo de raciocínio — rodado com `think=False` p/ comparar com o 4B.
- **Braço teórico opcional**: Phi-3.5-mini (liga ao pilar "textbook quality"/phi).
- **Provedor de LLM de fronteira**: **OpenRouter** (SDK `openai`, API compatível).
- **LLM baseline / teto (braço A)**: **Gemini 3.5 Flash** (`google/gemini-3.5-flash`).
- **Topo da cascata (braço D)**: **DeepSeek v4 flash** (`deepseek/deepseek-v4-flash`).
- **Professor da destilação SEO**: DeepSeek v4 flash (`deepseek/deepseek-v4-flash`), ~$0.001/artigo. Schema embutido no prompt + curadoria.
- **OCR local**: Tesseract (baseline) + PaddleOCR/docTR.
- **Saída estruturada**: constrained decoding (Outlines/XGrammar) + validação `jsonschema`.

## 19. Adições à metodologia (Cap. 3/4 do TCC) — direção do orientando
Incorporar na redação da metodologia:
- **Modelagem matemática de TCO**: equação que amortiza custo de treino (CapEx) + inferência local (energia + amortização de GPU) vs custo por milhão de tokens da API. Saída: **curva de break-even** (a partir de qual volume mensal de requisições o SLM local supera a API).
- **SAS (Schema Adherence Score / Taxa de Adesão ao Esquema)**: formalizar como métrica primária de acerto estrutural (JSON/CSV válido).
- **Latência por decodificação restrita**: medir TTFT/TPOT com gramática ligada vs desligada (ablation) — testar redução de latência e ausência de alucinação de formato.
- **Precedente corporativo**: citar geração estruturada na ServiceNow (Marquez Ayala et al., a verificar) para sustentar que SLM ajustado supera LLM em escopo restrito — atualiza a afirmação de "falta de literatura corporativa" da Seção 2.5.
- **Seção 2.5 reescrita**: substituir generalizações por dados quantitativos verificados (custo 10-30x; paridade F1 ~2% não-significativa, Zadenoori; constrained decoding até 50% mais rápido, Geng/JSONSchemaBench), em voz passiva institucional, sem travessões.
