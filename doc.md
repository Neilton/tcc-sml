# Briefing de geração de dados — tcc-sml

Documento para repassar a quem for contratado para gerar os dados reais do
projeto. Não use ferramentas de IA para inventar/simular esses dados como se
fossem reais — o objetivo aqui é dado real ou coletado de fonte legítima,
revisado por humano.

## Contexto do projeto

Fine-tuning de um modelo pequeno (SLM) para 3 tarefas:

| Tarefa | O que o modelo aprende | Pasta de entrega |
|---|---|---|
| A — SEO | Escrever artigos otimizados para busca, com linguagem natural | `data/contrib/seo/` |
| B — OCR | Estruturar texto de recibo/nota em JSON | `data/contrib/ocr/` |
| C — Voz | Interpretar comando de voz em pt-BR e extrair intenção | `data/contrib/voice/` |

Cada linha entregue vira um exemplo de treino. Quantidade e qualidade
importam mais do que volume bruto — 10 exemplos bem revisados valem mais que
50 rasos.

## Quanto dado é necessário no total (não por lote)

Números abaixo são o **total** para o dataset ficar consistente o
suficiente para fine-tuning (QLoRA em modelo ~4B). Abaixo do mínimo, o
modelo memoriza em vez de generalizar; acima do teto não compensa o custo
de gerar sem antes avaliar o modelo com o mínimo.

| Tarefa | Mínimo viável | Alvo confortável | Fonte principal |
|---|---|---|---|
| A — SEO | 150 artigos | 300–500 artigos | distilação via `scripts/distill_seo.py` (LLM de fronteira) + revisão humana |
| B — OCR | 300 documentos | 700+ documentos | CORD-v2 já processado (`data/ocr/`, ~774 docs) + recibos reais crowdsourced |
| C — Voz | 400 frases | 800–1200 frases | crowdsourcing (este doc) — não há dataset público pt-BR pronto para o domínio |

Regras de consistência do dataset, não só de cada exemplo:

- **Split fixo antes de treinar:** 80% train / 10% val / 10% test, sem
  vazamento (mesmo tema/recibo/frase não pode cair em split diferente).
- **Sem duplicata quase-idêntica.** Rodar dedup por similaridade (ex.:
  hash do texto normalizado) antes de consolidar — texto repetido conta
  como 1 exemplo, não N.
- **Distribuição balanceada por classe/intenção.** Em C, cada `intent`
  precisa de pelo menos 50 exemplos; em B, cobrir pelo menos 4 tipos de
  documento diferentes; em A, nenhum tema pode passar de ~5% do total.
- **20% dos exemplos de cada tarefa reservados como "difíceis"** (ambíguos,
  incompletos, com ruído real) — sem esses casos o modelo só aprende o
  caminho fácil e falha em produção.

## Regras gerais (valem para as 3 tarefas)

1. **Um arquivo JSON por lote**, contendo uma **lista** de linhas no formato
   descrito abaixo.
2. **Sem dados pessoais reais.** Nomes, CPF/CNPJ, endereços, telefones:
   fictícios ou anonimizados. Preencher `contains_personal_data` e
   `anonymization` em cada linha.
3. **Declarar licença/origem** (`license`, `source_url`). Conteúdo de autoria
   própria → `"autoria_propria"`.
4. Idioma: **pt-BR**.
5. Validar antes de entregar:
   `python scripts/validate_contrib.py <arquivo.json>`
   (o script recusa o arquivo se algum campo obrigatório do schema faltar.)
6. Não usar texto gerado por IA sem revisão humana linha a linha — o valor do
   dado é ser real/verificado, não sintético.

## Tarefa A — Artigo SEO (`data/contrib/seo/`)

**O que entregar:** artigos completos, escritos por humano, sobre temas
variados (saúde, finanças, viagem, tecnologia, etc.). Um tema não deve se
repetir entre lotes — combine os temas antes de começar.

**Schema:** `schemas/seo_article.schema.json`. Campos do `gold`:

