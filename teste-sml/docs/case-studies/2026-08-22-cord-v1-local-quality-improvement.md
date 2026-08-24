# Evolução da qualidade local: Qwen-VL no CORD-v1

**Início:** 2026-08-22  
**Status:** rodada de melhoria encerrada; resultados desta página são exploratórios  
**Escopo:** melhorar a qualidade do braço local D antes de introduzir roteamento para nuvem

## Objetivo

Elevar a qualidade da extração local `imagem de recibo -> JSON {total, items}`
sem mudar o contrato de saída, sem egress e sem transformar ajustes escolhidos no
`validation` em evidência confirmatória. O roteador SLM/LLM está explicitamente
fora do escopo desta fase.

## Linha de base congelada

O baseline é o braço D já executado: Qwen3-VL-4B 4-bit com o adapter SFT
específico para CORD. Ele foi avaliado em 100 documentos do split oficial
`validation`, na ordem congelada pelo seed `20260816`.

| Métrica | Resultado D |
|---|---:|
| Documento integralmente correto | 41/100 (41,0%) |
| Total EM | 82/98 (83,7%) |
| Descrição EM | 161/221 (72,9%) |
| Quantidade EM | 188/210 (89,5%) |
| Valor EM | 189/220 (85,9%) |
| Falha técnica ou parse | 0/100 |
| Mediana de geração | 13,55 s |

O artefato de referência é
`ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/`.
Ele não será sobrescrito.

## O que a auditoria inicial encontrou

A auditoria leu o `D-results.json` e comparou cada campo com o gold já
embutido no artefato. Os contadores abaixo se sobrepõem: um mesmo documento pode
ter, por exemplo, erro de descrição e de valor. Portanto, eles não devem ser
somados para reproduzir a taxa de completude.

| Sinal de erro | Ocorrências |
|---|---:|
| Divergências de descrição de item | 59 campos em 34 documentos |
| Divergências de valor de item | 31 campos em 22 documentos |
| Divergências de quantidade | 22 campos em 9 documentos |
| Contagem de itens diferente do gold | 13 documentos |
| Total diferente do gold aplicável | 16 documentos |
| Total inventado quando o gold é não aplicável | 2 documentos |
| Falha técnica, schema inválido ou JSON inválido | 0 documentos |

Uma verificação adicional comparou o multiconjunto completo de itens
`(description, quantity, amount)` ignorando a ordem. Não foi encontrado nenhum
caso em que todos os itens estivessem corretos e apenas permutados. Logo, a
métrica ordenada não é, nesta amostra, uma explicação para a diferença de
qualidade: o problema principal é leitura/seleção de campos, não ordenação.

## Interpretação

1. A execução GPU e o contrato JSON já são estáveis; não vale investir primeiro
   em reparo de JSON ou aumento indiscriminado de `max_new_tokens`.
2. Descrição de item é o maior alvo mensurável. A próxima receita precisa
   reforçar a seleção de itens primários e a cópia literal do texto visível.
3. A diferença de contagem de itens é um segundo alvo, relacionado à inclusão de
   subitens, complementos ou linhas não pertencentes ao menu.
4. Correções determinísticas de formato podem ser avaliadas depois, mas nunca
   serão apresentadas como melhoria do modelo cru. Resultado cru e resultado do
   sistema devem permanecer separados.

## Protocolo de evolução

### Regras invariantes

- Não sobrescrever prompt, adapter, sample, resultado ou metadata do baseline D.
- Uma mudança por experimento: prompt, parâmetros de geração, pré-processamento,
  pós-processamento, dados de treino ou modelo não serão misturados na mesma
  rodada.
- Registrar hash do prompt, configuração de geração, versão do adapter, seed,
  amostra e hashes dos resultados.
- Manter `do_sample=false`, schema e métrica oficiais idênticos enquanto a
  hipótese for somente prompt/inferência.
- Tratar o `validation` atual como calibração exploratória, pois ele já foi
  consultado nesta rodada. O `test` oficial continua fechado até que todas as
  escolhas sejam congeladas.
