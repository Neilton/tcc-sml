# Modelo multimodal único para revisão SEO e OCR estruturado

**Data:** 14/07/2026  
**Status:** aprovado para implementação em 14/07/2026  
**Modelo-base:** `Qwen/Qwen3-VL-4B-Instruct`

## 1. Objetivo

Demonstrar que um único modelo multimodal pequeno, especializado por QLoRA e
executado localmente em hardware de consumidor, consegue realizar duas tarefas:

1. Revisar um artigo existente para melhorar escrita, naturalidade e SEO sem
   alterar seus fatos.
2. Transcrever recibos, notas e comprovantes PT-BR a partir de PDF ou fotografia
   e extrair seus campos em JSON.

O resultado final será um único artefato: Qwen3-VL-4B-Instruct mais um adapter
multitarefa mesclado. DeepSeek será usado apenas como professor para criar pares
SEO e como referência experimental, nunca como dependência da inferência final.

## 2. Hipótese

Um Qwen3-VL de 4B parâmetros, ajustado conjuntamente nas duas tarefas, mantém
qualidade editorial e estrutural suficiente para uso assistido, alcança acurácia
textual OCR de pelo menos 80% e F1 por campo de pelo menos 80%, com inferência
local e sem enviar artigos ou documentos de produção a terceiros.

## 3. Arquitetura

```text
                         Qwen3-VL-4B-Instruct
                      + adapter QLoRA multitarefa
                                  |
                 +----------------+----------------+
                 |                                 |
              <TASK_SEO>                       <TASK_OCR>
                 |                                 |
 artigo + brief + keywords                 PDF/foto por paginas
                 |                                 |
                 v                                 v
 artigo revisado + metadados          transcricao + campos JSON
```

As tarefas compartilham todos os pesos. O identificador de tarefa e os formatos
de entrada/saida evitam ambiguidade. Os lotes de treino serão balanceados em 1:1
para impedir que o corpus maior domine a otimização.

## 4. Pipeline SEO

### 4.1 Entrada

- artigo original em Markdown ou texto limpo;
- keyword principal e keywords secundárias;
- intenção de busca;
- URL e contexto editorial opcionais;
- métricas prévias do Google Search Console quando o artigo já estiver publicado.

### 4.2 Dataset

O professor DeepSeek recebe cada artigo original e o brief SEO e devolve uma
versão revisada. Uma amostra mínima de 10%, nunca inferior a 50 artigos, será
revisada manualmente. Artigos reprovados alimentam a correção do prompt e não
entram no treino.

O split será feito por URL, assunto e intenção de busca, sem versões do mesmo
artigo em treino e teste. O piloto usará 100 pares; a coleta principal buscará
pelo menos 1.000 pares, aproximando-se da ordem de grandeza da literatura SEO.

### 4.3 Saída

```json
{
  "title": "...",
  "slug": "...",
  "meta_description": "...",
  "keywords": ["..."],
  "headings": [{"level": 1, "text": "..."}],
  "optimized_body": "...",
  "faq": [{"question": "...", "answer": "..."}],
  "jsonld": [{"@type": "Article"}],
  "change_summary": ["..."]
}
```

### 4.4 Validação

- JSON Schema e limites técnicos de title/meta;
- estrutura H1/H2/H3, legibilidade e cobertura de keywords sem stuffing;
- preservação de afirmações verificáveis do texto original;
- avaliação cega de clareza, naturalidade, utilidade e fidelidade;
- uma tentativa de reparo pelo mesmo modelo quando o schema falhar;
- revisão humana quando o reparo falhar ou houver divergência factual.

### 4.5 Experimento no blog

Artigos de baixo desempenho serão pareados por tema, idade, impressões e posição.
Metade será otimizada e metade permanecerá como controle. Serão comparados 28 dias
antes e 28 dias depois por diferença-em-diferenças usando impressões, cliques,
CTR e posição média do Search Console. Visualizações isoladas não serão tratadas
como prova causal. O teste online será resultado secundário, pois sazonalidade,
backlinks e atualizações do buscador não são totalmente controláveis.

## 5. Pipeline OCR

### 5.1 Escopo

Somente recibos, notas e comprovantes PT-BR. PDFs digitais, PDFs escaneados e
fotografias são aceitos. Contratos, livros e PDFs arbitrários ficam fora do escopo.

### 5.2 Pré-processamento

