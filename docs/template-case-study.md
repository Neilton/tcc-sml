# Template de artigo de teste/caso (estilo comparativo SEO)

> Aprendido de: digitalapplied.com — "Claude Opus 4.8 vs Gemini 3.5 Flash: AI Agent Routing" (28/05/2026).
> Uso duplo neste projeto:
> 1. **Formato dos nossos papers de teste/caso** (ex.: "Cascata SLM vs Gemini 3: Roteamento por Confiança").
> 2. **Referência de saída da Tarefa A** — este é exatamente o tipo de conteúdo comparativo otimizado para SEO que o nosso SLM deve aprender a gerar (front-matter, headings, FAQ schema, key takeaways, tabelas com fonte).

---

## Por que essa estrutura funciona (10 princípios)

1. **Rejeite o binário** — abra com a premissa que o leitor espera ("qual é melhor?") e reframe ("qual papel cada um joga"). No nosso caso: não "SLM vs LLM, quem vence", mas "onde usar cada um".
2. **Dado primeiro, interpretação depois** — benchmarks/tabelas antes da análise.
3. **Caveats viram títulos de seção** — não esconda o asterisco (ex.: "O asterisco da eficiência").
4. **Roteamento como princípio organizador** — toda seção escala até a matriz de decisão.
5. **Quantifique a incerteza** — distinga "vantagem real" de "depende da metodologia".
6. **Custo = resultado, não tokens** — reframe preço para custo por desfecho (TCO).
7. **Amarre a padrões de produção** — ligue cada benchmark a uma forma de carga real (extração, orquestração, SEO).
8. **Decisão em formato duplo** — guia narrativo + tabela de roteamento.
9. **Cite tudo** — atribua cada número à fonte primária (no nosso caso: nossas medições + refs verificadas).
10. **Termine em ação** — conclua com o que fazer, não com quem "vence".

---

## Esqueleto replicável (adaptado ao nosso domínio)

```
TÍTULO: [Abordagem A] vs [Abordagem B]: [Tarefa/Aplicação]
  ex.: "Cascata SLM (Qwen2.5-3B) vs Gemini 3: Extração estruturada de OCR"

LEDE (2-3 frases)
  - rejeita o enquadramento falso ("qual modelo é melhor")
  - reframe a pergunta real ("qual papel cada um joga no stack")
  - antecipa a conclusão surpreendente (custo proporcional à complexidade)

KEY TAKEAWAYS (4-5 pontos numerados, cada um com lead em negrito)
  1. posicionamento / categoria de peso (3B local vs fronteira em nuvem)
  2. ressalva do preço de tabela (custo por token != custo por desfecho)
  3. modo de falha (alucinação de formato / queda fora do domínio)
  4. vitória genuína do SLM (paridade em tarefa restrita; SAS≈100%)
  5. recomendação arquitetural (rote por papel: cascata)

01 — CONTEXTO E ESPECIFICAÇÕES
  - parágrafo de posicionamento
  - tabela lado a lado (modelo | parâmetros | local? | custo | contexto | latência)
  - fecho ligando a sistemas de agente/produção

02 — ONDE O SLM GANHA (ou empata)
  - benchmark + deltas (F1, SAS) com direção e magnitude
  - tabela head-to-head (métrica | SLM | LLM | delta)
  - subseções por família de tarefa (SEO; OCR->CSV)
  - discussão de velocidade/latência (TTFT/TPOT)

03 — O ASTERISCO / RESSALVA
  - caveat principal (queda fora do domínio, custo de engenharia recorrente)
  - callout box com as condições reais de eficiência
  - tabela de "custo real" (cenários: local minimal, local default, API)
  - volta aos modos de falha

04 — ONDE O LLM É DECISIVO
  - maior gap (ambiguidade alta, raciocínio longo, criatividade)
  - confiabilidade/honestidade
  - notas de arquitetura
  - tabela de perfil

05 — FRAMEWORK DE ROTEAMENTO  ← coração do artigo
  - setup narrativo
  - layout em 3 caixas: [SLM workers] | [LLM orquestrador] | [stack misto]
  - tabela de roteamento por tipo de tarefa (7-8 linhas: tarefa | recomendação | modelo | razão)
  - disclaimer de validação ("valide na sua própria carga")

06 — VEREDITO
  - 1 frase por abordagem (paralelismo)
  - callout "veredito final" com data
  - conclusão: "rote por papel, não por quem vence o benchmark"

07 — FAQ (6-8 perguntas, ~150-200 palavras cada)
  - cobrir: qual é melhor?; preço/TCO; alucinação/SAS; quando escalar; soberania/LGPD; multimodal/OCR

RELACIONADOS (3-4 cards com data, contagem de palavras, categoria)

RODAPÉ / CTA
```

---

## Elementos de SEO a replicar (= checklist da Tarefa A)

