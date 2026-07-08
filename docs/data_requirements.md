# Dados Necessarios Para Fechar o Experimento

Este documento define os dados minimos que precisam ser coletados antes de rodar os bracos A-E. A regra e simples: nenhum resultado deve ser interpretado como evidencia cientifica se o dataset, os splits e o manifest nao estiverem congelados antes da execucao.

## 1. Decisoes Que Precisam Estar Fixas

Antes de gerar ou baixar dados:

- professor da destilacao SEO: Gemini 3.5 Flash ou DeepSeek v4 flash;
- modelo local principal: Qwen3-4B-Instruct-2507;
- modelo de escala: Qwen3.5-9B;
- OCR fixo para comparacao principal: Tesseract ou PaddleOCR;
- tamanho final dos splits;
- margem de equivalencia do TOST;
- politica de dados sensiveis/LGPD.

## 2. Tarefa A - SEO

Dados necessarios:

| Campo | Obrigatorio | Descricao |
|---|---:|---|
| `id` | sim | Identificador unico do exemplo. |
| `split` | sim | `train`, `val` ou `test`. |
| `source_kind` | sim | `distilled`, `human_gold` ou `synthetic_seed`. |
| `teacher_model` | sim para destilado | Modelo usado para gerar o artigo. |
| `topic` | sim | Tema do artigo. |
| `keywords` | nao | Palavras-chave alvo. |
| `prompt` | sim | Prompt completo usado no experimento. |
| `gold` | sim para treino/avaliacao | Artigo no schema `seo_article`. |
| `seo_score` | recomendado | Score calculado no momento de curadoria. |
| `license` | sim | Licenca ou justificativa de autoria propria. |
| `notes` | nao | Observacoes de curadoria. |

Minimo pragmatico para o TCC:

- `train`: 50 a 100 artigos destilados e curados;
- `val`: 10 a 20 temas;
- `test`: 20 a 30 temas held-out.

## 3. Tarefa B - OCR

Dados necessarios:

| Campo | Obrigatorio | Descricao |
|---|---:|---|
| `id` | sim | Identificador unico do documento. |
| `split` | sim | `train`, `val` ou `test`. |
| `dataset_source` | sim | Ex.: `sroie`, `cord`, `funsd`, `docile`, `own_anon`. |
| `source_url` | sim | URL primaria ou caminho do documento proprio anonimizado. |
| `license` | sim | Licenca da fonte. |
| `image_path` | sim se houver imagem | Caminho local da imagem fora ou dentro de `data/ocr/images`. |
| `ocr_engine` | sim | Engine usada para produzir `raw_text`. |
| `raw_text_path` | sim | Caminho do texto bruto OCR. |
| `prompt` | sim | Prompt completo usado no experimento. |
| `gold` | sim | Registro no schema `ocr_record`. |
| `contains_personal_data` | sim | `true` ou `false`. |
| `anonymization` | sim se houver dado proprio | Como o dado foi anonimizado. |

Minimo pragmatico para o TCC:

- `train`: 50 a 100 documentos estruturados;
- `val`: 10 a 20 documentos;
- `test`: 20 a 30 documentos.

## 4. Tarefa C - Voz Opcional

Voz nao deve atrasar SEO/OCR. Ela entra como extensao se houver tempo.

Dados necessarios:

| Campo | Obrigatorio | Descricao |
|---|---:|---|
| `id` | sim | Identificador unico. |
| `split` | sim | `train`, `val` ou `test`. |
| `dataset_source` | sim | Ex.: `common_voice`, `fleurs`, `field_recording`, `synthetic_seed`. |
| `audio_path` | sim para audio real | Caminho do arquivo de audio. |
| `transcript` | sim | Transcricao de referencia. |
| `asr_model` | sim para execucao | Modelo ASR local usado. |
| `gold` | sim | Comando no schema `voice_command`. |
| `license` | sim | Licenca da fonte. |
| `contains_personal_data` | sim | `true` ou `false`. |

Minimo pragmatico:

- `test`: 20 comandos de voz em portugues.

## 5. Arquivos Esperados

Estrutura recomendada:

```text
data/
  manifest.lock.json
  data_card.md
  seo/
    train/seo.jsonl
    val/seo.jsonl
    test/seo.jsonl
  ocr/
    raw_text/*.txt
    train/ocr.jsonl
    val/ocr.jsonl
    test/ocr.jsonl
  voice/
    test/voice.jsonl
```

## 6. Criterio De Pronto Dos Dados

O dataset esta pronto quando:

- todos os exemplos tem `id`, `split`, `prompt` e `gold`;
- todos os `gold` validam contra o schema da tarefa;
- `train`, `val` e `test` estao separados sem vazamento;
- `data/manifest.lock.json` tem URL, licenca, data de acesso e hash;
- `data/data_card.md` explica origem, limitacoes e tratamento LGPD;
- os dados de teste nao foram usados no fine-tuning nem na calibracao de `tau`.
