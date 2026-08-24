# TCC ABNT Substantive 60-Page Revision Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produzir uma nova monografia versionada, substantiva e auditável, com aproximadamente 60 páginas, sem enchimento artificial e sem exceder a evidência disponível.

**Architecture:** A v2 permanece referência imutável. O trabalho avança em quatro trilhas sequenciadas: decisão institucional, revisão source-first, reestruturação de conteúdo/figuras e edição DOCX com gates ABNT/visuais. Resultados confirmatórios só entram quando existirem; até lá R/L/D são templates pendentes.

**Tech Stack:** DOCX/OOXML, runtime workspace `python-docx`, `render_docx.py`, Markdown, Crossref/DOI/URLs oficiais para source-check, JSON/JSONL e artefatos locais do piloto.

## Restrições globais

- Não modificar os DOCXs existentes; criar nova cópia versionada somente na fase de execução deste plano.
- Não executar experimento, GPU, API, OpenRouter, Ollama, cloud, egress ou consulta de segredos sem autorização nova.
- Aplicar NBR 14724:2024, NBR 6023:2025, NBR 10520:2023 e NBR 6024:2012, subordinadas ao manual específico do curso quando confirmado.
- Não alegar conformidade visual sem render e inspeção de todas as páginas.
- A v2 não está ABNT-completa. Conformidade acadêmica, institucional e visual é gate da próxima revisão, não atributo do documento intermediário.
- Não inventar resultados R/L/D, ganho de cascata, custo por documento, energia ou equivalência.
- O plano confirmatório existente permanece preservado em `docs/superpowers/plans/2026-08-12-tcc-confirmatory-experiment-completion-plan.md`.

## Gate 0 — decisão institucional

- [ ] Solicitar ao curso/orientador o manual vigente de TCC MBA/USP/ESALQ/PECEGE e registrar resposta, URL/arquivo, edição e data em `docs/methodology/institutional-format-decision.md`.
- [ ] Comparar o manual específico, se fornecido, com as Diretrizes USP ABNT 5ª ed. 2024 e as quatro NBRs; criar matriz `requisito | fonte | regra binária | precedência | evidência no DOCX`.
- [ ] A matriz deve conter literalmente: margens, fonte, tamanho, espaçamento, recuos, paginação, numeração progressiva de seções, sumário/campos, estrutura NBR 14724:2024, referências NBR 6023:2025 e citações NBR 10520:2023.
- [ ] **Aceite:** autoridade institucional e precedência registradas. **Falha:** usar NBR+Diretrizes USP como baseline provisório e marcar validação final pelo curso como pendente; não declarar conformidade institucional.

## Orçamento substantivo de páginas

| Parte | Faixa alvo | Conteúdo necessário | Proibição |
|---|---:|---|---|
| Pré-textuais | 5–8 | capa, folha de rosto, resumo, abstract, listas, sumário | duplicar resumo ou ampliar espaçamento |
| 1 Introdução | 5–7 | problema, pergunta, hipóteses, contribuição, escopo e mapa do trabalho | antecipar resultados |
| 2 Fundamentação | 14–18 | SLM/LLM, VLM/Document AI, QLoRA, selective prediction, roteamento, evidência externa | empilhar benchmarks heterogêneos |
| 3 Metodologia | 12–15 | dados/gold, braços, roteador, métricas, estatística, TCO/LGPD, reprodutibilidade | tratar protocolo como executado |
| 4 Desenvolvimento/resultados | 8–12 | sistema, piloto N=5, tabelas reais, erros e artefatos; confirmação quando existir | inventar R/L/D |
| 5 Discussão/conclusão | 5–7 | limites, validade, economia de inferência e próximos gates | equivalência sem Δ/poder |
| Referências | 4–7 | somente fontes citadas e completas | referências órfãs |
| Apêndices/anexos | 6–15 | schemas, prompts, logs resumidos, tabelas extensas, protocolos e fontes externas | despejar raw_output com PII |

Meta de 60 páginas é faixa editorial, não critério de qualidade. O aceite depende de cobertura e legibilidade, não de número exato.

## Task 1 — inventário ABNT binário e arquitetura do texto

**Files:**
- Create: `docs/reviews/tcc-abnt-binary-checklist.md`
- Create: `docs/methodology/tcc-60-page-content-map.md`