- `title`: 20–70 caracteres
- `meta_description`: até 155 caracteres
- `key_takeaways`: no mínimo 4 itens
- `headings`: exatamente 1 H1 + subtítulos H2/H3
- `body`: Markdown, no mínimo 600 palavras
- `tables`: no mínimo 2 tabelas, cada uma com `source` (fonte citada)
- `faq`: no mínimo 6 pares pergunta/resposta
- `jsonld`: um objeto `Article` e um `FAQPage`

**Critérios de qualidade (o que rejeita o texto):**
- Frases genéricas de preenchimento ("no mundo atual", "é importante
  destacar", "cada vez mais").
- Repetição mecânica da palavra-chave (keyword stuffing).
- Dado, estatística ou fonte inventada — se citar número, precisa ser real
  e rastreável (linkar a fonte).
- Parágrafo longo demais, sem variação de ritmo.
- Abrir todo artigo com definição óbvia do termo.

**Meta por lote:** 2 a 5 artigos, temas combinados previamente.
**Meta total da tarefa:** ver seção "Quanto dado é necessário no total".

## Tarefa B — OCR de recibo/nota (`data/contrib/ocr/`)

**O que entregar:** recibos/notas fiscais reais (fotografados por você ou já
em posse, sem dado sensível de terceiros) processados em duas partes:

1. **Texto bruto** (`.txt`): resultado real de OCR, com ruído — rode
   `tesseract foto.jpg saida -l por` e use a saída sem "arrumar" o ruído.
2. **Gold** (campo `gold`, schema `schemas/ocr_record.schema.json`):
   estrutura correta lida por humano a partir da imagem original:
   - `doc_type` (obrigatório), `total` (obrigatório)
   - `merchant`, `date` (AAAA-MM-DD), `address`, `currency` — preencher
     sempre que o documento tiver essa informação
   - `items`: lista de `{description, amount, quantity?, unit_price?}`

**Critérios de qualidade:**
- O `gold` precisa bater exatamente com o que está na imagem/nota real —
  não adivinhar valor que o OCR não capturou.
- Anonimizar CPF/CNPJ e nome de pessoa física quando o documento expuser.
- Recibos variados: mercado, farmácia, restaurante, posto, serviço — não
  repetir o mesmo estabelecimento em excesso.

**Meta por lote:** 5 a 20 recibos/notas.
**Meta total da tarefa:** ver seção "Quanto dado é necessário no total".

## Tarefa C — Comando de voz (`data/contrib/voice/`)

**O que entregar:** frases reais em pt-BR (faladas e transcritas, ou digitadas
simulando fala natural) que uma pessoa diria para pedir uma das ações do
sistema. Schema `schemas/voice_command.schema.json`.

- `transcript`: frase exata (minúsculas, sem pontuação especial)
- `intent`: um de `create_seo_article`, `extract_ocr_record`,
  `summarize_document`, `search_dataset`, `unknown`
- `slots`: parâmetros extraídos (`topic`, `keyword`, `doc_type`...)
- `audio_path`: caminho do `.wav` se houver gravação real; `null` se só texto

**Critérios de qualidade:**
- Variar formulação: pedido direto, informal, com hesitação, com e sem
  parâmetros explícitos.
- Incluir alguns exemplos de `intent: unknown` (frase fora do escopo do
  sistema) — o modelo precisa aprender a reconhecer isso também.

**Meta por lote:** 10 a 30 frases.
**Meta total da tarefa:** ver seção "Quanto dado é necessário no total".

## Entrega

- Nomear arquivo como `<tarefa>_<nome-da-pessoa>_<lote>.json`
  (ex.: `ocr_maria_01.json`).
- Rodar `python scripts/validate_contrib.py <arquivo.json>` e só entregar
  se passar sem erro.
- Anexar os `.txt`/`.wav` referenciados junto do JSON.

## Referências no repositório

- `data/contrib/README.md` — guia resumido, mesmo conteúdo em versão curta.
- `data/contrib/{seo,ocr,voice}/exemplo_*` — exemplos **fictícios**, só para
  mostrar o formato esperado (não são dados a copiar/usar).
- `schemas/*.schema.json` — validação formal de cada campo.
- `scripts/validate_contrib.py` — script de validação automática.
