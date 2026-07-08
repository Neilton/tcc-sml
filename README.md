# teste-sml - Prova de conceito: SLM modular vs LLM de fronteira

Prova de conceito (PoC) experimental do TCC "Arquiteturas modulares de linguagem: eficiencia operacional e viabilidade economica na transicao de LLMs para Small Language Models" (ICMC/USP).

> Status atual:
> - desenho e protocolo definidos
> - experimentos ainda nao executados
> - resultados pendentes
>
> Nenhum numero de resultado e publicado antes da execucao (integridade cientifica).

---

## 1. Objetivo do estudo

Este projeto testa se um Small Language Model (SLM, 3-7B), ajustado com QLoRA e usado em cascata, consegue substituir um LLM de fronteira (Gemini 3.5 Flash, via OpenRouter) em tarefas corporativas.

Hipotese central:
- manter qualidade equivalente
- reduzir custo e latencia
- preservar soberania de dados (LGPD), com execucao local em hardware de consumidor

Tarefas avaliadas (ambas com saida estruturada verificavel):
- Tarefa A - Conteudo SEO: dado um tema, gerar artigo otimizado (front-matter, H1/H2/H3, meta description, densidade de keyword, legibilidade e JSON-LD).
- Tarefa B - OCR para dados: dado texto bruto de OCR, estruturar em CSV e Markdown validos.
- Tarefa C opcional - Voz local: audio em portugues -> ASR local pequeno -> transcricao -> SLM local -> comando estruturado. Mantida como extensao, sem substituir as tarefas centrais A/B.

## 2. Como a arquitetura funciona

```
  ENTRADA                                                        
  tema (A) / imagem (B)                                          
        │                                                        
        ▼                                                        
  [PRÉ-PROCESSO]  Tarefa B: OCR local (Tesseract/PaddleOCR)  ← dado não sai do perímetro
        │                                                        
        ▼                                                        
  [TIER 0] SLM LOCAL (Qwen3-4B-Instruct-2507 + QLoRA)            
           + decodificação restrita (Outlines/XGrammar)  ← garante JSON/CSV válido
        │                                                        
        ▼                                                        
  [ROTEADOR]  esquema válido? & confiança ≥ τ? & qualidade mín.? 
        │                         │                              
     aceita (maioria)          escala (casos difíceis)           
        ▼                         ▼                              
   SAÍDA do SLM           [TIER 1] LLM via OpenRouter            
                          (DeepSeek v4 flash — topo da cascata)  
```

O SLM local resolve a maioria das consultas com baixo custo e sem sair do perimetro local.
O LLM de fronteira so e acionado quando o roteador detecta baixa confianca, ambiguidade ou quebra de criterio de qualidade.

Tese testada: custo proporcional a complexidade real de cada consulta.

## 3. Hardware

| Nó | Especificação | Função |
|---|---|---|
| Estação | Intel Core i7-12700 (10C/20T) · **NVIDIA RTX 5060 Ti 16 GB** (Blackwell) · 64 GB RAM | Treino (QLoRA) + serving principal |
| Borda | Apple Mac Mini M4 · 16 GB | Inferência on-device (Metal) |

> Atencao: RTX 50xx (Blackwell, sm_120) exige CUDA 12.8+ e versoes recentes de Unsloth/bitsandbytes.
> Recomenda-se validar com treino fumaca antes do treino completo.

### Ambiente validado (F0 — gate Blackwell PASSOU em 31/05/2026)

Stack exato em que o treino-fumaça QLoRA 4-bit (`scripts/smoke_qlora.py`) rodou sem OOM
na RTX 5060 Ti (sm_120), em `.venv` isolado (Python 3.12.2, WSL2 Ubuntu/glibc 2.39):

| Componente | Versão | Observação |
|---|---|---|
| torch | `2.10.0+cu128` | índice `cu128`; `arch_list` inclui `sm_120` |
| CUDA build | 12.8 | capability detectada `(12, 0)` |
| unsloth | `2026.5.9` | fixa `torch<2.11`; FA2 ausente, usa Xformers |
| bitsandbytes | `0.49.2` | aviso de cpp-ext (pede torch≥2.11) é **cosmético** — 4-bit funcionou |
| transformers | `5.5.0` | — |
| peft / trl | `0.19.1` / `0.24.0` | — |
| xformers | `0.0.35` | fallback de atenção |
| outlines | `1.3.0` | decodificação restrita |

Resultado do gate (re-validado no modelo de produção **Qwen3-4B-Instruct-2507** via
`unsloth/Qwen3-4B-Instruct-2507-unsloth-bnb-4bit`): 20 passos, loss 2.44→0.34,
~1.5 steps/s, adapter salvo, sem OOM em 16 GB. **F1 (baselines) liberado.**

Serving local e OCR validados (31/05/2026): **ollama 0.24.0** servindo
`qwen3:4b-instruct-2507-q4_K_M` (~3.9 GB VRAM) e `qwen3.5:9b` (~8.4 GB; raciocínio,
rodado com `think=False`); **tesseract 5.3.4** + idioma `por` extraindo texto de recibo
corretamente. SLM principal = Qwen3-4B-Instruct-2507; braço de escala = Qwen3.5-9B.

> Reproduzir: `python -m venv .venv && .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cu128 && .venv/bin/pip install -r requirements.txt && .venv/bin/python scripts/check_env.py && .venv/bin/python scripts/smoke_qlora.py`

## 4. Desenho experimental

