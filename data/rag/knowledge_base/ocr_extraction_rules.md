# Regras OCR Para Registro Estruturado

Fonte base: protocolo interno do projeto e datasets SROIE/FUNSD/CORD/DocILE.

Uso experimental:

- A engine OCR deve ser fixada para todos os bracos comparados.
- A saida deve conter `doc_type`, `merchant`, `date` e `total`.
- Datas devem ser normalizadas para ISO 8601, no formato `AAAA-MM-DD`.
- Valores monetarios devem ser numeros, sem simbolo de moeda.
- `currency` deve ser `BRL` quando o documento indicar reais.
- Itens devem preservar descricao e valor de linha quando presentes.
- O modelo de linguagem nao deve inventar campos ausentes no texto OCR.

Esta nota e uma consolidacao local para RAG; nao substitui a fonte primaria.