- [ ] Mapear NBR 14724: elementos pré/textuais/pós-textuais, papel, margens, paginação, fonte, espaçamento e notas; cada linha recebe PASS/FAIL/NA e evidência.
- [ ] Mapear NBR 6024: sequência 1–5, níveis, títulos sem indicativo, alíneas e correspondência com TOC; corrigir no mapa a lacuna 2.5→2.7.
- [ ] Mapear cada seção atual para manter, fundir, reescrever ou mover a apêndice; definir contagem de palavras/faixa de páginas e fonte de evidência.
- [ ] **Aceite:** nenhuma seção existe apenas para aumentar páginas; todo slot tem pergunta, evidência e produto.

## Task 2 — revisão bibliográfica source-first

**Files:**
- Create: `docs/research/tcc-source-ledger.csv`
- Create: `docs/research/tcc-citation-reference-audit.md`

- [ ] Para cada fonte, registrar os campos mínimos aplicáveis: autor ou entidade responsável; título; ano; veículo, evento ou editora quando aplicável; DOI ou URL oficial; e data de acesso para páginas web. Registrar também páginas/volume/número quando existirem, tipo (`revisado por pares|preprint|fornecedor/demo|position paper|caso comercial|regulatório`) e afirmação sustentada/não sustentada.
- [ ] Priorizar artigos primários sobre selective prediction/calibration, routing, PEFT/QLoRA, Document AI, avaliação estruturada, energia e human-in-the-loop.
- [ ] Aplicar gate bibliográfico bidirecional literal conforme NBR 10520:2023 e NBR 6023:2025: cada citação no corpo aponta para exatamente uma referência completa e verificável; cada referência recebe ao menos uma citação no corpo.
- [ ] Exceção somente se o manual institucional permitir: referências não citadas podem ficar em seção separada e explicitamente intitulada **“Bibliografia complementar”**; nunca misturá-las às referências citadas.
- [ ] Verificar citações diretas com página/localizador e citações indiretas sem atribuição excessiva; resolver colisões de autor-ano com sufixos ou elementos distintivos previstos pela norma.
- [ ] Anexos, guias, pastas e materiais fornecidos pelo usuário não podem ser citados como fonte acadêmica por si mesmos: localizar, verificar e citar a origem primária. Se a origem não for encontrada, usar o material apenas como insumo editorial não citado e registrar a limitação.
- [ ] Source-check obrigatório para guia anexado, TRACER e todo número de fornecedor antes de uso.
- [ ] **Aceite:** zero citação sem uma única referência correspondente; zero referência órfã fora de “Bibliografia complementar” autorizada; campos mínimos completos; zero DOI/URL oficial não verificado; tipo de evidência visível; zero material fornecido tratado como fonte sem origem primária.

## Task 3 — capítulo central: Roteamento seletivo SLM–LLM e revisão humana

**Files:**
- Create: `docs/methodology/selective-routing-chapter-draft.md`
- Create: `docs/methodology/selective-routing-policy.yaml`
- Create: `docs/methodology/selective-routing-metrics-matrix.md`

### Política de roteamento

- [ ] Definir score `a(x)` e sinais observáveis sem usar gold final: validade do schema, campos obrigatórios, consistência de total/itens, OOD/layout e confiança calibrada.
- [ ] Especificar: aceite local se `a(x) >= tau` e políticas permitirem; LLM apenas se `a(x) < tau` e egress estiver autorizado; revisão humana para imagem/campo irrecuperável, schema persistentemente inválido, OOD crítico ou egress vedado.
- [ ] Calibrar `tau` exclusivamente em `router_calibration`, fazer sweep qualidade×coverage/custo e congelar config+hash antes de `final_test`; não usar entropia ou `tau=0,7` como regra universal.
- [ ] Registrar logs de rota: document_id/hash, score, regras disparadas, tau, decisão, egress, revisão, custo, timestamps e erro.
- [ ] Cobrir cenários: alta confiança, baixa confiança, campo ausente, ilegível/irrecuperável e OOD.
- [ ] **Aceite:** política executável, todos os destinos totais/exclusivos e nenhuma decisão depende do gold final.

### Matriz de métricas confirmatórias

- [ ] Qualidade: documento integral, campo aplicável, schema validity, hallucination/false-total, exact match de string e numérico somente onde o gold permitir.
- [ ] Roteamento: coverage, selective risk, fallback_rate, `no_external_transfer_rate`, false accept, unnecessary escalation e taxa de revisão humana.
- [ ] Performance: load, TTFT, geração, total, P50/P95, throughput, VRAM e protocolo de warm-up/repetição/contrabalanceamento.
- [ ] Economia: energia medida versus estimada rotulada, custo/documento, custo/documento correto e custo/tarefa; egress em bytes e taxa.
- [ ] Estatística: B/C/L/D no mesmo `final_test`, IC e bootstrap pareado agrupado; Δ e teste de não-inferioridade/equivalência pré-registrados. T-test unilateral isolado nunca prova “paridade”.
- [ ] **Aceite:** cada métrica tem fórmula, denominador, unidade, fonte de dados, handling de failure e figura/tabela destino.