5 configuracoes x 2 tarefas:
- (A) LLM puro
- (B) SLM base
- (C) SLM + QLoRA
- (D) Cascata (hipotese principal)
- (E) Escala 7B

Ablacoes:
- limiar de roteamento (tau)
- gramatica on/off
- com/sem QLoRA

Metricas:
- Schema Adherence Score (SAS)
- score SEO
- F1 por campo
- custo/1k
- latencia TTFT/TPOT p50/p95
- percentual de escalonamento
- TCO e break-even

Estatistica:
- TOST (equivalencia)
- Scheirer-Ray-Hare
- Wilcoxon

Criterio de sucesso:
- cascata com qualidade equivalente ao braco A
- custo <= 30% do baseline
- SAS >= 99%
- latencia local p95 sub-segundo

### Tabela comparativa - Cascata SLM (D) vs Gemini 3.5 Flash (A)

> Provedor dos LLMs: OpenRouter. Braço A (teto) = `google/gemini-3.5-flash`;
> topo da cascata (alvo do escalonamento no braço D) = `deepseek/deepseek-v4-flash`.

> Resultados pendentes: a tabela sera preenchida apos a execucao.
> Delta e vencedor serao calculados ao final.
> Nenhum numero e publicado antes da coleta (integridade cientifica).

| Métrica / Tarefa | Vencedor · Δ | Cascata SLM (D) | Gemini 3.5 Flash (A) |
|---|---|---|---|
| SAS — Tarefa A (SEO) | _pendente_ | — | — |
| SAS — Tarefa B (OCR) | _pendente_ | — | — |
| F1 por campo — OCR | _pendente_ | — | — |
| Score SEO composto | _pendente_ | — | — |
| Latência p95 (ms) | _pendente_ | — | — |
| Custo / 1k consultas (USD) | _pendente_ | — | — |
| % escalonamento ao LLM | _pendente_ | — | — |

> Snapshot (a redigir): resumo de onde a cascata vence (esperado: SAS, custo, latencia) e onde o LLM puro ainda lidera (esperado: ambiguidade alta/fora de dominio).
> Fonte dos numeros: medicoes proprias deste repositorio (results/results.csv).

O padrao reutilizavel desta tabela esta em docs/template-case-study.md.

## 5. Estrutura do repositorio

```
teste-sml/
├── README.md                 # este arquivo (visão geral + como funciona)
├── paper.md                  # preprint estilo arXiv (protocolo científico)
├── PLAN.md                   # estudo experimental detalhado + fundamentação
├── claude.md                 # notas de contexto e roadmap do projeto
├── requirements.txt          # (a criar) deps com versões Blackwell
├── schemas/                  # (a criar) seo_article + ocr_record (JSON Schema)
├── data/                     # (a criar) seo/ e ocr/ (raw, synthetic, gold)
├── src/                      # (a criar) ocr_local, slm_local, llm_api, router, cascade, finetune_qlora, metrics
├── experiments/              # (a criar) run_all + configs por braço
└── results/                  # (a criar) results.csv, stats, figures
```

## 6. Como reproduzir

- F0 Setup - ambiente CUDA 12.8 + Unsloth; treino fumaca; Ollama com Qwen3-4B-Instruct-2507 + Qwen3.5-9B; chave OpenRouter (Gemini 3.5 Flash + DeepSeek v4 flash).
- F1 Baselines - rodar bracos A e B; medir custo/latencia/SAS.
- F2 Dados - destilar dataset SEO; anotar gold OCR.
- F3 Fine-tuning - QLoRA 3B (C) e 7B (E).
- F4 Cascata - roteador + decodificacao restrita (D) + ablacoes.
- F5 Analise - testes estatisticos, TCO/break-even, figuras.
- F6 Entregavel - framework de decisao + redacao dos capitulos 3 e 4 do TCC.

Comandos atuais:

```bash
rtk proxy .venv/bin/python experiments/run_all.py --seed-smoke --tasks seo,ocr --reps 1 --rag
rtk proxy .venv/bin/python experiments/run_all.py --dataset data/ocr/test/ocr.jsonl --tasks ocr --arms B,D_RAG --reps 3 --overwrite
```

O segundo comando exige dataset real no contrato `{prompt, gold, relevant_doc_ids?}` e grava `results/results.csv`. Para rodar `A` ou escalonamento em `D`, tambem exige `OPENROUTER_API_KEY`; para `B/C/E`, exige Ollama local com os modelos configurados.

## 7. Documentos do projeto

- paper.md - preprint estilo arXiv (resumo, related work, metodologia, protocolo e referencias verificadas).
- PLAN.md - estudo detalhado: modelos, tecnicas, orcamento de VRAM e justificativas.
- claude.md - notas internas de contexto e roadmap do projeto.
- docs/datasets.md - fontes confiaveis, amostras seed e regra de congelamento dos datasets.
- ../tcc.md - monografia.
- ../material-apoio/ - fontes de pesquisa e relatorios de verificacao de citacoes.

## 8. Base factual

Todas as referencias foram verificadas contra fonte primaria (arXiv/ACL) em 31/05/2026, em duas rodadas adversariais.
A lista completa em formato ABNT esta em PLAN.md (secao 11) e em paper.md.
Itens ainda nao verificados (Marlin, LoRAX, Banking77) nao sao citados.

---
## 9. Autoria

Autor do projeto: Neilton Rocha da Silva.
Nao ha contribuidores de IA listados como autores deste projeto.

Projeto em desenvolvimento (ICMC/USP).
