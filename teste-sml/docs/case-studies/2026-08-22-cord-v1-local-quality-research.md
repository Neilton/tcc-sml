# Pesquisa de técnicas para melhorar o Qwen3-VL local no CORD-v1

**Data:** 2026-08-22  
**Objetivo:** priorizar a próxima hipótese de melhoria local antes de alterar o
pipeline, mantendo o `test` oficial fechado.

## Conclusão executiva

Não há evidência para tratar QLoRA como mecanismo de ganho de qualidade por si
só. Seu benefício demonstrado é tornar o ajuste fino viável com pouca memória:
o modelo base fica congelado e quantizado, enquanto adaptadores de baixa ordem
são treinados. A qualidade depende de dados, resolução, receita de treino,
rank/alvos e avaliação externa. Isso é compatível com o resultado local: elevar
apenas a taxa de aprendizagem para `1e-5` reduziu muito a perda interna, mas
piorou campos de itens no smoke CORD.

A sequência executada confirmou que a normalização visual E3 não melhora a
amostra N=5, que o Qwen2.5-VL-7B base não supera D e que um adapter dedicado
no Qwen3-VL-8B também não melhora o mesmo recorte. Assim, não resta uma
mudança isolada com evidência empírica local suficiente para justificar outra
rodada longa agora; DoRA continua uma hipótese de pesquisa, não uma recomendação
de execução automática. A auditoria E7a também descartou usar apenas a
quantidade de itens como proxy de dificuldade: no recorte D, recibos com 4+
itens tiveram maior completude que recibos com 1 ou 2–3 itens.

## Evidência consultada

