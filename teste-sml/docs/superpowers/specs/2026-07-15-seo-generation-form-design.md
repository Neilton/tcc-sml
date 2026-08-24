# Formulário de geração SEO no revisor local

## Objetivo

Permitir que o usuário escreva ou cole um artigo próprio em
`http://127.0.0.1:8766`, informe o brief SEO e gere imediatamente uma versão
otimizada para revisar, editar e aprovar na fila existente.

## Interface

O revisor SEO terá um botão **Escrever meu artigo**. Ele abre um formulário na
mesma página com:

- artigo original, obrigatório;
- palavra-chave principal, obrigatória;
- palavras-chave secundárias, opcionais e separadas por vírgula;
- intenção de busca, opcional;
- botão **Gerar versão SEO**.

Durante a chamada, o botão fica desabilitado e a tela informa que a geração
está em andamento. Ao concluir, o novo item é selecionado no revisor e seu JSON
fica disponível para edição.

## Fluxo de dados

1. O navegador envia o brief para `POST /api/generate`.
2. O servidor aceita esse endpoint somente em uma fila SEO e valida os campos
   obrigatórios e o limite de 2 MB já usado pela aplicação.
3. O servidor reutiliza `distill_seo.distill_revisions`, o prompt e o professor
   configurado em `LLM_TEACHER_MODEL`.
4. A trava acumulada de US$ 1 da fila continua ativa.
5. A saída é acrescentada atomicamente ao mesmo JSONL com
   `review_status=pending` e metadados de modelo/custo.
6. O navegador recarrega a fila e abre o item gerado.

O item nunca é aprovado automaticamente. A aprovação continua passando pela
validação do JSON Schema já existente no revisor.

## Erros e segurança

- Artigo ou palavra-chave vazios retornam erro legível sem chamar a API.
- Falha de rede, chave ausente, resposta sem JSON, duplicata ou orçamento
  esgotado não alteram a fila e aparecem na tela. JSON fora do schema permanece
  `pending` para correção e só pode ser aprovado depois de validado.
- A chave do OpenRouter permanece apenas no servidor local.
- O servidor continua escutando somente em `127.0.0.1` por padrão.

## Verificação

Um teste automatizado gera uma revisão com o gerador injetado, confirma que o
item foi persistido como `pending` e que uma entrada inválida não altera a
fila. A suíte existente continua cobrindo edição, schema e persistência.