- Reportar o pareamento por documento contra D, não apenas médias agregadas.

### Experimento E1a: prompt focado em cópia literal e itens primários

Hipótese: uma instrução mais concreta para separar itens principais de
complementos e exigir cópia literal melhora descrição e contagem de itens sem
reduzir total e valor.

Mudança prevista:

- criar `extract_total_items_v2.txt`, preservando o mesmo JSON schema;
- permitir que o runner receba explicitamente `--prompt-path`;
- gravar o hash e o caminho do prompt em metadata;
- executar D com o mesmo adapter, mesma amostra e mesma geração, em novo
  `run-id`.

Critério primário: `document_complete`. Critérios diagnósticos: descrição EM,
contagem de itens, total EM, valor EM, latência e pares discordantes D versus
D+prompt-v2. Uma queda em total ou valor precisa ser reportada mesmo se a
completude subir.

Resultado do smoke: **rejeitado antes da rodada N=100**. Nos mesmos cinco
documentos iniciais, o baseline D teve 2/5 documentos completos e o V2 teve
0/5; ambos tiveram zero falhas técnicas. A inspeção das saídas mostrou que a
nova instrução de “cópia literal” levou o modelo a inserir marcadores de
quantidade na descrição (`2 CHOCOLATE ECLAIR`, `1X M-Passion Fruit Mac`) e a
introduzir um caractere espúrio em um valor (`@29,000`). O adapter foi treinado
com o prompt original e o V2 alterou demais esse contrato textual. Não houve
execução V2 em N=100.

### Experimento E1b: reforço mínimo de linhas auxiliares

Hipótese: manter o prompt original e adicionar apenas uma regra sobre linhas
visualmente auxiliares pode reduzir excesso de itens sem mudar a extração de
descrição, quantidade ou valor de uma linha principal.

Mudança prevista: usar o prompt `extract_total_items_v3.txt`, que é idêntico
ao V1 exceto por uma regra adicional de seleção de linhas. Adapter, geração,
schema, amostra e avaliador permanecem iguais. A rodada começa por smoke N=5;
somente segue para N=100 se não houver regressão evidente contra D nos mesmos
documentos.

Resultado do smoke: **neutro, sem rodada N=100**. V3 reproduziu 2/5 documentos
completos, exatamente como D. Quatro das cinco saídas brutas foram idênticas ao
baseline; a única mudança converteu a string `"null"` em `null` em um item
espúrio, sem corrigir a contagem. A variante não apresenta sinal suficiente
para justificar execução N=100.

Uma auditoria de normalização também verificou as 59 divergências de descrição:
somente uma seria resolvida compactando espaços em parênteses, como `( R )` para
`(R)`. A próxima intervenção deve atacar extração, não avaliação.

### Experimento E2: ablação de taxa de aprendizagem do adapter

Hipótese: o adapter D pode estar subajustado à tarefa CORD. O treino registrado
usou três épocas, 240 passos e `learning_rate=2e-6`, com `train_loss=2,374` e
melhor `eval_loss=2,109` no `model_val` interno. A primeira ablação muda
**somente** a taxa de aprendizagem para `1e-5`; dataset, divisão seed 42,
prompt V1, tamanho de imagem 448, batch, acumulação, LoRA e três épocas ficam
iguais.

O adapter foi salvo em `adapters/qwen3-vl-cord-v1-total-items-lr1e-5/`.
O dataset foi validado antes do uso de GPU (`636` exemplos de treino e `160`
de validação interna). O treino concluiu as três épocas e selecionou o
`checkpoint-240`, com `best_eval_loss=0,1465` e `train_loss=0,9340`.

Resultado do smoke: **rejeitado antes da rodada N=100**. O checkpoint 240 foi
avaliado com prompt V1, seed e cinco documentos idênticos aos do baseline:

