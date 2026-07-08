# Data Card - teste-sml

## Visao Geral

- Nome do dataset:
- Versao:
- Data de congelamento:
- Responsavel:
- Tarefas cobertas: SEO, OCR, voz opcional

## Fontes

| Fonte | Tarefa | URL | Licenca | Data de acesso | Uso |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

## Composicao

| Tarefa | Train | Val | Test | Total |
|---|---:|---:|---:|---:|
| SEO | 0 | 0 | 0 | 0 |
| OCR | 0 | 0 | 0 | 0 |
| Voz | 0 | 0 | 0 | 0 |

## Campos

### SEO

- `id`
- `split`
- `topic`
- `keywords`
- `prompt`
- `gold`
- `teacher_model`
- `seo_score`

### OCR

- `id`
- `split`
- `dataset_source`
- `image_path`
- `raw_text_path`
- `ocr_engine`
- `prompt`
- `gold`

### Voz

- `id`
- `split`
- `dataset_source`
- `audio_path`
- `transcript`
- `asr_model`
- `gold`

## Processo De Curadoria

Descrever:

- como exemplos invalidos foram removidos;
- como duplicatas foram detectadas;
- como os splits foram definidos;
- como foi evitado vazamento entre treino, validacao e teste.

## Privacidade E LGPD

Descrever:

- se ha dado pessoal;
- se houve anonimizacao;
- quais dados podem ser enviados a OpenRouter;
- quais dados devem permanecer apenas locais.

## Limitacoes

Descrever:

- tamanho do dataset;
- vies de dominio;
- limitacoes de idioma;
- limitacoes de OCR;
- limitacoes de voz, se aplicavel.

## Hashes E Reprodutibilidade

O arquivo canonico de hashes e `data/manifest.lock.json`.
