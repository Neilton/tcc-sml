# Diagnóstico do TCC v2 para revisão ABNT substantiva

**Data da auditoria:** 12 de agosto de 2026  
**Arquivo auditado, somente leitura:** `/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - primeira-revisao-v2-economia-inferencia-2026-08-16.docx`  
**Escopo:** estrutura, densidade, estilos, campos, referências e prontidão para uma monografia substantiva de aproximadamente 60 páginas. Nenhum DOCX foi alterado.

## Veredito executivo

A v2 é uma base intermediária tecnicamente útil, mas ainda não deve ser apresentada como monografia final de aproximadamente 60 páginas nem como visualmente conforme à ABNT. Ela contém 10.753 palavras no corpo e 1.531 palavras em tabelas, 20 tabelas, 13 desenhos XML, uma imagem inline, 48 entradas após o título “REFERÊNCIAS”, três seções e sete quebras explícitas de página. O capítulo empírico continua sendo um piloto exploratório N=5; a expansão deve aprofundar fundamentação, método confirmatório, roteamento seletivo, análise de erros, economia/TCO e limites, sem fabricar resultados.

## Paginação estimada e incerteza

Não existe render verificável: `render_docx.py` falha porque o conversor `soffice` não está instalado, e não foi feita nova tentativa de Word. Portanto, não há contagem de páginas observada.

Método de estimativa: 12.284 palavras equivalentes (corpo+tabelas) divididas por 300–400 palavras por página acadêmica de miolo, faixa que considera Arial 11, espaçamento 1,15 e presença de quadros. Resultado: aproximadamente 31–41 páginas de conteúdo textual. Capa, folha de rosto, resumo, abstract, listas, sumário, referências, apêndices e áreas ocupadas por figuras podem elevar a paginação, mas tabelas densas também podem refluír de modo imprevisível. A incerteza é de pelo menos ±20%; somente render paginado e inspeção visual podem confirmar.

Para atingir cerca de 60 páginas substantivas, o plano deve adicionar conteúdo necessário — sobretudo revisão source-first, protocolo confirmatório, política de roteamento, métrica/estatística, erros, TCO e apêndice de reprodutibilidade — e não ampliar fonte, espaçamento ou repetição.

## Estrutura e densidade

- Pré-textuais detectados: capa/bloco institucional, resumo (212 palavras), abstract (212 palavras) e sumário com campo TOC.
- Capítulo 1: contextualização 301 palavras; justificativa 537; questão/objetivos 464. Precisa explicitar contribuição, escopo documental e separação piloto versus confirmação.
- Capítulo 2: boa amplitude temática, porém fragmentado; vários títulos numerados usam estilo `normal`, não estilos hierárquicos. Faltam aprofundamento de Document AI, selective prediction/calibração, custo/energia e revisão humana.
- Capítulo 3: mistura protocolo planejado e evidência observada; deve virar método confirmatório reprodutível, com decisões/gates visíveis.
- Capítulos 4/5: contêm o piloto e ressalvas, mas não substituem resultados confirmatórios. Devem manter tabelas B/C e reservar R/L/D como pendentes.
- Pós-textuais: 48 parágrafos após “REFERÊNCIAS”. Não foi detectado apêndice/anexo formal; logs, schemas, prompts, tabelas extensas e checklist de reprodutibilidade devem migrar para apêndices/anexos.

## Formatação observada

- Papel A4, retrato, três seções.
- Seção 1: margens esquerda/direita 3,0 cm; superior/inferior 2,5 cm.
- Seções 2–3: esquerda 3,0 cm; direita 2,0 cm; superior 3,0 cm; inferior 2,0 cm. Essa geometria se aproxima do padrão acadêmico corrente, mas a seção 1 é inconsistente com as demais.
- Fonte predominante: Arial; 42.602 caracteres explicitamente Arial e 27.418 herdados.
- Tamanho predominante: 11 pt; há 22, 14, 13 e 9 pt em funções específicas.
- Espaçamento: 297 parágrafos em 1,15; não é possível afirmar aderência institucional a 1,5 sem decisão do curso.
- Recuo: a maior parte herda ou não registra primeiro recuo; 15 parágrafos têm recuo negativo. A padronização de 1,25 cm exige auditoria por papel sem sobrescrever listas/referências.
- Estilos: 300 parágrafos `normal`, apenas 4 `Heading 1`, 13 `Heading 2` e 5 `Heading 3`. Muitos títulos numerados 2.x usam `normal`, prejudicando numeração, navegação e sumário.
- Campos: TOC e dois PAGEREF; `w:updateFields=true`. Sem Word/render, o texto cacheado do sumário e a paginação não foram confirmados.
- Numeração progressiva: há lacuna visível entre 2.5 e 2.7 e mistura de títulos numerados/não numerados. Deve ser reconciliada segundo NBR 6024:2012 e template do curso.
- Figuras: 13 desenhos XML, mas apenas uma imagem inline; é necessário inventário de legendas/fontes e correspondência com listas. Não se presume que todos os desenhos sejam figuras acadêmicas.

