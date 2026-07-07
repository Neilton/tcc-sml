# Ablacao RAG Local

Objetivo: medir se contexto recuperado localmente melhora grounding e qualidade sem trocar o modelo base.

Esta ablação é complementar. A hipótese principal continua sendo a cascata SLM -> roteador -> LLM em SEO e OCR.

## Desenho

Braços recomendados:

| Braço | Descrição | Papel |
|---|---|---|
| C | SLM + QLoRA | Base ajustada |
| C_RAG | SLM + QLoRA + RAG local | Mede ganho de grounding |
| D | Cascata | Hipótese principal |
| D_RAG | Cascata com RAG antes do roteador | Opcional |

## Knowledge Base

Seed atual:

- `data/rag/knowledge_base/seo_official_rules.md`
- `data/rag/knowledge_base/ocr_extraction_rules.md`
- `data/rag/knowledge_base/schema_adherence.md`

Esses arquivos são consolidações locais. Para resultado científico, cada afirmação deve remeter a fontes primárias registradas em `data/sources.json` e no manifest real.

## Métricas

- `retrieval_precision_at_3`
- `retrieval_recall_at_3`
- `retrieval_mrr`
- `citation_coverage`
- métricas da tarefa: SAS, score SEO, F1 OCR
- latência adicional do retrieval

## Implementação

- Código: `src/rag_local.py`
- Integração experimental: `experiments/run_all.py`
- Configs: `experiments/configs/C_RAG.yaml` e `experiments/configs/D_RAG.yaml`
- Método atual: TF-IDF cosseno por biblioteca padrão
- Smoke: `python experiments/run_all.py --seed-smoke --tasks seo,ocr --reps 1 --rag`

O método atual é baseline reprodutível. Embeddings, reranking e vector DB só devem entrar depois que o baseline estiver medido.

## Contrato Do Dataset Para Métricas RAG

Para medir retrieval no experimento real, cada item do dataset pode trazer:

```json
{
  "prompt": "consulta usada no braço",
  "gold": {},
  "relevant_doc_ids": ["seo_official_rules.md", "schema_adherence.md"]
}
```

Sem `relevant_doc_ids`, o braço RAG ainda executa, mas só registra qualidade da tarefa e latência; métricas de retrieval ficam ausentes.