- PDF convertido em imagens por página;
- resolução inicial de 300 DPI, configurável para calibração do hardware;
- rotação e contraste corrigidos quando necessário;
- nenhuma engine OCR externa participa da inferência principal.

### 5.3 Dataset

Cada exemplo contém a imagem da página, transcrição humana e gold estruturado.
O split será feito por estabelecimento e template para impedir vazamento visual.
O piloto usará ao menos 100 documentos; a coleta principal buscará 2.000 ou mais
documentos, com exemplos borrados, inclinados e de múltiplas páginas.

### 5.4 Saída

```json
{
  "pages": [{"page": 1, "transcription": "..."}],
  "doc_type": "receipt",
  "merchant": "...",
  "date": "2026-07-14",
  "currency": "BRL",
  "total": 0.0,
  "items": [{"description": "...", "amount": 0.0}]
}
```

### 5.5 Validação

- acurácia textual `max(0, 1 - WER) >= 0,80` no teste congelado;
- macro-F1 por campo `>= 0,80`;
- SAS `>= 0,99`;
- validação de data, moeda, valores não negativos e soma de itens;
- uma tentativa de reparo pelo mesmo modelo para JSON inválido;
- revisão humana para imagem ilegível, inconsistência financeira ou falha repetida.

## 6. Treinamento

O piloto usará `unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit`, QLoRA 4-bit,
`batch_size=1`, gradient checkpointing e sequência inicial de 4.096 tokens. O
tamanho de imagem e a sequência permanecerão configuráveis; serão aumentados
somente quando a medição mostrar truncamento e a VRAM permitir.

O treino terá duas etapas:

1. treino-fumaça multimodal com poucos exemplos para validar CUDA, memória,
   imagem, texto e salvamento do adapter;
2. SFT multitarefa com amostragem balanceada, validação por tarefa e early stop.

O adapter aprovado será mesclado ao modelo-base e exportado como um único modelo
de inferência, por exemplo `qwen3-vl-tcc-4b`.

## 7. Braços experimentais

- **O:** artigo original / Tesseract 5.3.4 como OCR tradicional de referência;
- **B:** Qwen3-VL-4B-Instruct sem ajuste;
- **C:** Qwen3-VL-4B-Instruct com adapter multitarefa;
- **A:** DeepSeek V4 Flash, apenas como professor e teto offline.

Todos usam os mesmos conjuntos de teste. A comparação principal é C versus B;
A mede a distância até o teto, e O representa o processo anterior.

## 8. Critérios de sucesso

O experimento será considerado tecnicamente bem-sucedido quando:

1. OCR atingir simultaneamente acurácia textual e macro-F1 por campo de 80%;
2. SAS atingir 99% nas duas tarefas;
3. o artigo otimizado superar o original em pelo menos 0,10 no score SEO de 0–1;
4. pelo menos três avaliadores cegos, em 50 ou mais pares de teste, preferirem ou
   empatarem a versão otimizada em 60% dos pares, sem perda factual crítica;
5. C superar B nas métricas primárias pelo teste pareado preregistrado, isolando
   o efeito do ajuste multitarefa.

O efeito no Search Console será reportado como validação externa secundária e
não será usado sozinho para confirmar ou refutar a hipótese.

## 9. Falhas e limites

- Um modelo único pode sofrer interferência negativa entre SEO e OCR; o
  balanceamento e as métricas por tarefa tornam esse efeito observável.
- Uma imagem sem informação legível deve resultar em abstinência/revisão, não
  em campos inventados.
- SEO não garante ranking, tráfego ou conversão; mede melhoria controlada do
  conteúdo e observa o efeito online.
- “Escrita humana” significa clareza, naturalidade e qualidade editorial, não
  evasão de detectores de IA.
- O piloto prova viabilidade da pipeline, não os resultados finais da tese.

## 10. Entregáveis de implementação

1. atualizar `README.md`, `paper.md` e schemas para o objetivo multitarefa;
2. substituir os modelos antigos pelo Qwen3-VL-4B-Instruct;
3. criar ingestão de artigos, PDFs e imagens;
4. criar destilação SEO original-versus-otimizado e fila de revisão;
5. criar dataset multimodal conjunto e treinador QLoRA;
6. criar inferência única com seleção por `<TASK_SEO>`/`<TASK_OCR>`;
7. criar avaliação offline, gate dos critérios e coleta do Search Console;
8. executar treino-fumaça, piloto, coleta principal e análise final.