| Métrica | Baseline D N=5 | E2, `lr=1e-5` N=5 |
|---|---:|---:|
| Documento integralmente correto | 2/5 | 2/5 |
| Total EM | 3/4 | 3/4 |
| Descrição EM | 6/8 | 4/8 |
| Quantidade EM | 7/8 | 5/8 |
| Valor EM | 7/8 | 5/8 |
| Falha técnica | 0/5 | 0/5 |

O menor `eval_loss` interno não se traduziu em melhoria externa: a completude
ficou empatada e os três campos de itens regrediram. Portanto a taxa `1e-5`
não será promovida ao N=100 nem substituirá o adapter D. O adapter novo nunca
sobrescreveu D.

### Experimento E3: diagnóstico de pré-processamento visual

Hipótese: o adapter D foi treinado com imagens cuja largura acima de 448 px era
reduzida pelo collator, enquanto a inferência enviava a imagem original ao
processador. Reproduzir essa transformação na inferência pode reduzir erros de
leitura sem novo treino.

Foi implementado o argumento `--resize-width 448`. Ele só reduz imagens mais
largas, preserva a proporção com LANCZOS, não faz upscale e registra a política
no metadata, além das dimensões antes/depois em cada predição. Prompt V1,
adapter D, geração, seed e amostra permaneceram iguais.

Resultado do smoke: **rejeitado antes da rodada N=100**.

| Métrica | Baseline D N=5 | E3, largura 448 N=5 |
|---|---:|---:|
| Documento integralmente correto | 2/5 | 2/5 |
| Total EM | 3/4 | 3/4 |
| Descrição EM | 6/8 | 5/8 |
| Quantidade EM | 7/8 | 6/8 |
| Valor EM | 7/8 | 7/8 |
| Falha técnica | 0/5 | 0/5 |

Todos os cinco documentos foram efetivamente redimensionados para largura 448
(alturas 598 ou 672 px, conforme a proporção original), e as saídas continuaram
válidas. Contudo, a completude ficou empatada e descrição/quantidade regrediram.
A mediana de geração foi 12,58 s. A hipótese de alinhamento visual não será
promovida a N=100 nem substituirá a inferência original.

### Experimento E4: novo adapter SFT

Somente após classificar erros visuais reais. O novo treino usará dados do
`train` oficial, sem copiar exemplos do `validation` para treino, e terá outro
diretório de adapter. O objetivo será ensinar seleção de itens primários e
textos de descrição, não reutilizar respostas do Gemini como pseudo-gold.

### Experimento E5: ablação de modelo Qwen2.5-VL-7B

Foi avaliado em execução isolada o modelo local 4-bit
`unsloth/Qwen2.5-VL-7B-Instruct-unsloth-bnb-4bit`, revisão
`02c0940169a4914b8a2388cba9e26132817c0ea7`. Ele carregou na RTX 5060 Ti de
16 GB sem OOM (cerca de 10,8 GB NVML após o carregamento) com o mesmo prompt
V1 e a mesma amostra N=5. É uma ablação de **modelo base zero-shot**, não um
novo adapter e não uma continuação de D.

A primeira rodada estrita produziu cinco blocos Markdown identificados como
`json`, cada
um contendo JSON válido, mas o parser anterior aceitava somente JSON puro e os
marcou como `invalid_json`. Isto é uma incompatibilidade de transporte, não
erro de OCR: no primeiro documento, por exemplo, o conteúdo interno já era
igual ao gold. Para evitar um reparo livre, foi criada uma regra canônica e
testada que aceita exclusivamente JSON puro ou uma única cerca Markdown
`json`, registra `output_format` e continua rejeitando texto ao redor do JSON.
Ela foi aplicada igualmente aos runners locais e OpenRouter; o conteúdo bruto
permanece preservado.

O smoke canônico foi concluído com zero falhas de contrato, mas foi **rejeitado
antes da rodada N=100**:

