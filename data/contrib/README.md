# Guia de contribuição de dados — tcc-sml

Este guia explica como gerar dados para os 3 cenários do experimento. Cada
pasta tem um **exemplo preenchido** — copie o exemplo, troque o conteúdo e
mantenha exatamente a mesma estrutura.

> ⚠️ **Os arquivos `exemplo_*` são fictícios.** Servem só para mostrar a
> estrutura/formato esperado (campos, schema, nível de detalhe). Eles **não
> são dados do dataset** e não devem ser usados no treinamento — cabe aos
> contribuidores gerarem os dados reais.

| Cenário | Pasta | Exemplo | Schema de validação |
|---|---|---|---|
| A — Artigo SEO | `seo/` | `exemplo_seo_row.json` | `schemas/seo_article.schema.json` |
| B — Recibo/OCR | `ocr/` | `exemplo_ocr_row.json` + `exemplo_recibo.txt` | `schemas/ocr_record.schema.json` |
| C — Comando de voz | `voice/` | `exemplo_voice_row.json` | `schemas/voice_command.schema.json` |

## Regras gerais (valem para todos os cenários)

1. **Um arquivo JSON por lote**, contendo uma **lista** de linhas no formato do exemplo.
2. **Sem dados pessoais reais.** Nomes, CPF/CNPJ, endereços e telefones devem ser
   fictícios ou anonimizados. Marque `contains_personal_data` e `anonymization`.
3. **Declare a licença/origem** (`license`, `source_url`). Conteúdo de autoria
   própria → `"autoria_propria"`.
4. Idioma: **pt-BR** por padrão.
5. Valide antes de enviar: `python scripts/validate_contrib.py <arquivo.json>`

## Cenário A — Artigo SEO (`seo/`)

O campo `gold` é o artigo completo e deve obedecer ao schema:
- `title`: 20–70 caracteres
- `meta_description`: até 155 caracteres
- `key_takeaways`: ≥ 4 itens
- `headings`: exatamente 1 H1 (`level: 1`) + subtítulos H2/H3
- `body`: Markdown com ≥ 600 palavras
- `tables`: ≥ 2 tabelas, cada uma com `source` (fonte citada)
- `faq`: ≥ 6 pares pergunta/resposta
- `jsonld`: um objeto `Article` e um `FAQPage`

Escolha temas variados (saúde, finanças, viagem, tech...) — o modelo aprende a
**forma** do artigo, não um nicho. Um tema não deve se repetir entre contribuidores.

## Cenário B — Recibo/OCR (`ocr/`)

Duas partes por documento:
1. **Texto bruto** (`.txt`): o texto como sai do OCR — pode (e deve) ter ruído,
   quebras estranhas, valores com vírgula. Se você tem a foto do recibo, rode
   `tesseract foto.jpg saida -l por` e use o `.txt` resultante.
2. **Gold** (campo `gold` no JSON): a estrutura **correta** lida por um humano:
   `doc_type`, `merchant`, `date` (AAAA-MM-DD), `address`, `currency`, `total`
   e `items` (cada item: `description`, `quantity`, `unit_price`, `amount`).
   `merchant`/`date` são opcionais no schema, mas **preencha sempre que o
   documento tiver** — recibos brasileiros têm.

## Cenário C — Comando de voz (`voice/`)

Frases em pt-BR que uma pessoa falaria para o sistema, com a interpretação
estruturada em `gold`:
- `transcript`: a frase exata (minúsculas, sem pontuação especial)
- `intent`: um de `create_seo_article`, `extract_ocr_record`,
  `summarize_document`, `search_dataset`, `unknown`
- `slots`: parâmetros extraídos da frase (`topic`, `keyword`, `doc_type`...)
- `audio_path`: caminho do `.wav` se houver gravação; `null` se só texto

Varie a formulação: pedidos diretos, informais, com hesitação, com e sem
parâmetros — é isso que torna o dataset útil.

## Quantidades-alvo por contribuidor

- SEO: 2–5 artigos (temas combinados antes, para não repetir)
- OCR: 5–20 recibos/notas
- Voz: 10–30 frases

## Entrega

Envie os arquivos nomeados como `<cenario>_<seunome>_<lote>.json`
(ex.: `ocr_maria_01.json`) + os `.txt`/`.wav` referenciados.