## Elementos ABNT/institucionais

Não foi localizado no repositório um manual ou template específico USP/ESALQ/PECEGE/MBA. Foram encontrados apenas dois TCCs de referência e `teste-sml/docs/template-case-study.md`, que não substituem norma institucional. A decisão institucional permanece pendente.

Baseline source-check em 12/08/2026: NBR 14724:2024 (estrutura/apresentação), NBR 6023:2025 (referências), NBR 10520:2023 (citações) e NBR 6024:2012 (numeração progressiva). A USP publica “Diretrizes para apresentação de dissertações e teses da USP: parte I (ABNT), 5. ed., 2024”, mas esse manual pode não reger o MBA/TCC. Qualquer manual específico do curso terá precedência após confirmação formal.

Itens a verificar binariamente no próximo ciclo: capa, folha de rosto e ficha/folha de aprovação exigidas; resumo/abstract e palavras-chave; listas de figuras/tabelas/siglas; sumário atualizado; paginação exibida a partir do ponto institucional; títulos sem indicativo numérico; citações diretas/indiretas; referências completas; apêndices do autor e anexos externos corretamente identificados.

## Citações e referências

- 48 entradas foram detectadas após “REFERÊNCIAS”; quantidade não implica completude ou correspondência.
- O detector simples encontrou 24 padrões parentéticos, mas não cobre citações narrativas, múltiplos autores nem tabelas. É obrigatória reconciliação bidirecional: toda citação no texto deve ter referência e toda referência deve ser citada ou removida.
- Persistem fontes com naturezas diferentes: artigos revisados por pares, preprints, documentação/benchmark de fornecedor, position papers e casos comerciais. O tipo de evidência deve ficar visível no texto e nas caixas de caso.
- RouteLLM deve ser descrito como roteamento aprendido com preferências para trade-off qualidade/custo, sem entropia ou limiar universal.
- Artificial Analysis deve ser snapshot externo datado de custo/desempenho, separado do TCO local e do CORD. Não permite custo por documento sem tokens, imagem e saída reais.

## Lacunas críticas

1. Decisão formal sobre manual específico do MBA/TCC.
2. Hierarquia/numeração e sumário não confiáveis por uso excessivo de estilo `normal`.
3. Ausência de render/paginação observada e QA visual.
4. Revisão bibliográfica ainda insuficiente em selective prediction, calibration, Document AI, energia/TCO e human-in-the-loop.
5. Capítulo central de roteamento seletivo ainda curto frente à tese.
6. Ausência de baseline L e resultados R/D; qualquer figura desses braços deve permanecer template pendente.
7. Referências e citações ainda não reconciliadas segundo NBR 6023/10520.
8. Apêndice de reprodutibilidade e anexos de evidência externa ainda não estruturados.

## Correção material obrigatória antes de figuras ou v3

A Tabela 12 da v2 diverge dos logs-fonte. Nos arquivos `ocr-routing-poc/cord_pilot/runs/audit/B-n5-success-001/metrics.json` e `C-n5-success-001/metrics.json`, os documentos integralmente corretos são `validation:50` e `validation:87`; `validation:84`, `validation:15` e `validation:49` são incompletos em ambos os braços. A v2 marcou `validation:87` como parcial e `validation:49` como completo. O agregado 2/5 permanece correto, mas a atribuição por documento está errada.

Esta correção é bloqueadora: nenhuma figura por documento nem futura v3 pode ser gerada por transcrição da Tabela 12. O processo deve recomputar tabelas diretamente dos dois `metrics.json`, verificar IDs/hashes e registrar um teste de regressão. A v2 auditada permanece inalterada.

Nomenclatura futura: usar exclusivamente R/B/C/L/D. A–E e modelos preview/aliases são desenho histórico e devem ser rotulados como tal, não como braços ativos.

## Evidência da auditoria

Relatório estrutural bruto: `/home/neilton/dev/tcc-sml/teste-sml/artifacts/docx-economy-v2/abnt-audit.json`. A auditoria foi somente leitura; nenhuma alegação de conformidade visual é feita.