| Métrica | Baseline D N=5 | E5, Qwen2.5-VL-7B base N=5 |
|---|---:|---:|
| Documento integralmente correto | 2/5 | 1/5 |
| Total EM | 3/4 | 3/4 |
| Descrição EM | 6/8 | 7/8 |
| Quantidade EM | 7/8 | 8/8 |
| Valor EM | 7/8 | 4/8 |
| Falha técnica ou de contrato | 0/5 | 0/5 |
| Mediana de geração | n/a neste recorte | 8,22 s |

O 7B melhora descrição e quantidade, mas tem menor completude e perde três
valores de item em relação a D. Como a métrica primária não melhorou e o campo
de valor regrediu claramente, a execução N=100 não é justificada. Isso não
prova que um adapter dedicado para Qwen2.5-VL-7B não funcionaria; prova apenas
que este modelo base, com este prompt e este contrato, não substitui D.

### Experimento E7a: auditoria de complexidade antes de reponderar o treino

Hipótese: a distribuição do treino poderia favorecer recibos simples e deixar
recibos com muitos itens sub-representados. Antes de modificar o adapter, foram
definidos grupos exclusivamente pelo gold do `train`: um item, dois a três
itens e quatro ou mais itens. O treino tem 277/636 documentos de um item
(43,6%), 223/636 de dois ou três (35,1%) e 136/636 de quatro ou mais (21,4%).

O diagnóstico foi aplicado somente como análise ao resultado D já concluído;
nenhum exemplo de validation/test foi usado no treino e nenhum peso foi
alterado. O artefato reproduzível é
`ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/D-complexity-audit.json`.

| Grupo | Documentos D | Documento completo | Descrição EM | Quantidade EM | Valor EM |
|---|---:|---:|---:|---:|---:|
| 1 item | 46 | 17/46 (37,0%) | 34/46 (73,9%) | 40/42 (95,2%) | 31/45 (68,9%) |
| 2–3 itens | 38 | 15/38 (39,5%) | 59/87 (67,8%) | 79/85 (92,9%) | 80/87 (92,0%) |
| 4+ itens | 16 | 9/16 (56,3%) | 68/88 (77,3%) | 69/83 (83,1%) | 78/88 (88,6%) |

Resultado: **a hipótese de reponderar por quantidade de itens foi descartada**.
O grupo 4+ teve a maior, e não a menor, completude no recorte exploratório.
Há sinais diferentes por campo — descrição é relativamente pior em 2–3 itens,
quantidade em 4+ e valor em 1 item — mas o número de itens sozinho não explica
o erro. Não foi executado E7b e nenhum novo adapter foi treinado.

Esta auditoria também mostra o próximo passo correto: procurar variação visual,
idioma, qualidade de imagem e padrão de estabelecimento, não simplesmente
duplicar recibos com mais linhas.

### Experimento E6: Qwen3-VL-8B com adapter SFT CORD

Hipótese: mantendo o mesmo conjunto de treino, prompt, schema e geração, a
capacidade adicional do Qwen3-VL-8B permitiria um adapter dedicado superior ao
Qwen3-VL-4B D. Foi usado
`unsloth/Qwen3-VL-8B-Instruct-unsloth-bnb-4bit`, com QLoRA `r=16`,
`alpha=16`, 4-bit, imagens 448 px, sequência máxima 4096, batch 1,
acumulação 8, `lr=2e-6`, três épocas e seed de dados 42. O treino usou 636
exemplos de `train` e 160 de validação interna; terminou sem OOM e selecionou
`checkpoint-240` (`best_eval_loss=2,1709`). O adapter foi salvo isoladamente
em `adapters/qwen3-vl-8b-cord-v1-total-items/`.

Resultado do smoke: **rejeitado antes da rodada N=100**. A inferência usou o
prompt V1, sem redimensionamento E3, seed `20260816`, schema e os mesmos cinco
documentos do baseline D:

