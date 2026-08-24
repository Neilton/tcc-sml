# Dados para treino de artigos SEO

## Objetivo do conjunto

Treinar o modelo para **revisar um artigo existente** e devolver um artigo
publicável, útil para a pessoa leitora e tecnicamente pronto para SEO. Não é
um conjunto para gerar páginas em massa a partir de uma palavra-chave.

Cada exemplo deve ser um par `brief + artigo original` → `artigo final
revisado por humano`. O artigo final precisa ter valor próprio: experiência,
exemplos, análise, fontes ou dados verificáveis. Não use textos copiados sem
licença nem uma reescrita superficial de páginas de terceiros.

## Quantidade necessária

| Etapa | Exemplos aprovados | Uso |
| --- | ---: | --- |
| Piloto técnico | 50 | Confirma que o formato, o treino e a inferência funcionam. Não mede qualidade editorial. |
| Primeiro fine-tuning útil | 200–300 | Já ensina o formato e o estilo se os exemplos forem diversos e revisados. |
| Meta recomendada | 500–1.000 | Melhor cobertura de intenções, nichos e tipos de artigo. |
| Por combinação crítica | 30+ | Cada combinação importante de idioma, nicho e intenção de busca. |

Reserve antes do treino **15% para validação** e **15% para teste**. O mesmo
assunto, URL de origem ou versão do artigo deve existir em apenas um split.

Os 10 registros aprovados hoje em `data/seo/review/seo.jsonl` são gold válido,
mas não são suficientes. Os 233 arquivos em `data/seo/articles/` são resumos
curtos e atualmente não devem entrar no treino.

## Formato do arquivo

Use JSONL UTF-8: um objeto por linha, sem vírgula entre linhas. Salve em:

```text
data/seo/review/seo.jsonl    # fila para revisão
data/seo/train/seo.jsonl     # aprovados para treino
data/seo/val/seo.jsonl       # validação
data/seo/test/seo.jsonl      # teste, nunca usado no treino
```

O carregador exige `input.article`, `input.primary_keyword` e um objeto
`output` válido contra `schemas/seo_article.schema.json`. Os demais campos de
`input` são recomendados: eles entram no prompt e dão contexto ao modelo.

```json
{
  "id": "seo-000123",
  "review_status": "approved",
  "input": {
    "article": "Texto original completo, autorizado e factual.",
    "primary_keyword": "como escolher café especial",
    "secondary_keywords": ["café especial para iniciantes", "grãos de café"],
    "search_intent": "informacional",
    "audience": "pessoas no Brasil comprando o primeiro café especial",
    "locale": "pt-BR",
    "funnel_stage": "consideration",
    "content_type": "guia prático",
    "brief": "Explique critérios de escolha e limites de orçamento; não recomende marcas sem teste.",
    "author_context": "A autora testou 12 grãos em coador V60 durante três meses.",
    "allowed_internal_links": [
      {"title": "Como moer café em casa", "url": "https://exemplo.com/moer-cafe"}
    ],
    "source_url": "https://exemplo.com/rascunho/cafe-especial",
    "source_license": "autoria própria"
  },
  "output": {
    "title": "Como Escolher Café Especial: Guia Prático para Iniciantes",
    "keywords": ["como escolher café especial", "café especial para iniciantes"],
    "meta_description": "Veja como escolher café especial pelo frescor, torra e método de preparo, sem pagar mais por detalhes que não fazem diferença.",
    "key_takeaways": ["...", "...", "...", "..."],
    "headings": [{"level": 1, "text": "..."}, {"level": 2, "text": "..."}],
    "body": "Artigo completo em Markdown, com links e citações verificáveis.",
    "tables": [],
    "faq": [],
    "jsonld": [{"@type": "Article"}],
    "sources": [{"title": "Fonte verificável", "url": "https://fonte.exemplo"}],
    "image_alt_suggestions": ["Pessoa preparando café em coador V60"]
  },
  "review": {
    "reviewer": "identificador do revisor",
    "reviewed_at": "2026-07-16",
    "checks": {
      "facts_verified": true,
      "sources_verified": true,
      "human_value_present": true,
      "rights_confirmed": true,
      "schema_valid": true
    }
  }
}
```

Não invente `source_url`, licença, testes, experiência, autor ou fontes. Se
um dado não existe, omita o campo opcional ou descarte o exemplo.

## Regras do artigo gold (`output`)

O output deve obedecer integralmente ao schema do projeto. Em especial:

- exatamente um heading de nível 1; título e H1 devem prometer o mesmo tema;
- título com 20–70 caracteres e meta description com 50–155;
- pelo menos quatro `key_takeaways` específicos;
- `sources` no formato `{"title": "...", "url": "https://..."}`;
- JSON-LD contém `Article` e corresponde ao conteúdo visível;
- tabela e FAQ só quando resolvem uma necessidade real; ambos podem ser vazios;
- corpo em Markdown completo: como referência editorial, 800–1.800 palavras
  para um guia normal, ou o tamanho necessário para resolver a intenção;
- toda afirmação factual relevante tem fonte verificável ou é claramente
  atribuída à experiência documentada no brief.

Não inclua no gold frases vagas como “no mundo acelerado de hoje”, conclusões
que apenas repetem o texto, keyword stuffing, nem recomendações sem critério.

## Diversidade que o conjunto precisa ter

Distribua os exemplos por intenção, em vez de acumular resumos de livros:

| Dimensão | Cobertura mínima na meta de 500 exemplos |
| --- | --- |
| Intenção | informacional, comparativa/comercial, transacional e navegação/local quando aplicável |
| Formato | guia, explicação, comparação, checklist, tutorial, estudo de caso e atualização factual |
| Tamanho | curto útil (600–900), padrão (900–1.800) e profundo (1.800–3.000), conforme a intenção |
| Assunto | nenhum tema ou autor representa mais de 15% do conjunto |
| Voz | pelo menos 3 autores/linhas editoriais reais, preservando consistência dentro de cada exemplo |
| Língua/localidade | separar `pt-BR` de outros idiomas; não misturar tradução com texto nativo sem marcar |

Para temas de saúde, finanças, direito, segurança ou infância, use revisão de
especialista e fontes primárias/autoridades. Esses exemplos não podem ensinar
o modelo a dar aconselhamento individual.

## Processo de produção

1. Colete apenas texto próprio, licenciado ou com autorização registrada.
2. Escreva o brief e preserve o artigo original completo no `input`.
3. Produza o output com editor humano responsável por fatos, voz e fontes.
4. Valide o schema e revise os cinco checks em `review.checks`.
5. Remova duplicatas e variantes do mesmo assunto antes de dividir os splits.
6. Marque `review_status: "approved"` e promova com o fluxo existente.

Validação local do conjunto aprovado:

```bash
python scripts/review_dataset.py --file data/seo/review/seo.jsonl --port 8766
python scripts/distill_seo.py --promote data/seo/review/seo.jsonl
bash scripts/run_pipeline.sh --validate-only
```

## Critério de aceite

Um exemplo entra no treino somente se: tem direito de uso comprovado; responde
uma intenção clara; preserva fatos; possui valor humano identificável; passa o
schema; não duplica tema/URL em outro split; e foi aprovado por revisor humano.

O fine-tuning melhora consistência de formato e estilo. Ele não substitui
pesquisa, checagem factual, fontes atuais nem edição final humana.
