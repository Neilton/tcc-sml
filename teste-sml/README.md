# Qwen3-VL 4B para revisão SEO e OCR em português

## Objetivo do trabalho

Este TCC testa a hipótese de que um único modelo multimodal pequeno pode executar duas tarefas diferentes em hardware de consumidor:

1. receber um artigo existente e reescrevê-lo com melhor qualidade textual e SEO;
2. receber imagens de recibos, notas e comprovantes PT-BR e devolver a transcrição completa e campos estruturados.

O modelo escolhido é o Qwen/Qwen3-VL-4B-Instruct, ajustado com um único adapter QLoRA multitarefa. A GPU-alvo é a NVIDIA RTX 5060 Ti de 16 GB.

## Hipótese e critérios

O experimento só será considerado bem-sucedido se:

- OCR: acurácia textual max(0, 1 - WER) maior ou igual a 0,80;
- OCR: macro-F1 por campo maior ou igual a 0,80;
- OCR e SEO: Schema Adherence Score maior ou igual a 0,99;
- SEO: ganho de pelo menos 0,10 no score offline;
- SEO: artigo otimizado preferido ou empatado por avaliadores cegos em pelo menos 60% dos pares, sem perda factual crítica.

O desempenho do blog será acompanhado por 28 dias antes e depois, com artigos-controle comparáveis. Impressões, cliques, CTR e posição do Google Search Console são evidência secundária, pois sofrem influência externa.

## Arquitetura

                             Qwen3-VL-4B-Instruct
                           + adapter QLoRA multitarefa
                                    |
                      +-------------+-------------+
                      |                           |
                 <TASK_SEO>                  <TASK_OCR>
          artigo + brief de busca          imagem do documento
                      |                           |
             artigo SEO em JSON       transcrição + campos em JSON

DeepSeek é usado apenas como professor para gerar candidatos SEO. A inferência final não depende de API. Tesseract permanece somente como baseline OCR.

## Estado atual

- RTX 5060 Ti 16 GB e CUDA 12.8 detectados;
- Ollama configurado com qwen3-vl:4b-instruct-q4_K_M;
- stack local: PyTorch, Unsloth, Transformers, TRL, PEFT e bitsandbytes;
- toolkit CUDA 12.8.93 local em .cuda/ para compilação JIT dos kernels;
- trainer antigo textual substituído por FastVisionModel;
- smoke multimodal criado;
- dataset SFT exploratório CORD-v1 foi materializado e usado no adapter dedicado;
- resultados exploratórios CORD-v1 foram medidos; o teste confirmatório final e os demais datasets do TCC continuam pendentes.

O download feito pelo Ollama serve para inferência. No primeiro smoke, o Unsloth baixa separadamente o checkpoint 4-bit usado no QLoRA.

## Estudo de caso atualizado

O experimento CORD-v1 foi consolidado em
[`docs/case-studies/2026-08-22-cord-v1-qwen3vl-vs-gemini37.md`](docs/case-studies/2026-08-22-cord-v1-qwen3vl-vs-gemini37.md).
Ele registra a comparação B/C/D/L, o adapter CORD dedicado, os artefatos
reproduzíveis e os limites da conclusão. O resultado atual comprova viabilidade
local e ganho moderado com adaptação específica, mas não paridade global com o
Gemini.

## Contratos de dados

### SEO: data/seo/train/seo.jsonl

Cada linha deve seguir esta estrutura. O objeto output precisa conter todos os campos obrigatórios de schemas/seo_article.schema.json.

    {
      "input": {
        "article": "Artigo original completo",
        "primary_keyword": "palavra-chave principal",
        "secondary_keywords": ["palavra secundária"],
        "search_intent": "informacional"
      },
      "output": {
        "title": "Artigo otimizado e todos os demais campos do schema SEO"
      }
    }

O candidato pode ser gerado pelo professor, mas precisa ser revisado antes do treino.

### OCR: data/ocr/train/ocr.jsonl

Os caminhos de imagem são relativos ao arquivo JSONL:

    {
      "input": {"image": "../images/recibo-001.png"},
      "output": {
        "transcription": "Texto integral do documento",
        "doc_type": "receipt",
        "merchant": "PADARIA SOL",
        "date": "2026-03-12",
        "currency": "BRL",
        "total": 24.90,
        "items": []
      }
    }