| Métrica | Baseline D N=5 | E6, Qwen3-VL-8B + adapter N=5 |
|---|---:|---:|
| Documento integralmente correto | 2/5 | 1/5 |
| Total EM | 3/4 | 3/4 |
| Descrição EM | 6/8 | 5/8 |
| Quantidade EM | 7/8 | 6/8 |
| Valor EM | 7/8 | 7/8 |
| Falha técnica ou de contrato | 0/5 | 0/5 |
| Mediana de geração | n/a neste recorte | 15,24 s |

O modelo maior preservou total e valor, mas reduziu a completude e também
regrediu descrição e quantidade. Portanto, nesta receita de adapter ele não
supera D e não justifica N=100. Isto não demonstra que 8B seja
intrinsecamente pior: apenas rejeita esta ablação, neste treino e neste
subconjunto exploratório.

### Experimento E8: SFT com todos os 796 exemplos elegíveis

O adapter D anterior usou 636 exemplos de treino e 160 de validação interna,
todos derivados do `train` oficial. Para testar se a massa adicional era o
gargalo, os 796 exemplos foram combinados e um novo adapter foi treinado com a
mesma base, QLoRA, prompt, schema, resolução 448, `lr=2e-6`, três épocas e
batch efetivo 8. O `validation` e o `test` oficiais permaneceram fechados.

O treino terminou em 300 passos, sem OOM, e o novo adapter foi avaliado na
mesma amostra CORD `validation` N=100 do D:

| Métrica | D — 636 treino | E8 — 796 treino |
|---|---:|---:|
| Documento integralmente correto | 41/100 (41,0%) | 41/100 (41,0%) |
| Total EM | 82/98 (83,7%) | 82/98 (83,7%) |
| Descrição EM | 161/221 (72,9%) | 161/221 (72,9%) |
| Quantidade EM | 188/210 (89,5%) | 189/210 (90,0%) |
| Valor EM | 189/220 (85,9%) | 190/220 (86,4%) |
| Falha técnica/parse | 0/100 | 0/100 |

Na comparação pareada da completude, E8 ganhou um documento e perdeu um
documento, sem ganho líquido. Portanto, aumentar a quantidade de dados,
sozinho, foi uma ablação neutra e não justifica substituir D. A próxima
melhoria deve atacar diversidade visual e casos difíceis anotados, não apenas
adicionar exemplos aleatórios.

### Experimento E9: DoRA com os mesmos 796 exemplos

Como E8 foi neutro, foi executada uma ablação DoRA mantendo todos os demais
parâmetros. O suporte DoRA foi validado no ambiente local antes do treino. O
adapter terminou 300 passos em 57min38s, sem OOM, e foi avaliado na mesma
amostra N=100:

| Métrica | E8 — LoRA | E9 — DoRA |
|---|---:|---:|
| Documento integralmente correto | 41/100 (41,0%) | 42/100 (42,0%) |
| Total EM | 82/98 (83,7%) | 83/98 (84,7%) |
| Descrição EM | 161/221 (72,9%) | 162/221 (73,3%) |
| Quantidade EM | 189/210 (90,0%) | 189/210 (90,0%) |
| Valor EM | 190/220 (86,4%) | 188/220 (85,5%) |
| Mediana de geração | 13,22 s | 27,62 s |

DoRA ganhou dois documentos e perdeu um na comparação pareada contra E8. O
ganho pontual não é forte o suficiente para compensar a latência aproximadamente
duas vezes maior e a regressão em valores. E9 permanece experimental; D continua
como padrão local documentado.

### Experimento E10: hardmix de casos difíceis com 1.063 exemplos

Como E8 mostrou que adicionar exemplos aleatoriamente foi neutro, foi criado um
conjunto orientado pelo diagnóstico de erros. Foram repetidos uma vez 267 dos
796 documentos de treino que tinham total ausente, descrição com mais de 20
caracteres, quantidade nula ou valor nulo. O conjunto efetivo ficou com 1.063
exemplos, mas continuou contendo somente 796 imagens únicas.

O treino manteve Qwen3-VL-4B, QLoRA, prompt, schema, imagem 448, sequência 4096,
`lr=2e-6`, batch efetivo 8 e aproximadamente 300 passos. Terminou sem OOM em
29m47s, com `train_loss=2,2117`.

