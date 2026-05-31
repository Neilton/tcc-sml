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

Este projeto testa se um Small Language Model (SLM, 3-7B), ajustado com QLoRA e usado em cascata, consegue substituir um LLM de fronteira (Gemini 3) em tarefas corporativas.

Hipotese central:
- manter qualidade equivalente
- reduzir custo e latencia
- preservar soberania de dados (LGPD), com execucao local em hardware de consumidor

Tarefas avaliadas (ambas com saida estruturada verificavel):
- Tarefa A - Conteudo SEO: dado um tema, gerar artigo otimizado (front-matter, H1/H2/H3, meta description, densidade de keyword, legibilidade e JSON-LD).
- Tarefa B - OCR para dados: dado texto bruto de OCR, estruturar em CSV e Markdown validos.

## 2. Como a arquitetura funciona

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

### Tabela comparativa - Cascata SLM (D) vs Gemini 3 (A)

> Resultados pendentes: a tabela sera preenchida apos a execucao.
> Delta e vencedor serao calculados ao final.
> Nenhum numero e publicado antes da coleta (integridade cientifica).

| Métrica / Tarefa | Vencedor · Δ | Cascata SLM (D) | Gemini 3 (A) |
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

- F0 Setup - ambiente CUDA 12.8 + Unsloth; treino fumaca; Ollama com Qwen2.5; chave Gemini 3.
- F1 Baselines - rodar bracos A e B; medir custo/latencia/SAS.
- F2 Dados - destilar dataset SEO; anotar gold OCR.
- F3 Fine-tuning - QLoRA 3B (C) e 7B (E).
- F4 Cascata - roteador + decodificacao restrita (D) + ablacoes.
- F5 Analise - testes estatisticos, TCO/break-even, figuras.
- F6 Entregavel - framework de decisao + redacao dos capitulos 3 e 4 do TCC.

## 7. Documentos do projeto

- paper.md - preprint estilo arXiv (resumo, related work, metodologia, protocolo e referencias verificadas).
- PLAN.md - estudo detalhado: modelos, tecnicas, orcamento de VRAM e justificativas.
- claude.md - notas internas de contexto e roadmap do projeto.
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