- **Título**: `[A] vs [B]: [Caso de uso]` — comparativo + aplicação.
- **Meta description** implícita (<=155 chars).
- **Hierarquia**: H1 (título) → H2 (seções `01 —` … `07`) → H3 (subseções/títulos de tabela).
- **Key Takeaways box** (4-5 pontos com lead em negrito) no topo.
- **FAQ schema** (6-8 Q&A) — candidato a structured data.
- **Tabelas com atribuição de fonte** (candidato a table schema).
- **Linkagem interna** (cards de relacionados com metadados).
- **JSON-LD Article** + **FAQPage**.
- **Sinais de autoridade**: byline (autor · papel · data), citações de fonte primária.

> Estes itens viram o **esquema de avaliação da Tarefa A** (`schemas/seo_article.schema.json`): título no formato, meta <=155, presença de Key Takeaways, >=2 tabelas com fonte, FAQ com >=6 itens, JSON-LD Article+FAQPage válidos, hierarquia de headings correta.

---

## Formato e tom
- **Extensão**: ~3.500-4.000 palavras (fora tabelas/rodapé).
- **Tom**: analítico, orientado a dados, pragmático; voz editorial ("nós") com orientação estratégica direta ("times que…").
- **Frases**: mistura de curtas e compostas; travessões para ênfase (no TCC formal, evitar travessões — ver `../claude.md`).
- **Marcadores de convicção usados com precisão**: "decisivo", "real", "consistente"; e de incerteza: "pequeno mas consistente", "depende da metodologia".

---

## Diferença entre o artigo-blog e o paper acadêmico
Este template é para **conteúdo de blog/case (estilo digitalapplied)** — persuasivo, SEO, FAQ, CTA.
Para o **TCC e o `paper.md`** (estilo arXiv), manter rigor acadêmico: voz passiva institucional, sem travessões, sem CTA, referências ABNT/numeradas, e **nenhum resultado antes da execução**. Não misturar os dois registros.

---

## Padrão de tabela: benchmark head-to-head

Padrão para comparar **duas configurações** (ex.: Cascata SLM vs Gemini 3) em várias métricas. Cada linha = uma métrica, com o **vencedor + delta** destacado, e os dois valores.

### Regras do padrão
1. Uma linha por métrica/benchmark; coluna `Vencedor · Δ` com sinal e magnitude (ex.: `+14,1 · Opus`).
2. Δ = valor(B) − valor(A); rotular qual config vence.
3. **Gaps abaixo do limiar de significância** → marcar como *depende de metodologia* (ex.: sub-2 pontos cross-harness).
4. **Sempre citar a fonte** de cada número (no nosso caso: medições próprias + `results/results.csv`; em terceiros: atribuir).
5. Fechar com um **"snapshot"** de 1-3 frases resumindo o padrão (onde cada lado ganha).
6. Atenção ao sentido da métrica: em latência/custo, **menor é melhor** (inverter a leitura do "vencedor").

### Padrão A — markdown (GitHub-friendly), reutilizável

```markdown
| Métrica / Benchmark | Vencedor · Δ | Config A | Config B |
|---|---|---|---|
| <métrica 1>         | +X · <nome> | <valor>  | <valor> |
| <métrica 2>         | ...         | ...      | ...     |

> Snapshot: <onde A vence> ; <onde B vence>. Fonte: <atribuição>.
```

### Padrão B — barras unicode (opcional, para visual)
Cada bloco `█` ≈ 5% (escala 0–100). Útil quando a métrica é percentual:

```
MCP-Atlas (tool use)            +1,4 · Flash
  Flash    ████████████████▋  83,6%
  Opus 4.8 ████████████████   82,2%
```

### Exemplo de referência (dados de TERCEIROS — não são nossos)
Reproduzido de digitalapplied.com, "Claude Opus 4.8 vs Gemini 3.5 Flash" (28/05/2026), apenas como **modelo de formatação**. NÃO usar estes números no TCC.

| Benchmark | Vencedor · Δ | Gemini 3.5 Flash | Opus 4.8 |
|---|---|---|---|
| MCP-Atlas (tool use) | +1,4 · Flash | 83,6% | 82,2% |
| Finance Agent v2 | +4,0 · Flash | 57,9% | 53,9% |
| Terminal-Bench 2.1 (cross-harness) | +1,6 · Flash *(depende de metodologia)* | 76,2% | 74,6% |
| OSWorld-Verified (computer use) | +5,0 · Opus | 78,4% | 83,4% |
| AutomationBench | +1,0 · Opus | 14,5% | 15,5% |
| SWE-bench Pro (code quality) | +14,1 · Opus | 55,1% | 69,2% |
| HLE — no tools (reasoning) | +9,6 · Opus | 40,2% | 49,8% |

> Snapshot (do original): Flash lidera em orquestração de ferramentas e execução paralela; Opus lidera em correção de código, computer use e raciocínio profundo.
> Fonte: figuras de Opus do system card Claude Opus 4.8; figuras de Flash corroboradas por Artificial Analysis, llm-stats, WaveSpeed AI. Gaps sub-2 pontos cross-harness = dependentes de metodologia.

### Aplicação ao nosso caso (a preencher pós-execução)
Métricas das linhas no nosso head-to-head Cascata (D) vs Gemini 3 (A): SAS (SEO), SAS (OCR), F1 por campo, score SEO composto, latência p95, custo/1k, % escalonamento. Ver tabela viva em `../README.md`.
