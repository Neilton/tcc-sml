# teste-sml — Prova de conceito: SLM modular vs LLM de fronteira

Prova de conceito (PoC) experimental do TCC **"Arquiteturas modulares de linguagem: eficiência operacional e viabilidade econômica na transição de LLMs para Small Language Models"**  (ICMC/USP).

> **Status:** desenho e protocolo definidos · experimentos ainda **não executados** · resultados pendentes.
> Nenhum número de resultado é reportado até a execução (integridade científica).

---

## 1. O que é

Um estudo empírico que testa se um **Small Language Model (SLM, 3–7B)** ajustado e orquestrado em **cascata** pode substituir um **LLM de fronteira (Gemini 3)** em duas tarefas corporativas, com **menor custo, menor latência e sem expor dados a terceiros** (soberania / LGPD), rodando em **hardware de consumidor**.

Duas tarefas, ambas reduzidas a **saída estruturada verificável** (para comparação objetiva):

- **Tarefa A — Conteúdo SEO:** dado um tema, gerar um artigo de blog otimizado para SEO (front-matter, H1/H2/H3, meta description, densidade de keyword, legibilidade, JSON-LD).
- **Tarefa B — OCR → dados:** dado texto bruto de OCR, entender e estruturar em **CSV** e **Markdown** válidos.

## 2. Como funciona (arquitetura em cascata)

```
  ENTRADA                                                        
  tema (A) / imagem (B)                                          
        │                                                        
        ▼                                                        
  [PRÉ-PROCESSO]  Tarefa B: OCR local (Tesseract/PaddleOCR)  ← dado não sai do perímetro
        │                                                        
        ▼                                                        
  [TIER 0] SLM LOCAL (Qwen2.5-3B + QLoRA)                        
           + decodificação restrita (Outlines/XGrammar)  ← garante JSON/CSV válido
        │                                                        
        ▼                                                        
  [ROTEADOR]  esquema válido? & confiança ≥ τ? & qualidade mín.? 
        │                         │                              
     aceita (maioria)          escala (casos difíceis)           
        ▼                         ▼                              
   SAÍDA do SLM           [TIER 1] LLM via API (Gemini 3)        
```

O SLM local resolve a maioria das consultas a custo ~zero e em privacidade; o LLM de fronteira só é acionado quando o roteador detecta baixa confiança ou ambiguidade. Esse é o mecanismo que a tese busca provar: **custo proporcional à complexidade real de cada consulta.**

## 3. Hardware usado (detectado)

| Nó | Especificação | Função |
|---|---|---|
| Estação | Intel Core i7-12700 (10C/20T) · **NVIDIA RTX 5060 Ti 16 GB** (Blackwell) · 64 GB RAM | Treino (QLoRA) + serving principal |
| Borda | Apple Mac Mini M4 · 16 GB | Inferência on-device (Metal) |

> ⚠️ A RTX 50xx (Blackwell, `sm_120`) exige **CUDA 12.8+** e versões recentes de Unsloth/bitsandbytes. Validar com treino-fumaça antes de treinar.

## 4. Os testes

5 configurações × 2 tarefas: **(A)** LLM puro · **(B)** SLM base · **(C)** SLM+QLoRA · **(D) cascata (a tese)** · **(E)** escala 7B.
Ablações: limiar de roteamento τ; gramática on/off; com/sem QLoRA.

**Métricas:** Schema Adherence Score (SAS), score SEO, F1 por campo, custo/1k, latência TTFT/TPOT p50/p95, % escalonamento, TCO + break-even.
**Estatística:** TOST (equivalência), Scheirer-Ray-Hare, Wilcoxon.
**Critério de sucesso:** cascata com qualidade equivalente a A, custo ≤ 30%, SAS ≥ 99%, p95 local sub-segundo.

### Tabela head-to-head — Cascata SLM (D) vs Gemini 3 (A)

> **Resultados PENDENTES** — preenchidos após a execução. Δ e "vencedor" são calculados ao final; gaps abaixo do limiar de significância são marcados como *depende de metodologia*. Nenhum número antes da execução (integridade científica).

| Métrica / Tarefa | Vencedor · Δ | Cascata SLM (D) | Gemini 3 (A) |
|---|---|---|---|
| SAS — Tarefa A (SEO) | _pendente_ | — | — |
| SAS — Tarefa B (OCR) | _pendente_ | — | — |
| F1 por campo — OCR | _pendente_ | — | — |
| Score SEO composto | _pendente_ | — | — |
| Latência p95 (ms) | _pendente_ | — | — |
| Custo / 1k consultas (USD) | _pendente_ | — | — |
| % escalonamento ao LLM | _pendente_ | — | — |

> **Snapshot (a redigir):** uma frase resumindo onde a cascata vence (esperado: SAS, custo, latência) e onde o LLM puro ainda lidera (esperado: ambiguidade alta / fora de domínio). Fonte dos números: medições próprias (este repositório) — ver `results/results.csv`.

O **padrão reutilizável** desta tabela (e o exemplo de referência) está em [`docs/template-case-study.md`](docs/template-case-study.md).

## 5. Estrutura do repositório

```
teste-sml/
├── README.md                 # este arquivo (visão geral + como funciona)
├── paper.md                  # preprint estilo arXiv (protocolo científico)
├── PLAN.md                   # estudo experimental detalhado + fundamentação
├── claude.md                 # contexto vivo do projeto (decisões, roadmap)
├── requirements.txt          # (a criar) deps com versões Blackwell
├── schemas/                  # (a criar) seo_article + ocr_record (JSON Schema)
├── data/                     # (a criar) seo/ e ocr/ (raw, synthetic, gold)
├── src/                      # (a criar) ocr_local, slm_local, llm_api, router, cascade, finetune_qlora, metrics
├── experiments/              # (a criar) run_all + configs por braço
└── results/                  # (a criar) results.csv, stats, figures
```

## 6. Como reproduzir (fases)

- **F0 Setup** — ambiente CUDA 12.8 + Unsloth; treino-fumaça; Ollama com Qwen2.5; chave Gemini 3.
- **F1 Baselines** — rodar braços A e B; medir custo/latência/SAS.
- **F2 Dados** — destilar dataset SEO; anotar gold OCR.
- **F3 Fine-tuning** — QLoRA 3B (→ C) e 7B (→ E).
- **F4 Cascata** — roteador + decodificação restrita (→ D) + ablações.
- **F5 Análise** — testes estatísticos, TCO/break-even, figuras.
- **F6 Entregável** — framework de decisão + redação Cap. 3 e 4 do TCC.

## 7. Documentos do projeto

- **`paper.md`** — preprint estilo arXiv (resumo, related work, metodologia, protocolo, referências verificadas).
- **`PLAN.md`** — estudo detalhado: modelos, técnicas, orçamento de VRAM, fundamento de cada escolha.
- **`claude.md`** — contexto vivo, decisões travadas e roadmap.
- **`../tcc.md`** — monografia.
- **`../material-apoio/`** — fontes de pesquisa e relatórios de verificação de citações.

## 8. Base factual

Todas as referências foram **verificadas contra fonte primária** (arXiv/ACL) em 31/05/2026, em duas rodadas adversariais. A lista completa em formato ABNT está em `PLAN.md §11` e em `paper.md`. Itens ainda não verificados (Marlin, LoRAX, Banking77) não são citados.

---
*Projeto em desenvolvimento —  (ICMC/USP).*
