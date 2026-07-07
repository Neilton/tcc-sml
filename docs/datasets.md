# Plano de Dados e Fontes Confiaveis

Este documento separa tres coisas que nao devem ser misturadas no TCC:

1. **Fontes confiaveis**: bases publicas e documentacao primaria que podem ser citadas.
2. **Amostras seed**: exemplos pequenos, sinteticos e versionaveis para validar schema, prompts e pipeline.
3. **Dataset experimental congelado**: dados baixados/anotados depois, com manifest, hash e split train/val/test.

As amostras neste repositorio **nao sao resultado experimental**. Elas existem para destravar F1/F2 sem depender de download pesado.

## Tarefa A - SEO Estruturado

Fontes primarias recomendadas:

- Google Search Central, SEO Starter Guide.
- Google Search Central, documentacao de dados estruturados para Article.
- Schema.org, tipos `Article`, `BlogPosting` e `FAQPage`.

Uso no projeto:

- As fontes definem o checklist objetivo de SEO e os campos do schema.
- Os artigos de treino devem ser destilados por LLM professor e filtrados por `seo_score`.
- O conjunto de teste deve usar temas held-out, sem vazamento de tema para treino.

Amostra seed:

- `data/seo/gold/seo_seed.json`

## Tarefa B - OCR para Registro Estruturado

Fontes primarias recomendadas:

- SROIE / ICDAR 2019 Robust Reading Challenge on Scanned Receipts.
- FUNSD, Form Understanding in Noisy Scanned Documents.
- CORD, Consolidated Receipt Dataset for Post-OCR Parsing.
- DocILE, Document Information Localization and Extraction.

Uso no projeto:

- Usar a mesma engine OCR em todos os bracos para isolar a variavel: o modelo de linguagem.
- Converter cada documento para pares `raw_text -> gold JSON`.
- Registrar origem, licenca, split e hash dos arquivos baixados.

Amostras seed:

- `data/ocr/raw_text/receipt_seed_001.txt`
- `data/ocr/gold/ocr_seed.json`

## Tarefa C - Voz Local (Opcional)

Esta tarefa adiciona um eixo de voz sem desviar a tese principal. A formulacao mais segura e:

> audio em portugues -> ASR local pequeno -> transcricao -> SLM local -> comando estruturado.

Assim, o componente de voz mede soberania e latencia local, enquanto o SLM continua sendo avaliado por saida estruturada.

Fontes primarias recomendadas:

- Mozilla Common Voice Portuguese, para fala transcrita com licenca aberta.
- Google FLEURS Portuguese, para ASR multilíngue e comparacao padronizada.

Metricas:

- WER/CER do ASR local.
- SAS do comando estruturado.
- acuracia de intent e F1 de slots.
- latencia local p50/p95.

Amostra seed:

- `schemas/voice_command.schema.json`
- `data/voice/gold/voice_commands_seed.json`

## Regra de Integridade

- Nao citar dataset derivado de Kaggle/Hugging Face quando houver pagina oficial ou paper primario.
- Nao commitar imagens/audio grandes.
- Antes de rodar F1/F2 real, criar `data/manifest.lock.json` com URL, licenca, data de acesso, split e hash.
- Amostras sinteticas devem permanecer marcadas como `source_kind: synthetic_seed`.