| Métrica | E8 — LoRA, 796 | E10 — Hardmix, 1.063 |
|---|---:|---:|
| Documento integralmente correto | 41/100 (41,0%) | 41/100 (41,0%) |
| Total EM | 82/98 (83,7%) | 82/98 (83,7%) |
| Descrição EM | 161/221 (72,9%) | 161/221 (72,9%) |
| Quantidade EM | 189/210 (90,0%) | 189/210 (90,0%) |
| Valor EM | 190/220 (86,4%) | 189/220 (85,9%) |
| Falha técnica/parse | 0/100 | 0/100 |
| Mediana de geração | 13,22 s | 12,55 s |

Na comparação pareada, E10 empatou com E8 em todos os 100 documentos quanto à
completude: 41 corretos nos dois e 59 incorretos nos dois. A hipótese foi
rejeitada como melhoria isolada. O resultado indica que o gargalo é a falta de
variação informativa — principalmente visual e de estabelecimento — e não apenas
a frequência dos padrões difíceis dentro do mesmo conjunto.

### Validação externa: SROIE e InvoicesReceiptsPT

Depois de fechar as ablações CORD, foi executada a validação externa planejada
no melhor modelo local já aprovado: Qwen3-VL-4B 4-bit + adapter D. O objetivo
foi medir robustez de leitura do total em imagens fora do CORD, sem fingir que os
datasets têm o mesmo `items/menu`.

Parâmetros congelados: prompt V1, schema de extração CORD, geração determinística,
sem resize adicional, `seed=20260822`, `N=100` por fonte, GPU CUDA na RTX 5060
Ti 16 GB e nenhum uso dos dados externos para treinamento. A métrica
`total_numeric_em` normaliza separadores monetários e compara o valor a duas
casas. JSON válido, mas total errado ou ausente, não conta como acerto.

| Dataset externo | Amostra | Total correto | Ausente | Falha técnica | Latência mediana (min–máx) |
|---|---:|---:|---:|---:|---:|
| SROIE `test` | 100/361 | 92/100 (92,0%) | 0/100 | 0/100 | 13,21 s (6,71–62,11) |
| InvoicesReceiptsPT | 100/1.003 | 92/100 (92,0%) | 3/100 (3,0%) | 0/100 | 23,83 s (14,85–67,40) |

Os artefatos estão em:

- `ocr-routing-poc/cord_pilot/runs/2026-08-22-external-sroie-d-n100/`
- `ocr-routing-poc/cord_pilot/runs/2026-08-22-external-invoices-pt-d-n100/`

O resultado sustenta uma afirmação limitada: nesta amostra congelada, o D
conseguiu ler o total corretamente em 92% dos documentos de cada fonte externa.
Não sustenta afirmação de paridade com Gemini, de generalização para todos os
campos, nem comparação direta com o total CORD (`82/98`, 83,7%), pois os golds,
idiomas, domínios e contratos são diferentes. Os três casos PT sem total e os
demais erros estão preservados por documento no `D-metrics.json` e no
`D-results.json`.

## Estado das mudanças

