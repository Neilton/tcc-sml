# Contrato de edição — TCC v2 economia de inferência

## Referência e preservação

- Referência visual/estrutural: `/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx`.
- SHA-256 da referência: `4dc531ef7f5bf71ea29ed36b9c94bed07c3441e76722dad2ed36deda4e5ea5a2`; tamanho: 624.529 bytes.
- Original também preserve-only: `/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - final.docx`; SHA-256 `33b1a340569874e5a51b5f4d21c0314e2a37bdc9c5ca94f913fb02c5787ee91d`.
- Evidências: `section-audit.txt`, `template-style-evidence.json`, `fields.txt` e `images.txt` neste diretório.
- Contagem de páginas: não resolvida; LibreOffice ausente e a exportação Word COM da fase anterior bloqueou. O render oficial da v2 terá uma única tentativa.
- Seções: 3; todas A4, retrato. Nenhuma versão antiga pode ser regravada.

## Sistema de página e componentes preservados

- Seção 1: 8,26 × 11,69 pol.; margens L/R 1,18 pol., T/B 0,98 pol.; nova página.
- Seções 2–3: 8,26 × 11,69 pol.; margens L 1,18, R 0,79, T 1,18, B 0,79 pol.; nova página.
- Cabeçalhos das três seções são próprios; rodapés permanecem vinculados. Sem primeira página diferente.
- Preservar capas, elementos pré-textuais, cabeçalhos, rodapés, imagens, relações, numeração, estilos e mobiliário de página.
- Tipografia predominante: Arial. A referência usa extensivamente formatação direta; a v2 não normalizará estilos nem aplicará preset.
- Tabelas existentes mantêm o padrão, bordas, preenchimentos, larguras e fonte da primeira revisão. Novos elementos reutilizam parágrafos/tabelas já existentes; não há segundo sistema visual.

## Fluxo e slots editáveis

- `word/document.xml`, corpo, seção introdutória/resumo: qualificar a tese como hipótese e introduzir economia de inferência operacional.
- `word/document.xml`, Fundamentação Teórica: inserir subseção conceitual de economia de inferência antes de `2.8 Evidência externa e posicionamento`; corrigir RouteLLM e qualificar benchmarks externos.
- `word/document.xml`, Metodologia/Desenvolvimento: reforçar fluxo imagem→VLM→JSON, distinção observado/planejado e quadro conceitual local→validação→aceite/escala.
- `word/document.xml`, Conclusão: enquadrar contribuição e impedir generalizações.
- `word/document.xml`, Referências: garantir RouteLLM com ICLR 2025/arXiv:2406.18665 e manter classificação visível das fontes.
- `word/settings.xml`: definir `w:updateFields=true`, pois Word não está disponível para atualização segura de campos.
- Capacidade: acréscimos curtos, acadêmicos, sem novos resultados. Tabelas B/C preservam todos os denominadores auditados; R/L/D continuam pendentes.

## Inventário de cobertura e pacote

- Cobertura textual inclui parágrafos e 20 tabelas do corpo; cabeçalhos/rodapés, desenhos e mídias são preserve-only.
- Partes preserve-only: `word/styles.xml`, `word/numbering.xml`, `word/theme/*`, `word/header*.xml`, `word/footer*.xml`, `word/media/*`, `word/_rels/*`, `customXml/*`, comentários/controles se presentes.
- Partes editáveis: `word/document.xml`, `word/settings.xml`, metadados centrais somente para identificar a v2.
- Locadores estáveis: headings textuais e posição estrutural no corpo; nenhuma alteração depende exclusivamente de índice de parágrafo sem uma asserção de texto.

## Gates de fidelidade

- Os dois arquivos anteriores devem manter hashes e tamanhos registrados antes e depois.
- A v2 deve ser criada por cópia da primeira revisão, nunca por documento em branco.
- Três seções e geometria devem permanecer idênticas; 20 tabelas existentes devem permanecer consistentes.
- Zero placeholder, token de citação interno ou alegação proibida não qualificada.
- A única tentativa de `render_docx.py` será registrada. Se `soffice` continuar ausente, não haverá Word COM, Computer Use ou instalação; `w:updateFields=true` e QA estrutural/XML serão os gates disponíveis.
