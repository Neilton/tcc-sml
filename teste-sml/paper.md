# Um único modelo multimodal pequeno para revisão SEO e OCR documental em português

## Resumo

Este trabalho investiga se um modelo multimodal de quatro bilhões de parâmetros pode, após ajuste eficiente, revisar artigos para SEO e reconhecer documentos visuais em português usando uma GPU de consumidor. O sistema usa o Qwen3-VL-4B-Instruct e um único adapter QLoRA treinado conjuntamente em duas tarefas: revisão de um artigo existente com preservação factual e extração, a partir da imagem, da transcrição completa e de campos estruturados de recibos, notas e comprovantes. O protocolo mede qualidade textual e estrutural offline, além de acompanhar o desempenho dos artigos em um blog existente. A meta OCR exige simultaneamente acurácia textual e macro-F1 por campo de pelo menos 80%. O treinamento e a inferência principal são locais; um LLM externo pode atuar como professor na criação do dataset SEO, mas não integra o sistema final. Este documento registra o desenho experimental. Resultados de qualidade permanecem pendentes até a execução em conjuntos de teste congelados.

Palavras-chave: small language model; visão-linguagem; QLoRA; SEO; OCR; documentos; português.

## 1. Problema e hipótese

SEO exige mais do que inserir palavras-chave: o texto deve responder à intenção de busca, ser legível, factual e estruturalmente publicável. OCR documental também combina duas capacidades: reconhecer todas as palavras e mapear valores para campos. A hipótese é que uma única representação multimodal compartilhada pode aprender ambas sem depender de dois modelos especializados.

H1. Um Qwen3-VL-4B-Instruct com um único adapter multitarefa melhora artigos existentes e atinge, em documentos PT-BR do escopo definido, acurácia textual e macro-F1 por campo de pelo menos 0,80.

A hipótese será rejeitada se qualquer uma das duas metas OCR falhar ou se o ajuste conjunto degradar uma tarefa em relação ao modelo-base.

## 2. Modelo e tarefas

O modelo-base é Qwen/Qwen3-VL-4B-Instruct; o treinamento usa a distribuição 4-bit do Unsloth e QLoRA. Não há braço 9B nem adapters independentes.

A tarefa <TASK_SEO> recebe artigo original, palavra-chave principal, palavras secundárias e intenção de busca. A saída segue schemas/seo_article.schema.json.

A tarefa <TASK_OCR> recebe a imagem de uma página. A saída segue schemas/ocr_record.schema.json e contém transcrição integral, tipo documental, emissor, data, moeda, total e itens.

O escopo OCR é limitado a recibos, notas e comprovantes em português do Brasil. PDFs são renderizados em imagens antes da entrada. Tesseract é somente baseline e não participa da inferência principal.

## 3. Dados

O dataset SEO é composto de pares artigo original/artigo otimizado. DeepSeek pode gerar o candidato otimizado; amostras são revisadas para fatos, naturalidade, intenção de busca e aderência ao schema. O piloto requer 100 pares e o estudo principal almeja pelo menos 1.000.

O dataset OCR contém imagem, transcrição humana integral e campos anotados. O piloto requer pelo menos 100 documentos; o estudo principal almeja 2.000. Divisões são feitas por documento e origem para evitar vazamento entre páginas ou versões.

O treino mistura as duas tarefas em proporção 1:1. Validação e teste permanecem congelados e não são usados para ajustar hiperparâmetros.

## 4. Treinamento

O treinamento é executado em uma RTX 5060 Ti de 16 GB com PyTorch CUDA 12.8, Unsloth, TRL, PEFT e bitsandbytes. A configuração inicial usa QLoRA 4-bit, rank 16, batch físico 1, acumulação de gradiente 8, gradient checkpointing, sequência máxima 4.096 e imagens redimensionadas para 448 pixels. Esses limites podem ser reduzidos em caso de falta de memória, sem trocar o modelo.

Antes do treino real, um smoke de dois passos precisa carregar imagem e texto, executar retropropagação e salvar o adapter. Esse gate mede compatibilidade, não acurácia.

## 5. Avaliação

Para OCR, a acurácia textual é max(0, 1 - WER), com tokenização por palavras. Campos estruturados usam macro-F1 por documento. A saída completa também precisa atingir SAS de pelo menos 0,99.

Para SEO, são comparados artigo original, modelo-base, modelo ajustado e teto do professor. O score offline inclui título, meta description, hierarquia, legibilidade, palavras-chave, FAQ e JSON-LD. O modelo ajustado deve superar o original em pelo menos 0,10. Pelo menos três avaliadores cegos analisam no mínimo 50 pares; a versão otimizada deve ser preferida ou empatada em 60% ou mais, sem perda factual crítica.

No blog existente, artigos tratados são comparados com controles semelhantes durante 28 dias antes e depois. São coletados impressões, cliques, CTR e posição média. A análise usa diferença-em-diferenças e é considerada secundária devido a sazonalidade, concorrência e atualizações do buscador.

## 6. Braços experimentais

- O: artigo original e Tesseract 5.3.4;
- B: Qwen3-VL-4B-Instruct sem ajuste;
- C: o mesmo modelo com adapter multitarefa;
- T: DeepSeek como teto offline de SEO.

A comparação principal é C contra B; O e T contextualizam o ganho.

## 7. Reprodutibilidade e estado

Os contratos, trainer e comandos estão documentados no README.md. O ambiente e o modelo Ollama foram configurados. O trainer multimodal e o smoke foram implementados. Na data deste protocolo, os datasets reais e as medições de qualidade ainda estão pendentes; portanto, nenhuma conclusão empírica é apresentada.

## 8. Ameaças à validade

Um único adapter pode sofrer interferência entre tarefas. Artigos com melhor score offline podem não obter mais tráfego. O escopo documental restrito não sustenta generalização para qualquer PDF. Dados sintéticos do professor podem transferir erros ou estilo artificial. Por isso, os resultados devem ser reportados separadamente por tarefa, tipo documental e origem dos dados.