PDFs devem ser renderizados por página para PNG/JPEG antes do treino. O gold precisa ser transcrito e conferido por humano; texto produzido pelo Tesseract não é gold.

## Comandos

Criar candidatos SEO a partir de artigos reais, respeitando a trava local de US$ 1:

    python scripts/distill_seo.py --articles artigos.jsonl --max-cost-usd 1

A metodologia, as fontes e os exemplos estruturais usados na rubrica ficam em
data/seo/research/. O corpo de artigos de terceiros não é copiado para treino.

Criar uma fila inicial de 100 documentos OCR para revisão:

    python scripts/prepare_ocr_data.py --limit 100

Antes de abrir a revisão, ajuste somente os limites mecânicos de título/meta:

    python scripts/distill_seo.py --normalize-review data/seo/review/seo.jsonl

Depois, revise e altere somente os exemplos aceitos para review_status=approved:

    python scripts/review_dataset.py --file data/ocr/review/ocr.jsonl
    python scripts/review_dataset.py --file data/seo/review/seo.jsonl --port 8766

O revisor abre em http://127.0.0.1:8765, salva cada alteração de forma atômica
e impede aprovação quando o gold viola o schema. Depois, promova as filas:

    python scripts/distill_seo.py --promote data/seo/review/seo.jsonl
    python scripts/prepare_ocr_data.py --promote data/ocr/review/ocr.jsonl

Validar apenas hardware e dataset:

    bash scripts/run_pipeline.sh --validate-only

Quando os splits existirem, esse comando também mostra o lote efetivo, os
passos estimados por época e o total de passos do teto configurado.

Executar o smoke multimodal de dois passos:

    bash scripts/run_pipeline.sh --smoke-only

Executar piloto curto com dados reais:

    bash scripts/run_pipeline.sh --max-steps 20

Executar com teto de 10 épocas; o treino para após duas épocas sem melhora na
validação, restaura o checkpoint com menor `eval_loss` e executa O/B/C no teste:

    bash scripts/run_pipeline.sh --epochs 10 --early-stopping-patience 2 --skip-smoke

O número de épocas não garante sozinho as metas científicas. O manifesto salva
quantas épocas foram realmente executadas, o melhor `eval_loss` e o checkpoint
selecionado; as metas finais são medidas somente no conjunto de teste congelado.

Auditar todas as metas após preencher `results/results.csv`:

    python scripts/check_thesis.py

As previsões individuais usadas nas métricas ficam em
`results/predictions.jsonl`. Para repetir somente a avaliação:

    python experiments/run_all.py --arms O,B,C

Preparar a avaliação cega SEO para três avaliadores:

    python scripts/blind_seo.py prepare \
      --predictions results/predictions.jsonl \
      --out results/blind \
      --reviewers avaliador1 avaliador2 avaliador3

Envie somente um `reviewer-N.csv` a cada avaliador; não compartilhe
`results/blind/key.json`. Em cada linha, preencha `choice` com `left`, `right`
ou `tie`; em `critical_loss_side`, deixe vazio ou marque `left`, `right` ou
`both`. Depois, consolide e rode o gate:

    python scripts/blind_seo.py collect \
      --dir results/blind \
      --results results/results.csv
    python scripts/check_thesis.py

O gate exige 50 pares SEO únicos. Com o split padrão 70/15/15, isso requer no
mínimo 329 grupos SEO aprovados e distintos antes da promoção; o piloto de 100
pares não basta para confirmar a tese final.

Testar o adapter treinado em SEO ou OCR/PDF:

    python src/multitask_inference.py --task seo --input artigo.json
    python src/multitask_inference.py --task ocr --input comprovante.pdf

Saídas:

- smoke: adapters/smoke-qwen3-vl/;
- treino: adapters/qwen3-vl-tcc-4b/;
- manifesto: training_manifest.json dentro do adapter.

## Protocolo de validação

Separe treino, validação e teste por documento/artigo, nunca por página ou trecho. Congele o teste antes do primeiro treino. Compare:

- O: artigo original / Tesseract;
- B: Qwen3-VL base;
- C: Qwen3-VL com adapter multitarefa;
- T: DeepSeek como teto offline de SEO.

Não use o conjunto de teste para escolher hiperparâmetros. O smoke comprova compatibilidade técnica, não qualidade.
