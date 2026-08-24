# Pesquisa de fontes externas para melhorar o SLM de recibos

Data: 2026-08-23

## Conclusão

A melhor fonte imediata para uma nova ablação é o **CORD-v2**. Ele preserva o
domínio de recibos e o conceito de `menu`/`total`, mas corrige rótulos e adiciona
`sub_group_id` à hierarquia. Deve ser convertido para o contrato atual
`total + items/menu` e comparado com o CORD-v1, sem misturar as versões no mesmo
teste final.

## Triagem

| Fonte | Compatibilidade | Uso recomendado | Limitação |
|---|---|---|---|
| CORD-v2 | Alta: recibos, menu, quantidade, preço e total | Nova receita SFT ou ablação de qualidade do gold | Mesmo domínio/imagens do CORD; não resolve sozinho a falta de variedade visual |
| ReceiptBench | Alta conceitualmente: recibos diversos e line items aninhados | Pré-treino/adapter ou nova validação após conferir schema e licença | Dataset e contrato são diferentes; precisa validar acesso e formato |
| KORIE | Média: recibos térmicos, OCR e linhas de itens | Robustez visual/OCR auxiliar | Coreano e outro contrato; não deve ser comparado diretamente ao CORD |
| DocILE | Média: documentos empresariais e line-item recognition | Pré-treino de layout ou tarefa auxiliar | Faturas/pedidos, acesso por solicitação e labels não são CORD |
| ReceiptQA | Média: perguntas sobre itens, quantidades e preços | SFT auxiliar de VQA/extração | QA não equivale a gold JSON completo `total + items/menu` |
| SROIE / InvoicesReceiptsPT locais | Baixa para itens; útil para total | Adapter auxiliar de total/OCR | Não têm a lista completa de itens do contrato CORD |

## Dados encontrados

- O CORD-v2 está publicado com licença CC-BY-4.0, 800 exemplos de treino e
  1.000 registros no total. O preview mostra estruturas `menu`, `cnt`, `price`,
  `sub`, `sub_total` e `total`.
- ReceiptBench é descrito no paper ACL 2026 como um benchmark humanamente
  anotado com 10 mil recibos diversos, incluindo parsing de line items
  aninhados. Antes de incorporá-lo, é necessário confirmar o formato real dos
  arquivos, a licença dos dados e a correspondência das imagens.
- KORIE reúne recibos coreanos com anotações de OCR e linhas de itens; serve
  principalmente para testar robustez de texto pequeno, degradação térmica e
  captura difícil.
- DocILE tem rótulos para localização de informação e reconhecimento de linhas
  em documentos empresariais, mas exige solicitação de acesso e não é um
  conjunto de recibos CORD.

## Ordem recomendada

1. Baixar e auditar CORD-v2; converter somente os campos compatíveis.
2. Treinar uma ablação CORD-v2 mantendo prompt, schema, seed, resolução e
   orçamento de passos do D.
3. Avaliar no mesmo `validation` CORD, registrando se a diferença vem da
   correção do gold ou da imagem.
4. Depois, testar augmentation visual ou ReceiptBench/KORIE como dados
   auxiliares, sem contaminar o teste final.
5. Para provar ganho em português brasileiro, coletar ainda 200–300 recibos
   novos com anotação humana completa.

## Fontes

- [CORD-v2 no Hugging Face](https://huggingface.co/datasets/naver-clova-ix/cord-v2)
- [CORD oficial e especificação de menu](https://github.com/clovaai/cord)
- [ReceiptBench no ACL Anthology](https://aclanthology.org/2026.acl-long.2135/)
- [ReceiptBench no GitHub](https://github.com/wwwT0ri/ReceiptBench)
- [KORIE: benchmark de recibos coreanos](https://www.mdpi.com/2227-7390/14/1/187)
- [DocILE: Document Information Localization and Extraction](https://docile.rossum.ai/)
- [ReceiptQA](https://www.mdpi.com/2227-7390/13/11/1760)
