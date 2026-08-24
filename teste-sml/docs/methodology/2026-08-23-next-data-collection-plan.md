# Próxima fonte de ganho: dados novos para CORD `total + items/menu`

## Evidência que motiva o plano

O E8 treinou com os 796 exemplos elegíveis do `train` e não melhorou a
completude em relação ao D. O E10 repetiu 267 casos difíceis, chegando a 1.063
exemplos efetivos, mas empatou exatamente com E8 nos 100 documentos de
`validation`. Portanto, repetir imagens ou apenas alterar a frequência de
padrões existentes não adicionou informação ao modelo.

O diagnóstico de campo do D mostra onde concentrar a próxima coleta: descrição
teve 161/221 acertos (72,9%), contra 188/210 em quantidade (89,5%) e 189/220 em
valor (85,9%). Documentos com mais de 20 caracteres na descrição tiveram 46/70
descrições corretas, mas documentos sem esse padrão também tiveram 116/151;
logo, “descrição longa” sozinha não explica o erro. O caso pede variedade de
vocabulário, abreviações, quebras de linha e layouts, além de imagem difícil.

## O que vale trazer

A prioridade é um conjunto novo de recibos com anotação completa no mesmo
contrato do CORD:

```json
{"total": "...", "items": [{"description": "...", "quantity": "...", "amount": "..."}]}
```

O conjunto deve trazer imagens únicas e, de preferência, estabelecimentos e
layouts que não estejam no CORD. A amostra deve conter variação de:

- fotos de celular, perspectiva, sombra, reflexo, desfoque e compressão;
- largura, altura e densidade de texto diferentes;
- recibos térmicos, impressos e documentos fotografados em ambientes reais;
- descrições longas, abreviações, acentos, múltiplas linhas e itens repetidos;
- descontos, taxas, subtotais, arredondamentos e campos ausentes;
- português brasileiro, diferentes formatos monetários e datas;
- documentos com poucos e muitos itens.

Uma meta inicial útil é 200–300 documentos novos, agrupados por
estabelecimento/template para impedir que o mesmo layout apareça em mais de um
split. O número é uma proposta operacional, não uma garantia de poder
estatístico.

## Anotação e divisão

Cada documento precisa de revisão humana do `total + items/menu`, preservando
`null` quando o campo realmente não estiver disponível. O manifesto deve
registrar origem, licença/permissão, hash da imagem, estabelecimento/template,
status de PII e split.

Proposta para a primeira coleta: 70% treino, 15% validação do modelo e 15%
teste final, com divisão agrupada por estabelecimento/template. O teste deve
permanecer fechado até o prompt, normalização, adapter e geração estarem
congelados.

## Uso de dados externos já disponíveis

`SROIE` e `InvoicesReceiptsPT` são úteis, mas não substituem esse conjunto:

- SROIE tem 987 registros e anotações de `company`, `date`, `address` e
  `total`, sem o `items/menu` completo do CORD.
- InvoicesReceiptsPT tem 1.003 imagens/anotações, também orientadas a campos de
  fatura e total, sem a lista de itens CORD.

Misturar esses dados diretamente no SFT `total + items` ensinaria exemplos sem
itens e pode degradar justamente a tarefa principal. Eles devem ser usados em
um adapter/tarefa auxiliar de total ou em uma etapa de OCR, com avaliação
separada.

## ClinOCR-Bench: entrada adicional, mas fora do SFT CORD

O ClinOCR-Bench foi baixado e auditado em `data/raw/clinocr_bench/`. Ele traz
384 documentos clínicos sintéticos em inglês, com 56 exemplos de treino e 328
de teste, distribuídos em seis condições visuais: `normal`, `handwriting`,
`poor`, `rotated`, `tables` e `mixed`. O registro completo, as revisões e os
hashes estão em `data/raw/clinocr_bench/INVENTORY.json` e no
`data/raw/MANIFEST.json`.

Esse corpus endereça uma lacuna diferente da observada no CORD: robustez de
transcrição visual sob artefatos de imagem. Ele não contém o contrato
`total + items/menu`; por isso será usado em uma validação externa de OCR com
exact text match e word accuracy, sem contaminar o treinamento ou a métrica
principal de recibos.

## Ablação seguinte recomendada

Depois de obter os documentos novos, executar uma única receita controlada:

1. treinar somente com os novos exemplos adicionados ao `train` CORD;
2. aplicar pequenas perturbações visuais apenas no treino — perspectiva leve,
   brilho/contraste, blur e compressão — mantendo o gold original;
3. preservar prompt, schema, resolução, seed, QLoRA e geração do D;
4. fazer smoke N=5 e somente então N=100 no mesmo protocolo;
5. comparar completude, descrição, quantidade, valor, falhas e latência.

Rótulos gerados por Gemini ou outro modelo podem acelerar a anotação, mas só
devem entrar como gold depois de revisão humana. Sem essa revisão, devem ser
marcados como `silver` e não podem sustentar uma conclusão de qualidade.