| Data | Item | Estado | Evidência |
|---|---|---|---|
| 2026-08-22 | Baseline D executado | concluído | `D-results.json` e `D-metrics.json` |
| 2026-08-22 | Auditoria inicial de erros | concluído | contadores desta página; análise somente leitura |
| 2026-08-22 | Runner com `--prompt-path` e hash de prompt | concluído | testes do piloto e metadata do smoke V2 |
| 2026-08-22 | E1a, prompt V2 | rejeitado no smoke N=5 | 0/5 V2 versus 2/5 baseline D; sem rodada N=100 |
| 2026-08-22 | E1b, prompt V3 mínimo | neutro no smoke N=5 | 2/5, quatro saídas idênticas a D; sem rodada N=100 |
| 2026-08-22 | E2, adapter com `lr=1e-5` | rejeitado no smoke N=5 | 2/5 empatado; descrição 4/8, quantidade 5/8 e valor 5/8, todos abaixo de D |
| 2026-08-22 | E3, `--resize-width 448` | rejeitado no smoke N=5 | 2/5 empatado; descrição 5/8 e quantidade 6/8 abaixo de D; sem rodada N=100 |
| 2026-08-22 | Parser canônico JSON/cerca Markdown | concluído e testado | aceita somente JSON puro ou uma única cerca `json`; registra `output_format` |
| 2026-08-22 | E5, Qwen2.5-VL-7B base 4-bit | rejeitado no smoke N=5 | 1/5 versus 2/5 D; descrição/quantidade sobem, mas valor cai para 4/8; sem rodada N=100 |
| 2026-08-22 | E6, Qwen3-VL-8B + adapter SFT CORD 4-bit | rejeitado no smoke N=5 | 1/5 versus 2/5 D; total/valor empatam, descrição/quantidade caem; sem rodada N=100 |
| 2026-08-22 | E7a, auditoria por número de itens | hipótese descartada | 4+ itens teve 9/16 completos (56,3%), acima de 1 item (17/46; 37,0%) e 2–3 (15/38; 39,5%); sem novo treino |
| 2026-08-22 | E8, SFT com todos os 796 exemplos elegíveis | neutro em N=100 | completude 41/100 igual a D; quantidade +1 campo e valor +1 campo; sem ganho líquido pareado |
| 2026-08-23 | E9, DoRA com 796 exemplos | melhor ponto, não promovido | completude 42/100; total/descrição +1 campo; valor -2; mediana 27,62 s |
| 2026-08-23 | E10, hardmix com 1.063 exemplos | hipótese rejeitada | completude 41/100 igual a E8; nenhum ganho pareado; 796 imagens únicas |
| 2026-08-22 | Validação externa SROIE N=100 | concluída | D: 92/100 totais (92,0%), 0 falhas; mediana 13,21 s |
| 2026-08-22 | Validação externa InvoicesReceiptsPT N=100 | concluída | D: 92/100 totais (92,0%), 3 totais ausentes, 0 falhas; mediana 23,83 s |
| 2026-08-23 | E11, Qianfan-OCR BF16 especializado em KIE | melhor ponto local em N=100 | completude 47/100; total 85/98; descrição 174/221; quantidade 189/210; valor 178/220; mediana 3,67 s |
| 2026-08-22 | Roteador SLM/LLM | adiado | fora do escopo desta fase |

## Relação com os demais artefatos

- [Pesquisa de técnicas para evolução local](2026-08-22-cord-v1-local-quality-research.md)
- [Plano da próxima coleta de dados](../methodology/2026-08-23-next-data-collection-plan.md)
- [Estudo de caso Qwen3-VL versus Gemini](2026-08-22-cord-v1-qwen3vl-vs-gemini37.md)
- [Relatório comparativo B/C/D/L](../results/2026-08-22-cord-v1-bc-vs-gemini37.md)
- [Protocolo de treino SFT CORD](../results/2026-08-22-cord-sft-protocol.md)
- [Qianfan-OCR no CORD-v1](../results/2026-08-23-qianfan-ocr-cord-v1.md)
- [Especificação original do OCR Routing PoC](../superpowers/specs/2026-08-12-ocr-routing-poc-design.md)

## Limites de interpretação

As ablações de treinamento não mudaram materialmente o Qwen3-VL-4B: o melhor
ponto Qwen permaneceu em 42/100. A extensão com Qianfan-OCR mudou o melhor ponto
local para 47/100, acima dos pontos observados de GPT-5.6 Luna e GPT-5 Nano, mas
ainda abaixo de Gemini 2.5 (54/100) e Gemini 3.7 (63/100). Essa melhora no
`validation` não será chamada de generalização nem de equivalência até ser
reproduzida em conjunto final independente e analisada com margem de
equivalência previamente congelada.