| Fonte | O que sustenta | Limite para este projeto |
|---|---|---|
| [QLoRA](https://arxiv.org/abs/2305.14314) | Ajusta adaptadores sobre base congelada em 4-bit e reduz muito memória de treino. | Não foi um estudo de recibos nem prova de que QLoRA supera LoRA/FT em CORD. |
| [Qwen2-VL](https://arxiv.org/abs/2409.12191) | Resolução dinâmica preserva detalhes; aumentar resolução sem critério não melhora sempre e pode piorar OCR por desvio de distribuição. | É Qwen2-VL, não a execução Qwen3-VL local; orienta a hipótese, não antecipa o resultado. |
| [Receita oficial Qwen3-VL](https://github.com/QwenLM/Qwen3-VL/blob/main/qwen-vl-finetune/README.md) | Declara resolução de treino como crítica e expõe `min_pixels`, `max_pixels`, LoRA e componentes multimodais de ajuste. | A receita oficial não é idêntica à stack Unsloth nem ao hardware deste estudo. |
| [DoRA](https://arxiv.org/abs/2402.09353) | Melhora LoRA em tarefas avaliadas de LLaVA/VL-BART sem custo adicional de inferência após merge. | Não há resultado publicado específico para Qwen3-VL-4B + CORD nesta configuração. |
| [PEFT: LoRA/DoRA/rsLoRA/LoftQ](https://huggingface.co/docs/peft/main/en/package_reference/lora) | Implementa DoRA, rsLoRA e inicializações como LoftQ, PiSSA, EVA e CorDA. | Disponibilidade de API não demonstra ganho; cada técnica requer ablação separada. |
| [Donut](https://arxiv.org/abs/2111.15664) e [implementação CORD](https://github.com/clovaai/donut) | Modelos de entendimento documental especializados e OCR-free são viáveis; o repositório publica modelos CORD em resolução 1280. | É outra arquitetura, outro contrato e métricas; serve como ablação/família de referência, não comparação direta automática. |

## Diagnóstico local que altera a prioridade

O adapter D foi treinado com `UnslothVisionDataCollator(..., resize=448)`. Na
versão instalada do collator, o comportamento padrão usa a primeira dimensão da
imagem e reduz imagens acima de 448 px preservando a proporção. Já
`RealCudaRuntime.prepare()` entrega a imagem original ao processador durante
inferência. Há, portanto, uma diferença concreta entre a entrada vista no SFT e
a entrada atual de inferência.

Isso não significa que 448 px seja ótimo: o trabalho Qwen2-VL alerta que apenas
elevar pixels pode degradar OCR. A hipótese E3 é mais estreita: **reproduzir a
transformação de treino**, sem ampliar imagens e sem alterar prompt, modelo,
adapter, geração ou gold.

## Inventário de variação de dados disponível

Antes de aumentar a massa do treino, o workspace foi auditado. Há duas fontes
externas locais com variação maior que CORD, mas nenhuma é um substituto direto
para o alvo `total+items/menu`:

| Fonte | Tamanho local | Variação útil | Compatibilidade com o alvo CORD |
|---|---:|---|---|
| CORD-v1 elegível | 996 documentos; 636 no SFT | recibos fotografados, menu e total | direta |
| `InvoicesReceiptsPT` | 1.003 imagens portuguesas | faturas/recibos, estabelecimentos e layouts variados | transcrição e campos de fatura; sem lista de itens estruturada |
| SROIE | 987 recibos em inglês | recibos escaneados, baixa qualidade, distorção e layouts complexos | OCR e campos-resumo; sem `items/menu` estruturado |

Conclusão operacional: `InvoicesReceiptsPT` e SROIE são candidatos melhores para
**validação externa** ou tarefa auxiliar de OCR/total do que para mistura direta
no SFT de itens. Misturá-los como se tivessem o mesmo gold criaria uma mudança
simultânea de schema, idioma e domínio. Para um novo treino de itens, a fonte
precisa ter anotação de linha compatível; o mapeamento e a licença devem ser
auditados antes do download.

## Validação externa executada no adapter D

A validação foi executada depois do congelamento do protocolo CORD, sem usar os
documentos externos para treino, escolha de hiperparâmetro ou ajuste do prompt.
Foi mantido o Qwen3-VL-4B 4-bit com adapter D, prompt V1, schema V1, geração
determinística e execução offline na RTX 5060 Ti 16 GB. A seleção foi
determinística (`seed=20260822`) e limitada a `N=100` por fonte.

O contrato da rodada foi `external_total_only_v1`: somente o campo `total` foi
avaliado, com comparação numérica a duas casas para aceitar equivalentes como
`12,20` e `12.20`. O texto bruto anotado e previsto permanece nos resultados.
Não foram calculados `items`, descrição, quantidade ou valor de linha, pois os
dois datasets externos não fornecem o mesmo schema do CORD.

| Fonte | Recorte | Total correto | Total ausente | Falha técnica | Mediana | Mínimo | Máximo |
|---|---:|---:|---:|---:|---:|---:|---:|
| SROIE | 100/361 do `test` | 92/100 (92,0%) | 0/100 | 0/100 | 13,21 s | 6,71 s | 62,11 s |
| InvoicesReceiptsPT | 100/1.003, amostra congelada | 92/100 (92,0%) | 3/100 (3,0%) | 0/100 | 23,83 s | 14,85 s | 67,40 s |

Artefatos completos, incluindo cada saída, gold, hash da imagem, auditoria de
dispositivo, dimensões de pré-processamento, amostra e métricas:

- `ocr-routing-poc/cord_pilot/runs/2026-08-22-external-sroie-d-n100/`
- `ocr-routing-poc/cord_pilot/runs/2026-08-22-external-invoices-pt-d-n100/`

O SROIE local usa a revisão `bffe40c...` do repositório
`jsdnrs/ICDAR2019-SROIE`; o InvoicesReceiptsPT usa a revisão `a3f7a8ad...` do
repositório `Francisco-Cruz/InvoicesReceiptsPT`. As revisões completas e o
hash do `data/raw/MANIFEST.json` estão no metadata de cada rodada.

Leitura honesta: o resultado é evidência de robustez de leitura do total em dois
domínios externos, com 92% nesta amostra e protocolo, mas não é prova de
generalização total para todos os documentos, nem de equivalência com Gemini,
nem de transferência do desempenho CORD de itens/menu. O resultado externo
também não deve ser comparado diretamente ao `82/98 (83,7%)` do total CORD,
porque o gold, idioma, distribuição e contrato de avaliação são diferentes.

## Leitura de mercado

Produtos comerciais também tratam recibos como extração documental especializada,
não como chat genérico. O [Amazon Textract AnalyzeExpense](https://docs.aws.amazon.com/textract/latest/APIReference/API_AnalyzeExpense.html)
retorna grupos de itens e campos-resumo; o [Google Document AI Custom Extractor](https://docs.cloud.google.com/document-ai/docs/custom-extractor-overview)
combina modelos de layout/foundation e prevê confiança por entidade; o
[Azure Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/custom-model?tabs=fott&view=doc-intel-4.0.0)
separa extração neural e baseada em template.

Esses produtos não são evidência de que o Qwen local os iguala. Eles reforçam
três escolhas de desenho: otimizar especificamente `line items` e `summary`,
medir por campo e usar confiança/revisão humana quando a qualidade não basta.

## Decisão de técnicas

| Técnica | Decisão | Motivo |
|---|---|---|
| QLoRA atual | manter como baseline | Cabe na RTX 5060 Ti 16 GB e já executou sem OOM; não confundir eficiência de memória com ganho de qualidade. |
| E3: normalização visual 448 | rejeitada no smoke | Empatou em completude e regrediu descrição/quantidade; não houve N=100. |
| Aumentar resolução/pixels | não fazer isoladamente agora | Pode ajudar detalhes, mas também criar OOD; primeiro medir a reprodução exata do treino. |
| `lr` maior | não repetir | `1e-5` já regrediu no smoke; a receita oficial Qwen menciona faixa mais conservadora, mas não é diretamente comparável. |
| Qwen2.5-VL-7B base 4-bit | rejeitado no smoke | Com parser canônico, teve 1/5 documentos completos; descrição/quantidade melhoraram, mas valor foi 4/8 versus 7/8 de D. |
| Qwen3-VL-8B + adapter SFT 4-bit | rejeitado no smoke | Mesmo treino CORD, prompt V1 e geração: 1/5 documentos completos versus 2/5 D; total/valor empataram, descrição/quantidade caíram. |
| E7a: grupos por número de itens | descartada | A completude D foi 37,0% em 1 item, 39,5% em 2–3 e 56,3% em 4+; não justifica reponderação simples. |
| DoRA (`r=16`, mesmos alvos) | executado no E9 | Melhorou a completude pontual para 42%, mas dobrou a latência e regrediu valores; permanece experimental. |
| rsLoRA | candidato posterior | Faz mais sentido junto de estudo de rank; ativá-lo com rank 16 muda a escala efetiva do adapter e não deve ser misturado com DoRA ou nova resolução. |
| LoftQ/PiSSA/EVA/CorDA | não priorizar | Exigem inicialização/SVD ou pesos não quantizados compatíveis e acrescentam risco operacional antes de resolver o problema visual. |
| Donut ou outro VLM documental | ablação de modelo posterior | Pode revelar um teto arquitetural para CORD, porém pede mapeamento de schema/métrica e não prova causalidade sobre o Qwen. |
| Novo SFT com dados de treino | após ablação de adapter | Deve usar apenas `train`, preservar prompt de treino/inferência e atacar erros de descrição/contagem sem reutilizar exemplos de `validation`. |

## Protocolo recomendado

1. E3 foi executado com largura máxima 448, LANCZOS e metadata de dimensões; o
   smoke N=5 regrediu campos e foi rejeitado sem N=100.
2. A ablação zero-shot Qwen2.5-VL-7B foi executada no mesmo N=5. O parser
   canônico aceitou exclusivamente sua cerca `json`; a métrica primária caiu de
   2/5 para 1/5 e a ablação foi rejeitada sem N=100.
3. O Qwen3-VL-8B com adapter SFT também foi executado, com 636 exemplos de
   treino, 160 de validação interna, três épocas, QLoRA `r=16`, `alpha=16`,
   `lr=2e-6` e imagens 448. No N=5, teve 1/5 documentos completos versus 2/5
   D; foi rejeitado sem N=100.
4. A auditoria E7a não encontrou justificativa para reponderar apenas por
   quantidade de itens. A validação externa seguinte foi executada no adapter D
   em `InvoicesReceiptsPT` e SROIE com métrica compatível apenas com `total`:
   92/100 em cada fonte, sem falha técnica; o conjunto PT teve três totais não
   previstos. O `test` oficial CORD permaneceu fechado.

## Limite de interpretação

Este levantamento é uma priorização de engenharia baseada em artigos, documentação
e práticas de produto. Ele não altera os resultados experimentais nem prova que
qualquer técnica melhorará CORD-v1. Cada proposta continua sujeita a smoke,
artefatos reprodutíveis e comparação pareada contra D.