### Ablações pré-registradas

- [ ] B versus C; sem versus com validação de schema; sweep de tau; D versus L; modalidades de prompt apenas se orçamento e N sustentarem.
- [ ] Fixar família de comparações/correção de multiplicidade antes do final_test.
- [ ] **Aceite:** ablações têm hipótese, variável isolada e orçamento; Banking77/MMLU permanecem contexto externo e nunca se combinam numericamente com CORD.

## Task 4 — caixas de casos externos e Artificial Analysis

**Files:**
- Create: `docs/research/external-evidence-case-boxes.md`
- Create: `docs/research/artificial-analysis-snapshot.md`

- [ ] Criar caixas pequenas para RouteLLM, Pecher et al. EMNLP 2025, Lepagnol et al. LREC-COLING 2024, Qwen, Gemma e Phi. Cada caixa: contexto, modelo/tamanho, método/regime, dataset, métrica, benefício reportado, hardware se informado, tipo de evidência e limite de transferência.
- [ ] Incluir TRACER/91,4 somente se source-check confirmar, rotulado produto/demo/benchmark de fornecedor; nunca transportar para CORD.
- [ ] Artificial Analysis: capturar snapshot datado da página oficial `https://artificialanalysis.ai/evaluations/artificial-analysis-intelligence-index?eval-cost=score-vs-compute` e metodologia `https://artificialanalysis.ai/methodology/intelligence-benchmarking`; registrar cost-per-task do Intelligence Index, preços por milhão de tokens e velocidade/tempo somente como benchmark externo.
- [ ] Não converter benchmark externo em custo por documento sem tokens/imagem/saída observados; não substituir L no mesmo `final_test`; separar de TCO local.
- [ ] **Aceite:** tabela compacta de modelos/fontes verificadas, sem gráfico quantitativo heterogêneo.

## Task 5 — matriz de figuras e afirmações

**Files:**
- Create: `docs/editorial/tcc-figure-matrix.md`
- Produce later: `artifacts/tcc-final/figures/`

| Classe | Figuras permitidas | Estado |
|---|---|---|
| Observado local | qualidade B/C por campo, latência instrumentada, VRAM, failures/alucinação N=5 | preencher com dados auditados |
| Desenho metodológico | documento→local→schema/confiança→aceite/LLM/revisão; splits; telemetria | criar como desenho, não resultado |
| Benchmark externo | caixas/tabelas separadas e datadas | rotular fonte/tipo/limite |
| Confirmatório | R/B/C/L/D, IC, cost-quality, quality-vs-coverage/risk-coverage | template pendente até dados |

- [ ] Antes de qualquer figura, corrigir a matriz documento×braço a partir de `runs/audit/{B,C}-n5-success-001/metrics.json`: completos `validation:50` e `validation:87`; incompletos `validation:84`, `validation:15` e `validation:49`. Criar teste que falha se a tabela trocar esses IDs.
- [ ] Usar apenas R/B/C/L/D. Marcar A–E, endpoints preview e aliases como desenho histórico, sem misturá-los aos braços ativos.
- [ ] Matriz observada recomendada: qualidade por campo; schema/falha/alucinação com denominadores próprios; latência pareada por documento; pico VRAM com torch allocated, torch reserved e NVML separados; diagrama do pipeline realmente executado.
- [ ] Manter benchmark externo em matriz separada. Cascata, scatter custo×qualidade e curva risk–coverage permanecem desenho/template pendente até evidência confirmatória.
- [ ] Toda legenda indica `observado|desenho metodológico|benchmark externo|template pendente`, N, denominador e fonte.
- [ ] Permitido: “piloto demonstra viabilidade operacional local”. Proibido: ganho LLM/cascata, equivalência, redução de custo/egress ou generalização sem final_test.
- [ ] **Aceite:** zero gráfico com eixo/número inventado; dados externos nunca compartilham escala quantitativa com CORD N=5.

## Task 6 — reescrita substantiva por capítulo

**Files:**
- Create: `artifacts/tcc-abnt-revision/chapter-drafts/{01-introducao,02-fundamentacao,03-metodo,04-desenvolvimento,05-discussao}.md`

- [ ] Introdução: problema documental, economia de inferência operacional, pergunta, hipóteses condicionais, contribuição e escopo.
- [ ] Fundamentação: consolidar SLM/LLM/VLM, QLoRA, Document AI, roteamento/calibração, revisão humana, casos externos e limites.
- [ ] Metodologia: integrar plano confirmatório, política de roteamento, dados/gold, braços, métricas, estatística, TCO/LGPD e reprodutibilidade; marcar observado/planejado.
- [ ] Desenvolvimento/resultados: preservar integralmente números N=5 e ressalvas; R/L/D ficam pendentes; adicionar taxonomia de erros e caminhos dos logs.
- [ ] Discussão/conclusão: responder apenas viabilidade operacional; explicitar o que exige confirmação e limites de transferência.
- [ ] **Aceite:** faixas de páginas atingidas por conteúdo novo citado e não por repetição/formatação.

## Task 7 — apêndices e anexos

- [ ] Apêndice A: schema/prompt/normalização e hashes; B: protocolo de anotação/splits; C: métricas/estatística; D: reprodutibilidade/comandos; E: tabelas extensas/logs sanitizados.
- [ ] Anexos apenas para materiais externos necessários e licenciáveis; não duplicar artigos/manuais completos.
- [ ] Remover PII, secrets e raw outputs inadequados; manter referência auditável aos arquivos locais.
- [ ] **Aceite:** miolo permanece legível e apêndices distinguem material do autor de anexo externo.

## Task 8 — edição DOCX versionada e requisitos binários

- [ ] Criar nova cópia a partir da v2; reconfirmar hashes das versões anteriores antes/depois.
- [ ] Aplicar manual institucional decidido; na ausência, baseline NBR: A4, margens, fonte, espaçamento, recuos, citações longas/notas, títulos, referências e paginação conforme matriz.
- [ ] Converter títulos para estilos hierárquicos reais, corrigir numeração progressiva, TOC, listas e campos; definir `w:updateFields=true` se Word indisponível.
- [ ] Validar capa, folha de rosto, resumo/abstract/palavras-chave, listas, sumário, referências, apêndices/anexos como PASS/FAIL binário.
- [ ] **Aceite:** OOXML íntegro, estilos consistentes, referências reconciliadas e nenhuma versão anterior alterada.

## Task 9 — QA estrutural e visual

- [ ] Rodar auditoria ZIP/OOXML, seções, estilos, headings, campos, imagens, tabelas, referências/citações, placeholders e afirmações proibidas.
- [ ] Renderizar com runtime workspace em diretório novo; inspecionar todas as páginas a 100%, incluindo capa, sumário, tabelas, figuras, legendas, referências e apêndices.
- [ ] Se `soffice` faltar, registrar erro literal e bloquear a declaração de conformidade visual; não substituir por estimativa.
- [ ] Corrigir clipping, órfãs/viúvas relevantes, páginas vazias, quebras, TOC/listas e contraste; rerenderizar até PASS quando ambiente permitir.
- [ ] **Aceite:** contagem real próxima de 60 com faixa justificada, zero defeito visual e checklist institucional/ABNT fechado.

## Cronograma e caminho crítico

| Checkpoint | Duração | Dependência | Produto |
|---|---:|---|---|
| Manual/matriz normativa | 1–3 dias | resposta do curso | Gate 0 |
| Source-first e ledger | 4–7 dias | acesso às fontes | referências auditadas |
| Roteamento/métricas/figuras | 3–5 dias | plano confirmatório | drafts metodológicos |
| Reescrita capítulos | 7–12 dias | fontes e mapa | capítulos substantivos |
| Apêndices/referências | 3–5 dias | drafts | pacote completo |
| DOCX/QA | 3–6 dias | conteúdo congelado+render | monografia versionada |

Caminho crítico: manual institucional → ledger source-first → arquitetura/roteamento → drafts completos → DOCX → render de todas as páginas. Pesquisa bibliográfica e preparação de apêndices podem ocorrer em paralelo; edição DOCX não começa antes do congelamento do conteúdo.

## Gate final

- [ ] Manual/precedência documentado; quatro NBRs mapeadas.
- [ ] Aproximadamente 60 páginas observadas por render, com densidade substantiva.
- [ ] Política de roteamento, métricas e ablações verificáveis.
- [ ] Todas as citações/referências reconciliadas e classificadas.
- [ ] Figuras honestas e separadas por tipo de evidência.
- [ ] R/L/D não preenchidos sem resultados.
- [ ] QA OOXML e visual PASS; se visual bloqueado, entrega permanece “para revisão”, não “final conforme”.
