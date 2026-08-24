# Economia de inferência para extração estruturada de documentos: avaliação pareada de modelo local, modelo externo e roteamento seletivo

> **Estado do documento:** minuta acadêmica consolidada para revisão.  
> **Escopo empírico realizado:** piloto N=5, desenvolvimento/calibração N=100 e teste final N=100 no CORD-v1, com Qwen DoRA local, Qianfan-OCR local especializado, Gemini externo, H-Qwen, oracle, custo de API, latência e bootstrap pareado.  
> **Escopo não realizado:** TCO completo, energia medida, teste formal de equivalência/não inferioridade com margem e poder ratificados, execução online N=100 de H e generalização para outros domínios.  
> **Aviso institucional:** esta minuta usa ABNT como linha de base provisória. O template específico do MBA e o formulário institucional de declaração de uso de IA ainda precisam ser confirmados antes da submissão.

## Resumo

Tarefas de extração estruturada de documentos combinam percepção visual, interpretação semântica, validação de campos e decisão operacional sobre quando aceitar ou escalar uma saída. Esta monografia compara duas estratégias locais — Qwen3-VL-4B 4-bit adaptado com DoRA e Qianfan-OCR BF16 especializado em documentos — com `google/gemini-3.7-flash` no CORD-v1. Os contrastes principais são cada modelo local contra o Gemini, nos mesmos 100 documentos do split oficial de teste. Qianfan obteve 42% de documentos integralmente corretos, Qwen 32% e Gemini 53%. Qianfan−Gemini foi −11 pontos percentuais, IC95% bootstrap `[−20; −2]`; Qwen−Gemini foi −21 pontos, IC95% `[−31; −11]`. Qianfan teve mediana de 4,12 s, Qwen 31,69 s e Gemini 4,71 s. O roteador H-Qwen, calibrado em validação e congelado, escalou 100/100 documentos e não reduziu custo ou transferência externa. Conclui-se que o modelo documental especializado aproximou o melhor resultado local da referência e igualou sua ordem de latência, mas ainda não sustentou paridade de qualidade. O modelo geral adaptado demonstrou viabilidade local, porém com distância maior. Features estruturais de uma única inferência foram insuficientes para roteamento seguro.

**Palavras-chave:** extração estruturada de documentos; modelos pequenos de linguagem; modelos visão-linguagem; QLoRA; roteamento seletivo; avaliação reprodutível.

## Abstract

Structured document extraction combines visual perception, semantic interpretation, field validation, and a decision about whether to accept or escalate an output. This monograph compares two local strategies on CORD-v1: 4-bit Qwen3-VL-4B adapted with DoRA and BF16 Qianfan-OCR specialized for document intelligence. Both are compared separately with `google/gemini-3.7-flash` on the same 100 documents from the official test split. Qianfan achieved 42% fully correct documents, Qwen 32%, and Gemini 53%. Qianfan−Gemini was −11 percentage points, with a paired bootstrap 95% CI of `[−20; −2]`; Qwen−Gemini was −21 points, CI `[−31; −11]`. Median generation latency was 4.12 s for Qianfan, 31.69 s for Qwen, and 4.71 s for Gemini. The frozen H-Qwen router escalated all 100 documents and reduced neither cost nor external transfer. The specialized document model narrowed the local quality gap and reached the external model's latency range, but did not establish quality parity. The adapted general model was operationally feasible but remained further behind. Structural features from a single inference were insufficient for safe routing.

**Keywords:** structured document extraction; small language models; vision-language models; QLoRA; selective routing; reproducible evaluation.

## Lista de siglas

- **B** — braço base local: modelo visão-linguagem sem adapter.
- **C** — braço local com adapter QLoRA legado; não é ainda um adapter OCR-específico confirmatório.
- **D** — identificador histórico de runs locais dedicados/DoRA; não designa o híbrido no escopo final.
- **H-Qwen** — braço híbrido: saída Qwen aceita localmente ou escalada a L conforme roteador congelado.
- **L** — LLM completo, definido e congelado antes do teste final.
- **R** — OCR e regras determinísticas.
- **S-Qianfan** — braço local especializado em inteligência documental, `baidu/Qianfan-OCR` BF16.
- **S-Qwen** — braço local geral adaptado, Qwen3-VL-4B 4-bit com adapter DoRA.
- **CORD-v1** — *Consolidated Receipt Dataset*, conjunto público de recibos.
- **EM** — *exact match*, correspondência exata sob normalização previamente definida.
- **KIE** — *key information extraction*.
- **LLM / SLM / VLM** — modelo grande de linguagem / modelo pequeno de linguagem / modelo visão-linguagem.
- **PII** — informação pessoal identificável.
- **QLoRA** — adaptação de baixo posto sobre base quantizada.
- **TCO** — custo total de propriedade.

---

# 1. Introdução

## 1.1 Problema de pesquisa

Recibos, notas, comprovantes e formulários apresentam um problema de automação que não se reduz à leitura de caracteres. Uma solução precisa localizar informação visual, decidir qual número corresponde ao total, distinguir itens, lidar com campos ausentes, produzir uma estrutura válida e registrar quando não há evidência suficiente para aceitar a resposta. Um campo formalmente bem formado pode estar semanticamente errado; por exemplo, um valor extraído como total pode ser, na realidade, subtotal, desconto ou preço de item. Assim, a unidade de análise não é somente a acurácia de transcrição, mas a utilidade de um documento estruturado para um processo posterior.

Há dois vazios práticos. O primeiro é de comparabilidade: evidências públicas sobre modelos pequenos frequentemente usam classificação textual, benchmarks de fornecedor ou tarefas diferentes de imagem documental para JSON. O segundo é de decisão: mesmo que um modelo local resolva a maior parte dos documentos, o sistema precisa explicitar quais casos serão aceitos, quais serão escalados e quais exigirão revisão humana. Em documentos sensíveis, uma resposta plausível sem suporte visual pode gerar custo operacional ou risco de tratamento inadequado.

O presente trabalho organiza esses elementos pela noção operacional de **economia de inferência**. O termo não é proposto como taxonomia universal; ele designa, neste estudo, a organização conjunta de decisões de qualidade, latência, uso de memória, energia, custo, egress e revisão humana. A pergunta não é se um modelo pequeno é superior em abstrato, mas em que tarefa, sob qual contrato, com que erro aceitável e com quais salvaguardas ele pode ser utilizado.

Embora OCR e extração de recibos constituam o domínio experimental, o objeto central não é o OCR isoladamente. O trabalho investiga a **alocação eficiente de capacidade de inferência sob incerteza**: decidir quando a capacidade do modelo local é suficiente, quando sua saída deve ser recusada e quando um modelo de maior capacidade pode justificar o custo e a transferência adicionais. Essa formulação impede que a pesquisa seja reduzida a uma comparação de acurácia entre modelos e conecta qualidade, risco, custo, privacidade operacional e revisão humana em uma mesma decisão arquitetural.

## 1.2 Questão de pesquisa e objetivos

**Questão central.** Em uma tarefa documental estreita, com esquema fixo e contexto definido, um modelo local pequeno/multimodal ajustado pode alcançar qualidade próxima à de um LLM maior com menor custo operacional ou menor transferência externa, preservando uma política segura de revisão para os casos incertos?

O objetivo geral é investigar a viabilidade de uma arquitetura híbrida de extração estruturada que combine processamento local, validação, roteamento seletivo baseado em incerteza e revisão humana quando necessária. O estudo não parte da premissa de que o SLM substituirá integralmente o LLM; ele investiga em quais documentos a execução local é suficiente e em quais a escalada para um modelo de maior capacidade produz ganho qualitativo justificável. Os objetivos específicos são:

1. definir uma população documental, um contrato de dados e um gold com proveniência verificável;
2. comparar separadamente S-Qianfan e S-Qwen com L no mesmo conjunto final, mantendo H-Qwen como experimento de roteamento;
3. medir qualidade semântica por campo e por documento, mantendo falhas no denominador;
4. calibrar a política de roteamento sem usar o teste final;
5. medir custo direto de API, tempo e egress por documento de modo reproduzível, mantendo energia e TCO completo fora das alegações realizadas;
6. delimitar o que os resultados permitem, ou não permitem, afirmar para outros domínios.

O trabalho é organizado em três etapas analíticas. A primeira mede até onde o modelo local pode ser especializado sob o hardware e os dados disponíveis. A segunda caracteriza esse limite, identificando campos, layouts e tipos de documento em que o modelo local falha ou permanece confiável. A terceira investiga se um roteador consegue prever esses casos antes da aceitação da resposta. Assim, o roteamento não é um apêndice independente do experimento: ele é a consequência operacional da caracterização do limite do SLM.

| Etapa | Pergunta | Evidência principal | Produto analítico |
|---|---|---|---|
| Capacidade local | Qual qualidade o SLM congelado alcança? | S e L no mesmo teste | qualidade por campo, documento e recurso |
| Caracterização do limite | Onde o SLM acerta, falha ou produz risco? | análise pareada, atlas de erros e subgrupos | perfis de dificuldade e recuperabilidade |
| Roteamento | É possível prever quais casos precisam de maior capacidade? | H, oracle e baselines congelados | cobertura, risco, custo e escalada |

Essa sequência deve orientar a leitura dos resultados e a apresentação da banca: capacidade local → limite observado → previsão do limite → roteamento. O modelo local não precisa substituir o LLM em todos os documentos para que a arquitetura seja útil; precisa resolver com segurança uma fração identificável dos casos e encaminhar os demais segundo uma política mensurável.

## 1.3 Hipóteses avaliadas e regra de interpretação

**H1a — Qianfan versus L.** Qianfan seria descrito como próximo de L somente se a diferença pareada fosse compatível com margem operacional previamente aceita. O resultado foi 42% contra 53%, diferença de −11 pontos percentuais e IC95% `[−20; −2]`; sem margem/poder pré-registrados e com intervalo negativo, não se alega equivalência ou não inferioridade.

**H1b — Qwen versus L.** Qwen obteve 32% contra 53%, diferença de −21 pontos percentuais e IC95% `[−31; −11]`. A adaptação DoRA não sustentou proximidade com L neste teste.

**H2 — valor do roteamento Qwen.** H-Qwen deveria reduzir chamadas externas ou custo frente a `always-L` sem violar o risco seletivo provisório. O threshold foi calibrado fora do teste e congelado. No `final_test`, H-Qwen escalou 100/100 documentos, igualou L em qualidade e custo e, portanto, não sustentou a hipótese.

**H3 — complementaridade entre S e L.** O teto `oracle` deveria superar ambos os braços para demonstrar espaço de seleção. O oracle alcançou 57%, contra 53% de L, porque S acertou quatro documentos que L errou. A hipótese foi sustentada de forma limitada e assimétrica: L teve 25 acertos exclusivos.

Um novo ajuste QLoRA/DoRA não integra essas hipóteses finais. Ele permanece como possibilidade de trabalho futuro e exigirá novo ciclo de desenvolvimento, calibração e teste, sem reutilizar o `final_test` já observado.

## 1.4 Contribuições e delimitações

As contribuições realizadas são: (a) contrato e amostras CORD-v1 rastreáveis; (b) comparação pareada de uma estratégia local adaptada e uma especializada contra a mesma referência externa; (c) roteador Qwen calibrado fora do teste e congelado; (d) avaliação de H-Qwen, baselines e oracle; (e) métricas por documento e campo, custo, latência, egress e intervalos bootstrap; e (f) atlas de erros. A contribuição metodológica é separar ganho por adaptação de um modelo geral, ganho por escolha de uma arquitetura documental especializada e decisão de aceitação operacional.

O estudo não mede TCO completo, energia, margem formal de não inferioridade com poder, execução online N=100 de H, generalização fora de CORD nem efetividade de OCR textual clássico. O fluxo é imagem → VLM → JSON; ele não deve ser descrito como Tesseract → texto → SLM. CORD não representa automaticamente notas fiscais brasileiras, KYC, logística ou prontuários.

## 1.5 Organização do trabalho

O Capítulo 2 apresenta a base conceitual. O Capítulo 3 descreve método, contrato, dados e métricas. O Capítulo 4 apresenta implementação e resultados experimentais. O Capítulo 5 discute evidência, ameaças, custo, roteamento e implicações institucionais. O Capítulo 6 delimita uma replicação confirmatória futura. O Capítulo 7 conclui.

# 2. Fundamentação teórica e evidência externa

## 2.1 Modelos pequenos, grandes e multimodais como papéis de implantação

Neste trabalho, SLM e LLM são rótulos operacionais, não faixas universais de parâmetros. Um modelo pode ser adequado para implantação local por caber em uma GPU disponível, obedecer a requisitos de latência e permitir controle do fluxo de dados; outro pode desempenhar o papel de modelo de maior capacidade por ser chamado apenas para casos difíceis. VLM designa um modelo que recebe conteúdo visual além de texto. Quantização é uma representação numérica que pode reduzir memória de inferência; não é, por si, prova de qualidade ou economia.

Pecher, Srba e Bielikova (2025) comparam modelos pequenos especializados e modelos grandes gerais em tarefas de classificação textual e relatam que a relação entre tamanho de dados e qualidade depende da tarefa. Lepagnol et al. (2024) também avaliam classificação textual em múltiplos conjuntos e escalas de modelos. Essas fontes ajudam a motivar a pergunta de especialização, mas não validam extração multimodal de recibos para JSON. Documentação de Qwen, Gemma e Phi constitui evidência de fornecedor ou preprint quando aplicável e deve permanecer separada dos achados locais.

Qianfan-OCR é apresentado por Dong et al. (2026) como modelo de aproximadamente 4 bilhões de parâmetros especializado em inteligência documental ponta a ponta, incluindo reconhecimento, layout e KIE. Essa evidência de preprint/model card motiva tratá-lo como estratégia distinta do Qwen adaptado, mas seus benchmarks de fornecedor não substituem o teste local pareado. Neste trabalho, os dois modelos locais são comparados separadamente ao mesmo Gemini para evitar transformar diferença arquitetural em alegação causal de superioridade.

## 2.2 OCR, KIE e compreensão direta de imagem para estrutura

OCR clássico busca transcrever texto de uma imagem. Um pipeline pós-OCR usa essa transcrição — frequentemente combinada com posições e regras — para identificar entidades e relações. Em contraste, modelos de compreensão documental podem receber imagem e instrução e gerar diretamente uma estrutura. Donut é exemplo de abordagem OCR-free para compreensão documental (Kim et al., 2022). DocVQA evidencia a diversidade de perguntas e layouts de documentos (Mathew, Karatzas e Jawahar, 2021).

Essa distinção importa metodologicamente. O piloto desta monografia reutiliza imagem e anotação de CORD para uma tarefa provisória de imagem → JSON de total e itens. Portanto, ele mede uma integração de VLM e contrato estruturado, não a capacidade de recuperar perda de evidência em uma cadeia OCR textual. Quando o OCR textual falhar — imagem truncada, texto ilegível ou contexto ausente — um LLM que recebe somente o texto não pode recuperar automaticamente os pixels perdidos. A rota correta pode ser re-OCR multimodal local ou revisão humana.

O ecossistema PaddleOCR ilustra a diferença entre *parsing* e KIE. O PaddleOCR-VL 1.6 é um VLM compacto de 0,9 bilhão de parâmetros orientado a análise de layout e reconhecimento de elementos, com saídas de parsing em Markdown/JSON; seu resultado público de 96,33% refere-se ao OmniDocBench v1.6 e não à extração do contrato `total + items` do CORD-v1 (Zhang et al., 2026). O PP-StructureV3 acrescenta estrutura e coordenadas mais granulares. Já a documentação oficial informa que o KIE legado do PP-StructureV2 será descontinuado e recomenda o PP-ChatOCRv4 para extração de chaves. O PP-ChatOCRv4, porém, é uma cadeia composta por OCR, LLM e MLLM opcional, podendo usar serviço Qianfan ou um endpoint local compatível com OpenAI (PaddlePaddle, 2026a; 2026b). Logo, seu resultado não pode ser atribuído ao PaddleOCR-VL 0,9B isoladamente nem entrar como braço S comparável sem congelar todos os componentes.

## 2.3 LoRA, QLoRA e o adapter legado

LoRA congela a matriz de pesos original \(W\) e aprende uma atualização de baixo posto, formalizada por \(W' = W + BA\), em que \(B\) e \(A\) têm posto \(r\) reduzido (Hu et al., 2022). QLoRA combina uma base quantizada com adapters treináveis, buscando reduzir a memória necessária durante o ajuste (Dettmers et al., 2023). Quantização de treinamento e quantização de inferência são decisões distintas e devem ser registradas separadamente.

O adapter disponível neste projeto tem manifesto com base `unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit`, 14.000 exemplos de treino, 1.501 de avaliação, três épocas, sequência máxima 4.096, imagem 448, *train loss* 0,0208993, melhor *eval loss* 0,0051520 e `checkpoint-5250`. As tarefas declaradas são mistas, SEO e OCR. Auditoria prévia indicou contribuição OCR efetivamente baseada em um documento replicado frente ao volume de SEO. Logo, ele é um artefato legado de viabilidade: não permite atribuir causalmente a diferença B→C a especialização OCR, nem apoiar alegação de generalização. Um novo C confirmatório exigirá gold OCR congelado, proveniência documentada e separação entre treino, calibração e teste.

## 2.4 Dados, gold e prevenção de vazamento

Uma avaliação séria começa antes do modelo. Cada documento deve possuir `document_id`, hash do original e da imagem normalizada, origem, licença, tipo documental, fornecedor, template, split, referência ao gold, locator físico e grupo de duplicidade quando houver. A unidade de divisão não pode ser apenas a linha de um Parquet: documentos do mesmo fornecedor ou template podem induzir vazamento de layout. O split confirmatório deve agrupar por fornecedor e template, avaliando separadamente templates conhecidos e não vistos.

O gold deve ser produzido ou revisado por dois anotadores cegos, com manual de anotação, regras de aplicabilidade, região de evidência quando possível, adjudicação, versionamento e medida de concordância. Campos ausentes não devem ser convertidos em zero; devem manter `applicable=false` e permitir medir alucinação. Itens aninhados, descontos, subtotais e moedas requerem contrato explícito. Valores monetários ambíguos devem preservar `raw_value`; a normalização para `Decimal` só é admissível em subconjunto inequivocamente parseável.

## 2.5 Predição seletiva, risco e calibração

Predição seletiva permite que um sistema se abstenha quando não tem confiança suficiente. Se \(g(x)\) indica aceitação, a cobertura é \(\mathrm{coverage}=\frac{1}{N}\sum_i g(x_i)\); o risco seletivo é o erro apenas entre itens aceitos, \(\mathrm{risk}_{sel}=\frac{\sum_i g(x_i)\ell_i}{\sum_i g(x_i)}\), quando o denominador é positivo. Curvas de risco versus cobertura e sua área resumem a troca entre automação e erro (Geifman e El-Yaniv, 2017).

Em geração estruturada, confiança não deve ser confundida com probabilidade calibrada de correção. Guo et al. (2017) mostram que redes modernas podem ser mal calibradas; seus resultados de *temperature scaling* são de classificação e não validam automaticamente um escore para VLM generativo. Por isso, este trabalho separou gates estruturais de um escore \(a(x)\), calibrado no split `validation` e congelado antes do `final_test`.

## 2.6 Cascatas e roteamento

FrugalGPT formula cascatas de modelos para equilibrar qualidade e custo (Chen, Zaharia e Zou, 2024). RouteLLM aprende roteadores com dados de preferência para otimizar uma troca qualidade/custo entre modelos (Ong et al., 2025). Nenhuma dessas referências prescreve entropia semântica, limiar universal 0,7 ou política diretamente transferível a recibos multimodais.

O mecanismo implementado é deliberadamente auditável: características observáveis verificam parse, campos obrigatórios, valores ausentes, consistência numérica simples e dimensões da imagem; apenas depois o escore \(a(x)\) decide a aceitação local. O limiar \(\tau\) não foi escolhido no teste final. O executor prevê revisão humana quando o gate estrutural falha ou o egress é vedado. O experimento não implementou detector robusto de OOD ou de injeção; esses controles permanecem requisitos de implantação.

### 2.6.1 Roteamento baseado em incerteza e entropia semântica

É importante distinguir as referências. RouteLLM não define, por si só, a regra “entropia semântica menor que 0,7 permanece no SLM”. Seu método original aprende um roteador a partir de dados de preferência entre modelos e calibra a decisão conforme o ganho de qualidade e o custo de escalada. A entropia semântica é um sinal de incerteza explorado em trabalhos posteriores e pode ser incorporada a um roteador, mas não deve ser atribuída indistintamente ao RouteLLM nem transferida como limiar universal.

Uma extensão futura é usar incerteza de extração estruturada por auto-consistência. Dadas \(k\) inferências do SLM para o mesmo documento, podem ser calculados, por exemplo, o desacordo sobre a quantidade de itens, o número de totais distintos e a divergência por campo:

\[
U(x)=w_1U_{total}+w_2U_{items}+w_3U_{description}+w_4U_{quantity}+w_5U_{amount}.
\]

Quando as respostas convergem em estrutura e campos, \(U(x)\) tende a ser menor; quando variam em número de itens, total ou associação entre descrição e valor, \(U(x)\) tende a ser maior. O vetor pode ainda incluir log-probabilidades, qualidade da imagem, complexidade visual e distância de distribuição. Essa hipótese não foi testada: a versão realizada utilizou uma única inferência e características estruturais simples.

Antes de treinar H-Qwen, foi calculado um `oracle` com os resultados pareados de Qwen e L na calibração. Para cada documento, o rótulo indicou se L corrigia Qwen. O `oracle` não é implementação; é um teto analítico. O baseline `random_same_budget`, previsto no desenho amplo, não foi necessário para interpretar o ponto final porque H-Qwen escalou 100% do teste; sua ausência permanece desvio documentado do protocolo completo.

O objetivo passa, portanto, de maximizar apenas a acurácia do SLM para minimizar custo sujeito a uma qualidade mínima:

\[
\min_{\tau} Cost(\tau) \quad \text{sujeito a} \quad Quality(\tau) \geq Q_{min}.
\]

Essa formulação permitiu medir quanto do ganho de L poderia ser recuperado pelo H-Qwen. No teste, a resposta foi zero economia: H-Qwen escalou todos os documentos.

### 2.6.2 Aprendizado de deferência e complementaridade

O objetivo correto do roteador não é estimar somente se a resposta local está correta. *Learning to defer* modela conjuntamente o preditor e a decisão de encaminhar a um especialista, incorporando o desempenho e o custo desse especialista (Mozannar e Sontag, 2020). Charusaie et al. (2022) mostram que treinar um preditor para erro médio e somente depois acrescentar um rejeitador pode perder justamente os padrões de complementaridade. No presente contexto, L desempenha o papel de especialista e a decisão deve distinguir quatro resultados pareados: ambos corretos, somente S correto, somente L correto e ambos incorretos.

Se \(S\in\{0,1\}\) e \(L\in\{0,1\}\) indicam correção integral, o ganho esperado de substituir a resposta local pela externa é:

\[
\Delta(x)=P(L=1,S=0\mid x)-P(L=0,S=1\mid x).
\]

Uma política sensível a recurso escala quando esse ganho excede a penalidade incremental de custo e latência:

\[
\Delta(x)>\lambda C_{cloud}+\mu T_{cloud}.
\]

Essa formulação penaliza tanto deixar de escalar um caso corrigível por L quanto destruir um acerto exclusivo de S. RouteLLM aproxima uma questão relacionada aprendendo preferência entre modelo forte e fraco (Ong et al., 2025). AutoMix acrescenta autoverificação e um metaverificador antes da escalada (Aggarwal et al., 2024). RouterBench formaliza comparação por qualidade e custo e mostra que uma cascata depende criticamente da precisão de seu juiz (Hu et al., 2024). Nenhum desses resultados é diretamente transferível a imagem→JSON; eles fundamentam o desenho do próximo experimento.

### 2.6.3 Sinais semânticos, consistência e ancoragem visual

O experimento realizado observou uma geração por documento. Trabalhos de predição seletiva em geração indicam que a repetição entre amostras pode calibrar melhor a decisão do que likelihood ou autodeclaração de confiança em determinadas tarefas (Cole et al., 2023). A entropia semântica agrupa gerações por significado antes de medir incerteza e detecta confabulações, mas requer várias amostras e não detecta necessariamente erros sistemáticos estáveis (Farquhar et al., 2024). *Semantic Entropy Probes* tenta aproximar essa incerteza a partir de estados internos de uma única geração, reduzindo o custo, mas permanece evidência de workshop/preprint e não foi validado em KIE multimodal (Kossen et al., 2024).

Para recibos, a unidade adequada é o campo estruturado, não o JSON inteiro. Uma extensão deve medir concordância de `total`, quantidade de itens e alinhamento entre descrição, quantidade e valor; combinar log-probabilidades por campo; e verificar se os valores estão ancorados no OCR ou em regiões da imagem. Essa necessidade é apoiada por resultados de Document VQA que mostram conflitos entre percepção visual e resposta cognitiva (Shao et al., 2025) e defendem avaliar explicitamente a proveniência multimodal da resposta (Nourbakhsh et al., 2025). Esses sinais são hipóteses para nova calibração, não resultados desta execução.

## 2.7 Hierarquia de evidência e benchmarks externos

Há três camadas que não devem ser combinadas numericamente. A primeira são estudos revisados por pares, como Pecher et al. (2025), Lepagnol et al. (2024), LoRA, QLoRA e trabalhos de predição seletiva. A segunda são relatórios, model cards e benchmarks de fornecedor de Qwen, Gemma e Phi; são úteis para contexto, mas não equivalem a validação independente do cenário deste estudo. A terceira é evidência local, que nesta monografia é o piloto CORD-v1 N=5.

Artificial Analysis pode ser usado como snapshot externo datado para entender preço por milhão de tokens, velocidade e o indicador *cost per task* de seu índice. Esse indicador é média ponderada das tarefas do índice, não custo por recibo CORD e não substitui o braço L no mesmo `final_test`. Da mesma forma, números de demonstrações comerciais — como TRACER — precisam ser apresentados como demonstração ou benchmark de fornecedor, sem transferência automática para o experimento local.

## 2.8 Custo total, recurso computacional e energia

O custo marginal por documento pode ser expresso como \(C_{marg}=C_{compute}+C_{API}+C_{egress}+C_{retry}+C_{human}\). O custo por documento correto é \(C_{correct}=\frac{C_{total}}{\#\,documentos\ corretos}\), desde que a definição de correção seja pré-registrada. Para TCO, entram adicionalmente amortização de hardware, treinamento, armazenamento, manutenção, observabilidade e governança. Um braço aparentemente barato pode tornar-se caro se requer grande taxa de revisão, retries ou falhas.

Medição de energia não pode ser inferida com segurança a partir de uma lembrança de tempo de treino ou de benchmark alheio. Henderson et al. (2020) defendem relato sistemático de energia e carbono; Poddar et al. (2025) mostram que energia de inferência depende de tarefa, modelo, prompt, sistema, comprimento de saída e tempo de resposta. Neste trabalho, energia medida e energia estimada serão rotuladas de modo distinto. VRAM de `torch` alocada, reservada e memória NVML também devem ser apresentadas separadamente, sem soma.

## 2.9 Fluxo de dados e proteção de dados

Processamento local pode oferecer maior controle operacional e reduzir transferência externa observada, mas não equivale automaticamente a conformidade, soberania ou ausência de risco. Recibos e documentos podem conter nome, endereço, CPF, cartão, geolocalização e inferências. A LGPD exige análise de finalidade, necessidade, segurança, papéis de controlador, operador e suboperador, retenção, eliminação, controle de acesso e auditoria. A Resolução CD/ANPD nº 19/2024 é relevante para transferência internacional de dados.

A métrica `no_external_transfer_rate` deve indicar a fração de documentos cuja rota observada não enviou conteúdo a provedor externo. Ela é métrica operacional, não certificado jurídico. Antes de qualquer braço externo, a pesquisa deve congelar política de egress, base legal, mecanismo de transferência, retenção, região, suboperadores, criptografia, ACL, logs sem PII e procedimento de eliminação. Treinamento em GPU cloud pode expor dados mesmo quando apenas o adapter é baixado ao final.

## 2.10 Modelos locais, soberania operacional e capacidade institucional

O uso de modelos locais pode ser relevante para governos, universidades, hospitais, instituições financeiras e organizações que tratam documentos sensíveis não apenas por uma possível economia de API, mas por aumentar opções de controle sobre infraestrutura e fluxo de dados. O Plano Brasileiro de Inteligência Artificial 2024–2028 associa infraestrutura pública de IA, modelos em português, dados nacionais e redução de dependência externa à soberania tecnológica e de dados (BRASIL, 2024). Essa motivação não transforma implantação local em requisito universal; ela justifica avaliá-la como alternativa arquitetural mensurável.

Neste trabalho, soberania é decomposta em quatro dimensões. **Soberania de dados** refere-se à capacidade de definir onde dados e derivados são processados, armazenados, retidos e eliminados. **Soberania operacional** refere-se à continuidade do serviço, à possibilidade de operar sem uma API externa e ao controle de atualização e disponibilidade. **Soberania tecnológica** diz respeito à capacidade de inspecionar, adaptar, substituir e manter componentes sem dependência exclusiva de um provedor. **Soberania decisória** exige que critérios de aceite, escalada, revisão e responsabilização permaneçam sob governança institucional. Aspectos linguísticos e culturais também importam quando dados, terminologia e serviços públicos são específicos do contexto brasileiro.

| Dimensão | Ganho potencial do processamento local | Condições e limites |
|---|---|---|
| Dados | reduzir documentos e bytes transferidos a terceiros; controlar retenção e região | exige ACL, criptografia, logs, descarte, minimização e base legal; local não significa automaticamente conforme à LGPD |
| Operação | continuidade sem indisponibilidade, mudança de preço ou retirada de endpoint externo | exige hardware, capacidade, monitoramento, atualização, contingência e equipe |
| Tecnologia | adaptar modelo e contrato ao domínio; maior portabilidade entre fornecedores | pesos, licenças, toolchains, GPU e cadeia de suprimentos ainda podem criar dependência |
| Decisão | manter gates, limiares, auditoria e revisão sob política institucional | requer governança, responsável, validação, explicabilidade operacional e trilha de auditoria |
| Economia | reduzir custo marginal de API em volume e reservar o modelo maior para exceções | só pode ser afirmado com TCO, taxa de fallback, custo humano e qualidade observados |

Processamento local não elimina risco. Ele desloca responsabilidades para a instituição: correções de segurança, controle de acesso interno, vulnerabilidades de dependências, cadeia de suprimentos de modelos, capacidade de recuperação, licenciamento e qualificação da equipe. A Recomendação da UNESCO sobre Ética da Inteligência Artificial enfatiza governança de dados, privacidade, rastreabilidade, auditabilidade e supervisão humana; o AI Risk Management Framework do NIST organiza características como segurança, resiliência, privacidade e responsabilização. Assim, o ganho defensável não é “o dado está seguro porque o modelo é local”, mas “a arquitetura reduziu transferência externa observada sob controles explicitamente auditados”.

As métricas correspondentes são `no_external_transfer_rate`, quantidade de documentos e bytes enviados externamente, cobertura local, risco seletivo dos casos aceitos, custo de API por documento correto, latência, falhas de provedor e política de retenção/retry. Essas métricas tornam privacidade operacional e autonomia observáveis sem convertê-las em certificado jurídico.

## 2.11 Limites de transferência entre domínios

O padrão arquitetural documento multimodal → extração estruturada → confiança → aceite, escalonamento ou revisão humana pode ser uma hipótese aplicável a recibos, KYC, formulários, logística e compliance. Contudo, cada domínio exige gold próprio, schemas próprios, análise de mudança de distribuição e custo de erro. Na saúde, o escopo é apenas hipótese futura de apoio administrativo para extração ou pré-preenchimento; não inclui diagnóstico, interpretação clínica autônoma ou validação de imagem médica. Orientações da FDA ilustram o tipo de avaliação de risco exigida nos Estados Unidos, mas não são norma brasileira. O enquadramento sanitário brasileiro exigiria análise específica fora do escopo.

### Matriz de transferibilidade

| Domínio | Exemplo de fluxo | Evidência necessária | Erro crítico | Papel humano |
|---|---|---|---|---|
| Recibos/faturas | total, itens, impostos | gold por fornecedor/template | total falso, item omitido | adjudicação de exceções |
| KYC/financeiro | campos de cadastro e comprovantes | autorização, PII, gold e regras regulatórias | identidade ou valor incorreto | decisão de risco e exceções |
| Logística/compliance | ordens, comprovantes, códigos | templates e regras de negócio | não conformidade ou perda de rastreio | liberação e investigação |
| Saúde administrativa | pré-preenchimento de campos documentais | gold clínico-administrativo e validação própria | informação de prontuário errada | revisão profissional obrigatória |

# 3. Método experimental e limites confirmatórios

## 3.1 Desenho geral

O estudo realizado é uma comparação pareada por documento: S e L recebem os mesmos documentos do `final_test` congelado e produzem saídas sob o mesmo contrato; H escolhe uma dessas saídas sem consultar o gold. A população observada é o split oficial `test` do CORD-v1, com 100 recibos. Ela não deve ser ampliada a notas, comprovantes ou outros domínios sem protocolo de dados e gold correspondente.

O ciclo operacional implementado é:

```text
documento → manifesto → S → features sem gold → p(erro local)
                                             ├─ S, se score<τ
                                             ├─ L, se score≥τ e egress autorizado
                                             └─ revisão humana, se gate falha ou egress é vedado
```

## 3.2 Artefatos, identificadores e linhagem

O manifesto é a autoridade para recuperar exatamente a linha usada. Cada registro deve conter: `document_id`, `source_image_id`, `ground_truth_meta_image_id`, `physical_ordinal`, `parquet_relpath`, `row_group`, `row_offset`, `original_split`, `image_id`, `image_sha256`, `normalized_image_sha256`, `ground_truth_sha256`, `parquet_sha256`, `source`, `license`, `merchant_id`, `template_id`, `duplicate_group_id`, `split`, `eligible`, `exclusion_reason` e `gold_ref`.

O `document_id` de CORD segue `cord-v1:{split}:{image_id}:{sha256}`. O ordinal físico é derivado de shards em ordem lexicográfica e posição física no Parquet. Isso evita rescan ambíguo. A linhagem é: bruto → manifesto → deduplicação e agrupamento → `train`, `model_val`, `router_calibration`, `pilot`, `final_test`. O teste final é proibido para escolher prompt, normalização, margem, modelo, limiar ou regras de roteamento.

## 3.3 Gold e anotação humana

O experimento usa as anotações estruturadas publicadas no CORD-v1, transformadas pelo contrato congelado de total e itens. Não houve nova dupla anotação humana; por isso, o trabalho mede concordância com esse gold derivado, não verdade operacional adjudicada para documentos brasileiros. Uma replicação externa deverá usar dois anotadores cegos e independentes e manual que defina campos aplicáveis, campo ausente, múltiplos totais, moeda, desconto, imposto, frete, gorjeta, itens repetidos, ordem e casos ilegíveis.

No CORD, campos ausentes permanecem não aplicáveis e não são convertidos em zero. O uso de dados registra origem, licença, hashes e split. A ausência de adjudicação própria permanece ameaça à validade de construto e deve ser corrigida antes de transferir as alegações a processos institucionais.

## 3.4 Contrato de saída e normalização

O contrato piloto é deliberadamente restrito a `total` e `items`. `menu` objeto é normalizado para lista de um; lista permanece lista. Para itens primários, o mapeamento CORD congelado é `nm → description`, `cnt/num → quantity`, `price → amount`. `sub_*`, `discountprice`, `unitprice` e `itemsubtotal` ficam fora do alvo piloto. `raw_value` é sempre preservado; `normalized_value` só existe quando a regra de normalização é aplicável e inequivocamente definida.

O schema de predição deve ser separado do schema de manifesto e do schema/gold. Resposta bruta, JSON parseado, saída normalizada e erro de validação serão registrados. No protocolo confirmatório, retries, tentativas de reparo e parâmetros de decodificação serão os mesmos para braços comparáveis ou explicitamente analisados como variável experimental. No piloto, uma geração por documento foi planejada; qualquer afirmação sobre `attempts=1`, `retries=0` e `repair_attempts=0` precisa apontar a metadata/preflight que a prove, não apenas aos JSONs de previsão.

## 3.5 Braços experimentais e comparabilidade

| Braço | Entrada | Saída | Estado final |
|---|---|---|---|
| S-Qianfan | imagem → Qianfan-OCR BF16 especializado | total e itens em JSON | executado N=100; extensão retrospectiva |
| S-Qwen | imagem → Qwen3-VL-4B 4-bit + adapter DoRA | total e itens em JSON | executado N=100 |
| L | mesma imagem → `google/gemini-3.7-flash` | mesmo contrato | executado N=100 |
| H-Qwen | features de S-Qwen → aceita Qwen ou seleciona L | mesmo contrato + decisão | replay pareado N=100 |
| `oracle` Qwen/L | acertos de Qwen e L observados com gold | teto analítico | calculado, não implantável |

Qianfan, Qwen e L usaram os mesmos IDs, ordem, prompt, schema e normalizador. O snapshot Qwen foi `24b9da6f9f8fddac102e2240fa0d073f98c65b75`; o hash do adapter DoRA foi `7060d937634296961e0ae0f5a7efc1faa0afed0301e9fc89d6bb5b2607e2cfc5`. A revisão Qianfan foi `623bf5d20d446abdb36606aa4547cd0c18886fe5`. A execução Qianfan no teste é extensão retrospectiva: sua configuração existia na validação, mas sua inclusão foi decidida depois da primeira abertura do teste.

## 3.6 Política de roteamento

Seja \(z(x)\) o vetor de sinais observáveis sem gold: sucesso/status, presença de parse e total, quantidade de itens, campos vazios, consistência numérica quando calculável, comprimentos textuais, tempo de geração e dimensões da imagem. O classificador logístico produz um score interpretado como probabilidade de incorreção local. Os sinais OOD, log-probabilidades e representações internas não estavam disponíveis nesta versão.

O escore \(a(x)=f(z(x))\) foi calibrado exclusivamente no split oficial `validation`. Após escolher o ponto operacional, \(\tau\) foi congelado. A política implementada é:

\[
route(x)=
\begin{cases}
local, & gates(x)=pass \land a(x)<\tau\\
LLM, & gates(x)=pass \land a(x)\ge\tau \land egress(x)=allowed\\
human, & gates(x)=fail \lor egress(x)=denied
\end{cases}
\]

Não foram inventados pesos de \(f\), limite universal de risco ou limiar universal. O sweep de \(\tau\) registrou cobertura, risco seletivo, taxa de fallback, aceites falsos, escalonamentos desnecessários e custo. O threshold de implantação foi `0,2599818946831821`.

### 3.6.1 Experimento de referência e roteadores comparáveis

O experimento foi conduzido em duas camadas. Primeiro, o `oracle` foi obtido retrospectivamente a partir das saídas pareadas de S e L na calibração. Um documento recebeu rótulo de escalada somente quando L corrigiu uma saída incorreta de S. Esse procedimento mede o limite superior do roteamento, mas não pode ser usado como sistema de produção.

Segundo, foram avaliados dois alvos com regressão logística e probabilidades out-of-fold estratificadas em cinco partes: benefício do L e incorreção local. O aceitador de incorreção foi escolhido por satisfazer o gate provisório com a menor escalada observada, ainda que aceitasse somente 1/100 documento na calibração. O modelo final foi ajustado em toda a calibração e o threshold foi mapeado para preservar essa cobertura antes de abrir o teste.

### Matriz de recuperabilidade e rota

| Cenário | Gate | Rota esperada |
|---|---|---|
| documento normal, schema válido | passa | local se `a(x)<τ` |
| imagem degradada, mas recuperável | avaliação visual/OCR | re-OCR local ou L se permitido |
| template novo/OOD | OOD crítico | revisão humana ou protocolo aprovado |
| campo ausente no documento | aplicabilidade | não inventar; aceitar ausência se gold confirma |
| JSON inválido persistente | schema | revisão humana ou reprocessamento definido |
| possível prompt injection | segurança | não aceitar automaticamente |
| egress vedado | política | revisão humana/local, nunca L |

## 3.7 Métricas e denominadores

A métrica primária é qualidade de documento integral, definida pelo contrato congelado. Métricas secundárias incluem EM normalizado por campo, validade de schema, erro técnico, total falso quando o campo não é aplicável e análise por erro. Falhas, timeout, OOM e JSON inválido permanecem no denominador.

| Métrica | Denominador | Interpretação |
|---|---|---|
| `document_complete_rate` | todos os documentos | todos os campos aplicáveis corretos |
| `field_em` | documentos/campos aplicáveis | correspondência sob normalização congelada |
| `false_total_rate` | documentos com total não aplicável | invenção de total |
| `schema_valid_rate` | todas as tentativas | schema validado explicitamente |
| `coverage` | todos os documentos | proporção aceita localmente |
| `selective_risk` | documentos aceitos | erro entre aceites locais |
| `fallback_rate` | todos os documentos | enviados ao L, quando permitido |
| `no_external_transfer_rate` | todos os documentos | não enviados a provedor externo |
| `false_accept_rate` | aceites locais | aceites locais incorretos |
| `unnecessary_escalation_rate` | escalonamentos | escalonamentos que local resolveria |
| `human_review_rate` | todos os documentos | encaminhamento humano |

Para total no piloto, a métrica preliminar é EM de string com normalização de Unicode e espaços; total ausente tem `applicable=false`. Métrica numérica usa somente subconjunto inequivocamente parseável. Não se deve converter formatos ambíguos como `45,500`, `23.000`, `Rp 39.600`, `100,000.00` ou `118.000,00` sem regra explícita e evidência suficiente.

## 3.8 Estatística e decisão

As comparações finais foram pareadas por documento. Os intervalos foram obtidos por bootstrap pareado com 10.000 reamostragens dos 100 documentos. Os contrastes principais são Qianfan−Gemini e Qwen−Gemini; Qianfan×Qwen é apenas descritivo. Para o roteamento, foram reportados H-Qwen−L, H-Qwen−Qwen e o oracle Qwen/L. Não houve agrupamento por fornecedor/template porque essa hierarquia não foi reconstruída de forma confiável para o teste.

Não inferioridade ou equivalência não é alegada porque \(\Delta\), hipótese formal, tamanho amostral e poder não foram ratificados antes da abertura do `final_test`. A ausência de significância não provaria paridade; neste caso, os intervalos de Qianfan−Gemini e Qwen−Gemini permaneceram inteiramente abaixo de zero. O N=5 inicial continua apenas como piloto.

## 3.9 Medição de desempenho, custo e auditoria

Cada tentativa recebeu diretório próprio. Os artefatos registram hashes do manifesto e da amostra, dataset/split, modelo/adapter, prompt/schema/configuração, timestamps, geração, saída bruta, JSON parseado, métricas, status e erro. A chave de API permaneceu em variável de ambiente e não foi persistida nos artefatos auditados.

No braço local foram registrados CUDA, dispositivo, capability, posição de parâmetros e tensores e marcos de VRAM. O runner aborta diante de CPU/offload silencioso fora da configuração permitida. Parquet, decodificação de imagem, tokenização, I/O e serialização permaneceram em CPU/RAM.

As latências reportadas são tempos instrumentados de geração observados em execução sequencial. Não houve repetição contrabalanceada por documento nem medição completa de TTFT e energia; portanto, elas descrevem estes runs e não constituem benchmark geral de hardware ou provedor.

# 4. Desenvolvimento, piloto e teste final

## 4.1 Ambiente e preflight

O cenário piloto foi implementado localmente, com modelo `unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit` e snapshot fixado. O protocolo exigiu modo offline para os pesos e nenhuma chamada a OpenRouter, Ollama ou outro provedor externo durante a execução. O processamento declarado é inferência do modelo em GPU; pré e pós-processamento, I/O, Parquet, imagem e serialização em CPU/RAM.

Antes da inferência, o gate técnico verifica disponibilidade de CUDA, device, capability, memória, posição dos parâmetros/adapters/tensores e marcos de VRAM. B e C são carregados separadamente em sequência, em um documento de validação, com liberação de memória entre os braços. O objetivo é impedir que um resultado de CPU ou offload silencioso seja apresentado como inferência local em GPU.

## 4.2 Materialização CORD-v1 e elegibilidade

CORD-v1 é uma fonte pública de 1.000 documentos, com splits oficiais train/valid/test de 800/100/100 e licença CC BY 4.0. A materialização lê os Parquets e grava apenas derivados e runs; nunca altera o dado bruto. Seis Parquets, suas hashes e a licença/origem devem ser registrados no manifesto.

Auditoria de duplicidade identificou dois hashes conflitantes no treino, cada um aparecendo duas vezes com gold divergente. A política segura do piloto exclui as quatro linhas, sem escolher arbitrariamente qual gold prevalece. Assim, os splits oficiais permanecem 800/100/100; o treino elegível do piloto é 796, com validação e teste preservados. A decisão é um controle de integridade, não uma deduplicação do dataset original.

## 4.3 Contrato exploratório e amostra

A cobertura mapeada contém 2.585 itens; 13 sem `nm`, 248 sem `cnt` e 26 sem `price`; há subitens em 157 documentos e descontos em 42. O piloto limita o alvo a itens primários e total. Essa decisão permite medir um contrato disponível, mas não valida um schema integral de nota fiscal ou recibo comercial real.

A amostra foi congelada em cinco documentos de `validation`, ordenando `SHA256(seed + document_id)` com seed `20260816`, antes de previsões. A amostra é: `validation:50`, `validation:87`, `validation:84`, `validation:15` e `validation:49`. O teste final não foi usado para escolher prompt, normalização ou limiar. Cada previsão preserva resposta bruta, parse, normalização, status, erro, hashes e métricas por documento.

## 4.4 Execução B e C

Os braços B e C executam o mesmo fluxo multimodal: imagem → Qwen3-VL → JSON provisório de total e itens. O braço B utiliza a base; C utiliza o mesmo snapshot com o adapter legado. A comparação é descritiva porque N=5, a ordem B→C pode introduzir efeitos de aquecimento/cache e o adapter não possui evidência suficiente de treinamento OCR específico.

Os logs auditáveis preservam uma tentativa B histórica reconstruída que falhou por timeout de 10 segundos e a excluem das métricas bem-sucedidas. As execuções B/C N=5 ficam em diretórios de auditoria append-only. A ausência de sobregravação de tentativas anteriores não pode ser inferida retroativamente; as próximas coletas devem usar diretórios exclusivos e escrita exclusiva.

## 4.5 Resultados observados

### Qualidade

| Medida exploratória | B | C | Denominador |
|---|---:|---:|---:|
| execuções bem-sucedidas, saída parseada/contrato aceito | 5 | 5 | 5 |
| documento integralmente correto | 2 | 2 | 5 |
| total EM | 3 | 3 | 4 aplicáveis |
| falso total quando não aplicável | 1 | 1 | 1 |
| descrição de item correta | 6 | 6 | 8 aplicáveis |
| quantidade correta | 6 | 8 | 8 aplicáveis |
| valor de item correto | 7 | 7 | 8 aplicáveis |
| falha técnica | 0 | 0 | 5 |

Os documentos completos foram `validation:50` e `validation:87`; `validation:84`, `validation:15` e `validation:49` foram incompletos. A formulação “schema válido 5/5” não deve ser usada apenas com base nos seis JSONs, pois eles não possuem campo `schema_valid` explícito. A afirmação auditável é que as cinco execuções por braço tiveram status `success`, saída parseada e contrato aceito pelo runner.

### Latência de geração observada

| Documento | B (s) | C (s) |
|---|---:|---:|
| validation:50 | 15,450493 | 16,951704 |
| validation:87 | 6,523535 | 6,580327 |
| validation:84 | 14,398808 | 16,482258 |
| validation:15 | 9,471680 | 10,672786 |
| validation:49 | 9,930477 | 10,584141 |
| mediana | 9,930477 | 10,672786 |

O tempo de load observado foi 5,761947 s para B e 6,456439 s para C. Com cinco observações não se reporta p95 como resultado robusto. As latências não foram contrabalanceadas ou repetidas e não podem ser generalizadas como benchmark de Qwen3-VL, de GPU ou de produção.

### VRAM observada

| Braço | torch allocated | torch reserved | NVML used |
|---|---:|---:|---:|
| B | 5.020.981.760 bytes (4,676 GiB) | 5.150.605.312 bytes (4,797 GiB) | 9.118.416.896 bytes (8,492 GiB) |
| C | 5.273.278.976 bytes (4,911 GiB) | 5.651.824.640 bytes (5,264 GiB) | 9.153.019.904 bytes (8,524 GiB) |

Essas grandezas são medidas distintas e não devem ser somadas. O piloto não mediu energia, custo, transferência externa, throughput ou TCO.

## 4.6 Atlas de erros dos cinco documentos

`validation:50` e `validation:87` atingiram correção integral sob o contrato piloto. Em `validation:84`, a saída incluiu item adicional “PEARL” e apresentou comportamento de quantidade que exige análise de alinhamento de lista; o documento permanece incompleto. Em `validation:15`, a divergência inclui prefixo de moeda `Rp` em string, evidenciando que a normalização precisa distinguir comparação textual de equivalência numérica segura. Em `validation:49`, ambos os braços produziram falso total `81.400` quando total não era aplicável; esse caso demonstra por que total ausente precisa entrar no gold e no denominador de alucinação.

O atlas não permite afirmar acurácia de OCR, pois o fluxo é multimodal e a amostra é mínima. Ele serve para qualificar os próximos cenários: campo ausente, ambiguidade monetária, item adicional, valor com prefixo monetário e dificuldade de reconciliar estrutura de itens.

## 4.7 Teste final com Qianfan, Qwen, Gemini e H-Qwen

Após o piloto, o contrato foi mantido e Qwen e Gemini foram executados em 100 documentos do split oficial `test`, diferentes dos 100 documentos usados para calibrar H-Qwen. Qianfan foi acrescentado posteriormente com a configuração já usada na validação e sem ajuste ao teste. H-Qwen foi avaliado por replay pareado, reutilizando a resposta real de L quando decidiu escalar.

| Métrica | Qianfan local | Qwen DoRA local | Gemini externo | H-Qwen | Oracle Qwen/L |
|---|---:|---:|---:|---:|---:|
| documento integralmente correto | 42% | 32% | 53% | 53% | 57% |
| chamadas externas | 0 | 0 | 100 | 100 | 25 úteis |
| custo direto de API | US$ 0 | US$ 0 | US$ 0,086779875 | US$ 0,086779875 | US$ 0,0225105 contrafactual |
| retenção sem transferência externa | 100% | 100% | 0% | 0% | 75% contrafactual |
| mediana de geração | 4,12 s | 31,69 s | 4,71 s | 4,71 s no replay | — |

Os contrastes principais foram calculados separadamente. Qianfan−Gemini=`−0,11`, IC95% `[−0,20; −0,02]`, McNemar `p=0,0266`; Qwen−Gemini=`−0,21`, IC95% `[−0,31; −0,11]`, `p=0,000104`. Qianfan×Qwen permanece comparação descritiva, sem hipótese de superioridade. H-Qwen−Gemini=`0`, IC95% `[0; 0]`. O `oracle` Qwen/L não é implantável.

## 4.8 Gate exploratório do PaddleOCR-VL 1.6

O PaddleOCR-VL 1.6 também foi instalado em ambiente isolado e teve GPU confirmada na RTX 5060 Ti com `paddleocr 3.7.0`, `paddlepaddle-gpu 3.2.1`, `PP-DocLayoutV3` e `pipeline_version="v1.6"`. O pipeline oficial devolveu layout, tabelas e texto reconhecido, mas não o contrato instruído `total + items`. Um parser determinístico, proibido de completar valores ausentes, reproduziu a partir das cinco saídas brutas preservadas: total 3/4, descrição 4/8, quantidade 3/8, valor 7/8 e documento integral 1/5. Esse diagnóstico reutilizou inferências previamente salvas; não constitui uma nova execução N=5.

A tentativa ponta a ponta com o adaptador corrigido não concluiu o primeiro documento em 258 s. Nas saídas preservadas, as latências foram 2,92 s, 4,02 s, 3,72 s, 123,73 s e 239,79 s. Por isso, o candidato não avançou para N=100 e não integra o ranking principal. O achado não demonstra baixa qualidade do OCR: demonstra que `PaddleOCR-VL 1.6 + parser determinístico`, nesta configuração, ainda não satisfez simultaneamente contrato e gate operacional.

A inspeção do projeto oficial confirmou três rotas futuras distintas: (a) corrigir desempenho e repetir o sistema local PaddleOCR-VL + regras; (b) ajustar o PaddleOCR-VL 0,9B com dados CORD e avaliar como novo modelo; ou (c) testar PP-ChatOCRv4 com um LLM explicitamente identificado. A terceira opção é uma arquitetura composta e deve registrar pesos, endpoint, egress, custo e latência; não pode ser apresentada como desempenho isolado do modelo 0,9B.

# 5. Discussão

## 5.1 Matriz de alegação, evidência e limite

| Alegação possível | Evidência atual | Limite |
|---|---|---|
| viabilidade operacional local | Qianfan e Qwen: 100/100 execuções técnicas na RTX 5060 Ti | uma GPU, CORD-v1 e custo local sem TCO |
| qualidade no contrato total+itens | Qianfan=42%, Qwen=32%, Gemini=53% | contrato reduzido; não representa schema fiscal integral |
| roteamento seletivo Qwen | H-Qwen escalou 100/100 e repetiu L | sinal estrutural não generalizou; replay offline |
| custo/energia/egress | API L/H=US$ 0,086779875; modelos locais com egress zero | energia, hardware, revisão humana e TCO não monetizados |
| Qianfan×Gemini | diferença −11 p.p., IC95% `[−20; −2]` | especialização aproximou, mas paridade não sustentada |
| Qwen×Gemini | diferença −21 p.p., IC95% `[−31; −11]` | adaptação local permaneceu mais distante |
| generalização | Qianfan 47→42, Qwen 42→32 e Gemini 63→53 | não demonstrada fora de CORD-v1 |

## 5.2 Ameaças à validade interna

O piloto N=5 não suporta inferência; ele é apresentado somente como etapa de engenharia. O teste final N=100 estabiliza a comparação descritiva e permite intervalo bootstrap, mas margem de não inferioridade, poder e tamanho amostral não foram ratificados antes da execução. O resultado não deve ser convertido em estudo confirmatório de equivalência.

O braço Qwen foi escolhido após ablações exploratórias. O Qianfan já possuía configuração e resultado de validação antes do teste, mas sua inclusão no relatório final foi decidida depois da primeira abertura do `test`; por isso, é extensão retrospectiva e não braço originalmente pré-registrado. O `test` permaneceu fora do treino do adapter e da calibração de H-Qwen, mas `validation` e `test` pertencem à mesma fonte CORD-v1 e não garantem independência por fornecedor/template. Também há risco de exposição prévia de CORD no pré-treino dos modelos.

O gold é derivado das anotações publicadas do CORD e não foi duplamente anotado para o contrato deste trabalho. A validade externa é restrita: recibos CORD não estabelecem desempenho em documento brasileiro, OCR textual, KYC, logística ou saúde. O endpoint externo, preço e comportamento observados são datados; outra versão ou provedor pode produzir resultado diferente.

O threshold de qualidade e o risco seletivo foram critérios técnicos provisórios. H-Qwen foi avaliado por replay pareado das respostas reais de L, o que evita chamadas duplicadas e preserva comparabilidade, mas não mede overhead, retries nem latência ponta-a-ponta de uma implantação online seletiva. Como escalou todos os casos, esse limite não altera a qualidade observada, porém impede afirmar desempenho operacional online.

## 5.3 Utilidade documental e severidade de erro

Validade sintática significa que o JSON pode ser parseado ou atende a uma estrutura; validade semântica significa que os campos correspondem à evidência do documento. A decisão operacional depende da severidade. Um `total` falso em campo ausente pode ser mais perigoso do que uma pequena diferença de formatação; uma descrição de item errada pode ser tolerável em um fluxo de indexação e inaceitável em conciliação financeira.

Uma implantação deve atribuir severidade por campo, documentar custo de revisão e definir quais tipos de erro impedem aceite automático. Isso evita que uma métrica agregada esconda falhas graves em campos de alto impacto.

## 5.4 Transferibilidade prática

Para recibos brasileiros, a transferência exige gold em português, tratamento de moeda e regras fiscais que não estão no CORD. Para KYC, a restrição principal é PII, fraude e risco de decisão; para logística, são templates, códigos e exceções operacionais; para compliance, regras específicas e rastreabilidade. Em todos os casos, um schema fixo e layouts repetitivos podem reduzir complexidade, mas novos templates e documentos degradados devem integrar cenários OOD.

Na saúde, um sistema semelhante poderia apoiar pré-preenchimento administrativo de campos de laudos, pedidos ou prontuários, sempre com revisão humana e validação própria. Isso não autoriza diagnóstico ou análise clínica autônoma. Dados clínicos elevam o risco de privacidade, segurança, interpretação e enquadramento regulatório.

## 5.5 Custo, TCO e LGPD como perguntas empíricas

Já existe base para uma análise limitada de custo de API na validação exploratória N=100, mas ainda não para TCO. O braço `google/gemini-3.7-flash` consumiu 144.008 tokens de entrada e 17.123 de saída, com custo estimado de US$ 0,086108625, ou US$ 0,00086108625 por documento. O valor foi calculado a partir do uso registrado e do snapshot de preço da execução; não é fatura e não inclui computação local, amortização, energia, armazenamento, retries, revisão humana nem manutenção.

| Cenário sobre a validação N=100 | Qualidade integral | Documentos enviados a L | `no_external_transfer_rate` | Custo de API |
|---|---:|---:|---:|---:|
| Qianfan local especializado | 47/100 (47%) | 0/100 | 100% | US$ 0 |
| Qwen DoRA local | 42/100 (42%) | 0/100 | 100% | US$ 0 |
| `always-L` — Gemini 3.7 | 63/100 (63%) | 100/100 | 0% | US$ 0,086108625 |
| `oracle(Qwen,L)` retrospectivo | 69/100 (69%) | 27/100 | 73% | US$ 0,0243915 |
| H-Qwen — calibração out-of-fold | 63/100 (63%) | 99/100 | 1% | US$ 0,08526 |

O `oracle` da calibração combina S e L consultando retrospectivamente o gold: escala somente os 27 documentos em que L acerta e S erra. Ele representa um teto analítico, não uma política executável. O resultado evidencia complementaridade e mostra um cenário contrafactual de redução de 71,7% do custo de API na calibração. O roteador real, porém, reteve somente 1% localmente nesse conjunto.

No `final_test` independente, a distribuição mudou e os resultados foram inferiores aos da validação. A tabela seguinte é a evidência principal para a conclusão.

| Cenário no `final_test` N=100 | Qualidade integral | Documentos enviados a L | `no_external_transfer_rate` | Custo de API |
|---|---:|---:|---:|---:|
| Qianfan local especializado | 42/100 (42%) | 0/100 | 100% | US$ 0 |
| Qwen DoRA local | 32/100 (32%) | 0/100 | 100% | US$ 0 |
| `always-L` — Gemini 3.7 | 53/100 (53%) | 100/100 | 0% | US$ 0,086779875 |
| H-Qwen — replay do roteador congelado | 53/100 (53%) | 100/100 | 0% | US$ 0,086779875 |
| `oracle(Qwen,L)` retrospectivo | 57/100 (57%) | 25/100 | 75% | US$ 0,0225105 |

H-Qwen foi avaliado por replay pareado das respostas reais de L e não como execução online N=100. O roteador tomou decisões sem gold, mas escalou todos os casos; portanto, tornou-se `always-L` e não produziu economia. O oracle Qwen/L final reduziria o custo de API em aproximadamente 74,1%, mas depende do gold e não constitui política implantável. Qianfan não recebeu o roteador Qwen; uma política própria exigiria nova calibração.

![Qualidade integral de S, L, H e oracle no teste final](teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/figures/final_quality_comparison.png)

**Figura — Qualidade das políticas Qwen/L originalmente congeladas.** Fonte: elaboração própria a partir dos artefatos do `final_test` CORD-v1, N=100. O Qianfan é reportado na tabela anterior por ter sido incluído como extensão posterior.

Uma projeção linear a partir do `final_test`, mantida apenas como cenário e assumindo a mesma distribuição documental, o mesmo padrão de tokens e o mesmo preço, levaria `always-L` — e H-Qwen observado — a aproximadamente US$ 8,68 para 10 mil documentos e US$ 867,80 para 1 milhão. O padrão contrafactual do oracle Qwen/L corresponderia a US$ 2,25 e US$ 225,11. Qianfan e Qwen têm custo de API zero, mas não custo total zero. Essas projeções não são TCO nem promessa de economia.

Uma extensão de TCO deverá separar custo marginal computacional por cenário: estação local, GPU elástica alugada e centro de pesquisa/ambiente interno. A análise de sensibilidade deverá variar volume, amortização, preço de GPU, câmbio, taxa de fallback, retries, taxa de revisão e custo humano.

A mesma cautela vale para LGPD. Qianfan e Qwen processaram localmente sem transferência externa observada, mas isso não prova conformidade da arquitetura inteira. Para o experimento, o egress de L foi limitado a imagens públicas do CORD-v1 e registrado por rota. Em cenário institucional, política, base legal, retenção, transferência internacional, contratos e revisão de segurança precisam ser avaliados antes de enviar qualquer documento ao provedor.

## 5.6 Evidência externa e posicionamento

| Fonte | Tarefa / evidência | Utilidade | Limite de transferência |
|---|---|---|---|
| Pecher et al. (2025) | classificação textual; revisado por pares | especialização e tamanho de dados | não é imagem→JSON |
| Lepagnol et al. (2024) | classificação textual; revisado por pares | escala de modelos | não é KIE documental |
| RouteLLM (2025) | roteamento aprendido; revisado por pares | trade-off qualidade/custo | não fornece `τ` universal |
| FrugalGPT (2024) | cascatas; revisado por pares | custo/qualidade de cascata | não valida CORD local |
| Learning to defer (2020; 2022) | decisão conjunta modelo/especialista; revisado por pares | modelar complementaridade e custo de deferência | originalmente classificação e especialista humano |
| AutoMix (2024) | autoverificação e metaverificação; revisado por pares | verificar resposta antes de escalar | contexto textual, não KIE visual |
| Entropia semântica (2024) | incerteza sobre significado; revisado por pares | auto-consistência por campo | custo de amostragem e erros sistemáticos |
| Groundedness em DocVQA (2025) | ancoragem semântica e espacial; revisado por pares | verificar suporte visual do valor | métrica ainda não implementada no CORD |
| PaddleOCR-VL 1.6 / PP-ChatOCRv4 | preprint e documentação de fornecedor | parsing local e possível cadeia KIE | benchmark OmniDocBench e cadeia com LLM não são comparáveis ao braço S isolado |
| Qwen/Qianfan/Gemma/Phi | model cards e relatórios | contexto de capacidades | fornecedor/preprint; benchmarks heterogêneos |
| Artificial Analysis | benchmark externo datado | contexto de preço/velocidade | não é TCO nem custo por recibo |

## 5.7 Da demonstração de modelo à avaliação de arquitetura

Uma comparação isolada entre o SLM e o LLM responde apenas se os modelos produziram saídas diferentes sob um contrato específico. Ela não responde quando a chamada ao LLM é necessária nem se a escalada seletiva reduz custo sem aumentar risco. Por isso, a contribuição arquitetural pretendida exige que os resultados sejam apresentados em três camadas: (a) capacidade do braço local; (b) caracterização dos erros e do limite de recuperabilidade; e (c) desempenho do roteador em relação aos baselines e ao teto `oracle`.

As três camadas foram materializadas com duas estratégias locais e H-Qwen. Qianfan caracteriza o valor de escolher um modelo especializado; Qwen caracteriza o valor de adaptar um modelo geral; os dois são comparados separadamente ao Gemini. O roteador congelado foi avaliado somente para Qwen e não confirmou utilidade econômica: todos os documentos foram escalados.

Mesmo um resultado negativo do roteador é informativo. Se os sinais de incerteza do SLM não conseguirem prever adequadamente quando o LLM agrega qualidade, essa limitação deve ser reportada como achado sobre a inadequação do sinal ou do domínio, e não ocultada por um threshold escolhido retrospectivamente. A contribuição pode ser uma política eficaz ou uma caracterização rigorosa de quando a política não é confiável.

A calibração exploratória N=100 materializou essa limitação. Um classificador do benefício de L só satisfez o risco seletivo provisório de 10% escalando todos os documentos. Um aceitador treinado para identificar incorreção local, com regressão logística e probabilidades out-of-fold em cinco partes, conseguiu aceitar localmente apenas 1% da amostra sob o mesmo gate; a qualidade híbrida permaneceu em 63%, com custo estimado de US$ 0,08526, redução de aproximadamente 0,99% frente a `always-L`. Features estruturais como validade do JSON e presença de total eram quase constantes e não distinguiam correção semântica de plausibilidade formal. Esse achado desloca possíveis melhorias futuras para sinais de incerteza mais informativos, como log-probabilidades, auto-consistência, representações internas ou um verificador especializado, sempre calibrados fora do teste.

No `final_test`, H-Qwen escalou 100/100 documentos e repetiu 53% de qualidade e o custo de L. Qwen alcançou 32%; sua diferença para Gemini foi −21 p.p., IC95% `[−31; −11]`. Qianfan alcançou 42%; sua diferença para Gemini caiu para −11 p.p., IC95% `[−20; −2]`. Assim, especialização arquitetural aproximou mais o braço local do que a adaptação observada, mas nenhum contraste sustentou paridade. O roteador simples continuou incapaz de explorar a complementaridade Qwen/L.

O próximo roteador deve aprender diretamente os quatro resultados pareados, em vez de somente incorreção local. Para Qianfan/L, o teste contém 37 acertos conjuntos, cinco exclusivos de Qianfan, 16 exclusivos de L e 42 erros conjuntos; o `oracle` é 58%, apenas cinco pontos acima de `always-L`. Para Qwen/L, há 28 acertos conjuntos, quatro exclusivos de Qwen, 25 exclusivos de L e 43 erros conjuntos; o `oracle` é 57%, quatro pontos acima de `always-L`. Portanto, o espaço de complementaridade existe, mas o objetivo realista é reduzir chamadas externas mantendo qualidade próxima a L, e não prometer grande ganho de acurácia sobre L.

Uma replicação deve treinar, fora do teste, um estimador das quatro classes ou do ganho assinado \(\Delta(x)\). A primeira ablação acrescentará qualidade da imagem, aderência dos valores ao OCR e log-probabilidades por campo às características estruturais. A segunda acrescentará três gerações somente nos casos ambíguos, medindo consistência por campo. Uma sonda de estados internos permanece opção posterior. Regressão logística multinomial será o baseline; CatBoost ou LightGBM será candidato tabular, com calibração separada. A avaliação incluirá precisão e recall das escaladas úteis, escaladas regressivas, fração do ganho do oracle capturada, curva risco×cobertura e qualidade×custo.

![Risco seletivo por cobertura local na calibração](teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/figures/calibration_risk_coverage.png)

**Figura — Risco seletivo por cobertura local.** Fonte: elaboração própria a partir da calibração CORD-v1 `validation`, N=100.

![Qualidade híbrida por custo de API na calibração](teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-final-report/figures/calibration_quality_cost.png)

**Figura — Qualidade integral por custo de API.** Fonte: elaboração própria a partir da calibração CORD-v1 `validation`, N=100.

## 5.8 Atlas final de erros

A matriz pareada separa quatro situações: 28 documentos corretos nos dois braços, quatro corretos somente em S, 25 corretos somente em L e 43 incorretos em ambos. Os 25 casos exclusivos de L representam escaladas úteis; os quatro exclusivos de S representam escaladas regressivas; e os 43 erros conjuntos exigiriam retry, verificador, outro modelo ou revisão humana. O `oracle` de 57% mostra que o ganho máximo da seleção perfeita sobre `always-L` seria de apenas quatro pontos percentuais.

O maior déficit de S ocorreu em `description` (67,3% contra 84,1%) e `amount` (81,7% contra 92,7%). Em `qty`, a distância foi pequena (88,6% contra 89,5%). Esse perfil confirma que validade de JSON e presença de campos não bastam: o problema dominante é correção semântica das linhas e dos valores. L também falhou tecnicamente em dois documentos por string JSON não terminada; os dois casos permaneceram no denominador e o normalizador não completou dados.

H não produziu falsos aceites porque não aceitou nenhum documento localmente. Essa segurança aparente tem custo total: cobertura local, retenção no perímetro e economia foram zero. O atlas completo, com IDs de exemplos e implicações para o próximo experimento, foi preservado em `docs/results/2026-08-23-final-error-atlas.md`.

## 5.9 Implicações para governos e instituições

Os resultados sustentam três cenários arquiteturais que devem ser escolhidos conforme sensibilidade, qualidade mínima e capacidade institucional, e não por preferência abstrata entre local e nuvem.

| Cenário | Quando é plausível | Benefício principal | Risco/condição dominante |
|---|---|---|---|
| Local-first | documentos sensíveis, esquema estreito, operação desconectada ou egress vedado | controle do fluxo e continuidade local | qualidade de S, manutenção e revisão das exceções |
| Híbrido seletivo | egress permitido apenas quando há ganho esperado e sinais confiáveis | combinar cobertura local com capacidade de L | calibrar o roteador, auditar falso aceite e transferência |
| Cloud-first | baixa restrição de egress e prioridade máxima de qualidade/elasticidade | maior qualidade observada e menor operação local | dependência de provedor, retenção, custo e transferência internacional |

Para governos e instituições, a contribuição prática não é recomendar indiscriminadamente o modelo local. É oferecer uma forma de quantificar autonomia: qual fração permanece na infraestrutura institucional, qual qualidade é preservada, quais documentos precisam sair, quanto custa a exceção e quando o sistema deve recorrer a uma pessoa. A decisão final continua dependente de avaliação jurídica, segurança, arquitetura, contratação, capacidade operacional e custo de erro do serviço público ou processo institucional.

# 6. Protocolo para replicação confirmatória futura

## 6.1 Gate 0: decisões humanas obrigatórias para uma replicação

Uma futura replicação confirmatória não deve começar antes de registrar decisão, responsável, evidência e data para:

1. modalidade do braço L — imagem, texto OCR ou ambas; a decisão define comparabilidade;
2. modelo L, slug/versionamento, data, região, fornecedor e política de retry;
3. métrica primária, margem \(\Delta\), desenho de não inferioridade/equivalência, poder e tamanho amostral;
4. população-alvo, definição de fornecedor/template e cenários difíceis/OOD;
5. política LGPD/egress, transferência internacional, retenção e revisão humana;
6. orçamento de GPU, API, anotação, energia e tempo;
7. manutenção do braço S congelado ou treinamento de um novo candidato local;
8. contrato integral, regra de moeda, schemas e normalização;
9. procedimento para lançar e congelar `final_test`.

## 6.2 Protocolo de dados e gold

1. Registrar licenças, origem, autorização, PII e hashes antes de processar dados.
2. Materializar manifestos com locators exatos e hash chain.
3. Detectar duplicatas por hash e agrupar fornecedores/templates.
4. Separar `train`, `model_val`, `router_calibration`, `pilot` e `final_test` por grupo.
5. Anotar com dois revisores cegos; medir concordância; adjudicar e versionar.
6. Congelar gold e normalizador antes de abrir `final_test`.
7. Executar auditoria de leakage e de cobertura por cenário.

**Aceite:** cada documento do teste final possui proveniência, licença, hash, grupo, gold congelado e nenhuma sobreposição de hash/grupo proibida com desenvolvimento. **Falha:** qualquer dado sem licença, duplicidade não resolvida, split contaminado ou gold sem adjudicação impede a abertura do teste final.

### 6.2.1 Validação externa executada: Qianfan-OCR versus Gemini 3.7 Flash

Como extensão independente, executou-se uma comparação entre `baidu/Qianfan-OCR` local e `google/gemini-3.7-flash` no `InvoicesReceiptsPT` (Francisco-Cruz, 2026). Foram usados os mesmos 1.003 documentos, na mesma ordem, com IDs compostos e hashes preservados. O corpus contém documentos portugueses e não possui o contrato `total + items/menu` do CORD-v1. O experimento mede, portanto, transferência externa nos campos comuns `company`, `date` e `total`; não repete nem substitui o teste CORD-v1 e não sustenta generalização para documentos brasileiros.

O contrato e o normalizador foram congelados antes da execução integral. O parser aceitou somente JSON direto ou JSON em cerca Markdown, sem reparar, completar ou inferir valores. `total` foi normalizado como decimal; `date`, convertida para ISO somente em formatos determinísticos; e `company`, comparada por igualdade após normalização, com F1 de tokens como medida secundária. O manifesto contém 61 registros sem empresa, 12 sem data e um sem total. Uma data anotada como `2020-11-1810` foi registrada separadamente como gold não normalizável, sem correção inferida.

O Qianfan foi executado em BF16, em `cuda:0`, numa NVIDIA GeForce RTX 5060 Ti. O braço externo retornou exatamente o identificador `google/gemini-3.7-flash` via OpenRouter. Os dois arquivos finais possuem `run_status=complete`, 1.003 IDs únicos e a mesma ordem. A chave da API não foi persistida. Os 1.003 documentos constituem somente avaliação externa; nenhum deles treinou ou calibrou roteador.

| Métrica | Qianfan-OCR local | Gemini 3.7 Flash | Diferença local − externo |
|---|---:|---:|---:|
| documento completo | 417/1.003 (41,58%) | 696/1.003 (69,39%) | −27,82 p.p. |
| empresa — exata | 388/942 (41,19%) | 668/942 (70,91%) | −29,72 p.p. |
| empresa — F1 médio de tokens | 63,07% | 86,06% | −22,99 p.p. |
| data | 955/990 (96,46%) | 964/990 (97,37%) | −0,91 p.p. |
| total | 958/1.002 (95,61%) | 981/1.002 (97,90%) | −2,30 p.p. |
| falha de formato/execução | 0/1.003 | 4/1.003 (0,40%) | — |
| latência mediana | 2,96 s | 4,76 s | local 37,78% menor |
| latência p95 | 3,49 s | 6,63 s | local 47,40% menor |
| custo de API observado | US$ 0 | US$ 0,78443925 | — |
| imagens transferidas externamente | 0/1.003 | 1.003/1.003 | — |

A diferença pareada no desfecho de documento completo foi −0,2782, com IC95% bootstrap `[−0,3091; −0,2473]`. O teste exato de McNemar resultou em `p = 1,2038 × 10⁻⁶²`. A matriz pareada registrou 393 documentos corretos em ambos, 24 corretos somente no Qianfan, 303 somente no Gemini e 283 incorretos em ambos. Assim, o resultado indica vantagem estatisticamente detectável do Gemini neste corpus e contrato. A taxa documental do Qianfan correspondeu a 59,91% da taxa do Gemini; não há evidência de paridade ou não inferioridade.

A diferença concentrou-se em `company`. Para `date` e `total`, o modelo local ficou respectivamente 0,91 e 2,30 pontos percentuais abaixo do externo. A métrica exata de empresa penaliza abreviações e expansões; o F1 de tokens reduz esse efeito, mas também permaneceu inferior no Qianfan. Nos campos sem anotação, o Qianfan produziu valor em 60/61 empresas, 9/12 datas e 1/1 total; o Gemini, em 43/61, 4/12 e 0/1. Esses eventos são reportados como `predicted_when_gold_unannotated`, não como alucinação confirmada, pois ausência de anotação não prova ausência visual.

O Gemini consumiu 1.293.618 tokens de entrada, 159.644 tokens de saída e US$ 0,78443925, aproximadamente US$ 0,000782 por documento. O valor ficou 9,88% abaixo da projeção preliminar de US$ 0,8704. O Qianfan não gerou custo de API e manteve as imagens no perímetro local, mas energia, depreciação, manutenção e TCO da GPU não foram medidos; portanto, custo de API zero não significa custo operacional zero. A latência observada compara inferência local com chamada externa sujeita à rede e não deve ser universalizada para outras infraestruturas.

A união oracular dos acertos chegaria a 720/1.003 (71,78%), apenas 2,39 pontos percentuais acima de `always-Gemini`. Os 24 acertos exclusivos do Qianfan demonstram complementaridade real, porém pequena diante dos 303 acertos exclusivos do Gemini. Isso limita o ganho máximo de qualidade de um roteador Qianfan–Gemini neste conjunto e exige um classificador seletivo capaz de identificar esses casos fora do teste. Como nenhum roteador foi treinado ou calibrado nesta validação, o resultado não constitui evidência de desempenho híbrido.

Os artefatos canônicos são o manifesto SHA-256 `1fdef64efa4c6bbf5c15a34df57371921010827d3e91466957cb3223f8fd6174`, o resultado Qianfan `1791d6f01278e1032a9471852dc098c8ab715ba92b3bb0a5fc751a089ca14f38`, o resultado Gemini `d146013f92e6e5eb88917e42c60216415d2b5a9f66fa94c6af5ed7493b633ab5` e a comparação `09b08ec692f7cbc5d8033c1bd72fc1200bd17877ca20daaed92d98b3f9ab2190`. Permanecem como limitações a ausência de nova adjudicação humana dupla, margem de não inferioridade pré-registrada e análise de poder específica, além da diferença de país e contrato em relação ao CORD-v1.

## 6.3 Melhoria opcional do braço local

Um novo candidato local será treinado apenas se o Gate 0 aprovar dados permitidos, públicos, sintéticos ou anonimizados e se o protocolo registrar exposição. Em infraestrutura elástica, pode-se alugar GPU temporária, preservando adapter, configuração, logs, métricas e hashes. Essa prática não elimina obrigações sobre dados enviados.

O treinamento deve registrar versão da base, dataset e split, comandos, seeds, hiperparâmetros, passos, hardware, driver, CUDA, VRAM, energia medida/estimada, tempo de parede, checkpoint e avaliação. O conjunto `model_val` escolhe checkpoint; novos conjuntos de calibração e teste permanecem intocados. **Aceite:** reprodutibilidade de ambiente e avaliação de validação documentadas. **Falha:** telemetria ausente ou leakage impede atribuir ganho ao novo ajuste.

## 6.4 Execução de S/L/H na replicação

S, L e H precisam ser executados sobre um novo `final_test` e em diretórios isolados por tentativa. A tabela de configuração deve congelar prompt, processor, schema, normalizador, quantização/dtype, backend de atenção, parâmetros de geração, warm-up, retries, reparos e política de timeout. Se algum parâmetro diferir por necessidade técnica, a diferença deve ser declarada e analisada como limitação.

Os baselines de cada futura política são `always-local-candidate`, `always-L`, `random_same_budget` com seeds divulgadas e `oracle` somente como teto. O híbrido é comparado a esses baselines sob o mesmo orçamento/política. **Aceite:** todos os braços têm outputs, falhas e custos auditáveis. **Falha:** erro ocultado, retry assimétrico ou modalidade confundida invalida comparabilidade.

## 6.5 Calibração do roteador

No `router_calibration`, construir \(z(x)\), aplicar gates e avaliar candidatos de \(f\) e \(\tau\). Selecionar ponto operacional por objetivo primário H2, pisos de qualidade/risco e política de egress. Congelar artefatos de calibração: dados, score, parâmetros, limiar, curvas, seeds e justificativa. Somente depois abrir o `final_test`.

**Aceite:** `τ` e regras são definidos antes do teste final, com comparação contra random, always-local e always-L. **Falha:** escolha de threshold olhando resultados do `final_test` transforma a avaliação em exploratória e proíbe alegação confirmatória de D.

## 6.6 Medição e análise estatística

Em cada run, medir load, TTFT, geração, ponta-a-ponta, p50/p95 quando N suficiente, throughput, VRAM, energia, custo e egress. Usar repetições, aquecimento e contrabalanceamento para eliminar viés de ordem. Reportar falhas no denominador. Aplicar bootstrap pareado agrupado, intervalos bilaterais, análise de sensibilidade e correção de multiplicidade.

**Aceite de proximidade:** S versus L cumpre contraste pré-registrado, margem e IC no novo `final_test` com poder adequado. **Aceite de roteamento:** H atinge o objetivo primário sob piso de qualidade/risco e política de egress. **Falha:** resultado negativo ou inconclusivo é reportado como tal; não é convertido em equivalência por ausência de significância.

## 6.7 Produtos analíticos da versão final

Uma replicação ampliada deverá acrescentar figuras e tabelas que mostrem o comportamento do sistema além dos produtos já gerados. Os produtos desejáveis são:

1. arquitetura completa dos braços S/L/H e dos gates de decisão;
2. fluxo de preparação, agrupamento, congelamento e abertura dos conjuntos;
3. composição da incerteza estruturada e fluxo de calibração do roteador;
4. curva de risco seletivo por cobertura local;
5. curva de qualidade por fração de chamadas ao LLM;
6. relação entre taxa de fallback e qualidade;
7. latência e VRAM por braço;
8. custo por documento correto sob cenários de volume e preço;
9. matriz pareada de acerto/erro do SLM contra acerto/erro do LLM;
10. comparação entre `oracle`, `random_same_budget`, classificador clássico e roteador de incerteza.

As curvas de qualidade, cobertura e custo permitem verificar quanto do ganho do LLM é recuperado ao escalar somente uma fração dos documentos. As figuras desta versão usam artefatos observados; qualquer cenário adicional deve ser identificado como projeção, não resultado.

## 6.8 Cronograma e caminho crítico

| Fase | Dependência | Produto | Duração indicativa |
|---|---|---|---|
| decisões Gate 0 | orientador/usuário | protocolo pré-registrado | 1–2 semanas |
| dados e gold | permissões e anotadores | manifestos e gold congelado | 2–6 semanas |
| melhoria opcional de S | gold/split | modelo local e telemetria | 1–2 semanas |
| calibração de H | S/L em calibração | `τ` congelado | 1 semana |
| final_test | gates anteriores | resultados pareados | 1 semana |
| análise e redação | resultados completos | capítulos experimentais finais | 1–2 semanas |

Uma rota mínima de replicação confirmatória é restringir-se a recibos e um contrato de campos explicitamente escolhido, com L comparável, gold duplo e H calibrado. Uma rota completa/publicável inclui múltiplos fornecedores/templates, OOD, análise de custo/energia/egress, revisão humana e replicação em cenário adicional. As durações dependem de acesso a dados, decisão de L e orçamento; não são promessa de prazo.

# 7. Conclusão

Esta monografia propõe um modo disciplinado de estudar economia de inferência em extração estruturada: medir uma tarefa concreta, definir o custo do erro, manter proveniência e gold, separar desenvolvimento de teste, e aceitar que alguns documentos devem ser encaminhados a outro modelo ou a pessoa revisora. A tese não é que um modelo pequeno substitui universalmente um LLM. É que, em contexto documental delimitado e com schema estável, essa possibilidade merece teste comparável e auditável.

O teste final reuniu duas estratégias locais e a referência externa. Qianfan-OCR especializado alcançou 42% de documentos integralmente corretos, contra 53% do Gemini; a diferença foi −11 pontos percentuais, IC95% `[−20; −2]`, com cinco acertos exclusivos de Qianfan e 16 exclusivos de Gemini. Qwen DoRA alcançou 32%; a diferença para Gemini foi −21 pontos, IC95% `[−31; −11]`, com quatro acertos exclusivos de Qwen e 25 de Gemini. Os resultados não sustentam paridade, mas mostram que a escolha de um modelo documental especializado reduziu aproximadamente pela metade a distância pontual observada frente ao modelo geral adaptado.

O roteador H-Qwen respondeu negativamente à segunda parte da pergunta. Na calibração, reteve apenas 1% dos documentos; no teste, escalou 100/100 e repetiu qualidade, custo e transferência de `always-L`: 53%, US$ 0,086779875 e `no_external_transfer_rate=0%`. Esse artefato não pode ser transferido ao Qianfan sem nova calibração.

Há uma implicação institucional objetiva. Os dois braços locais mantiveram 100% dos documentos no perímetro e não geraram custo de API. Qianfan combinou 42% de qualidade integral com mediana de 4,12 s, enquanto Qwen obteve 32% e 31,69 s; Gemini atingiu 53% e 4,71 s, porém transferiu 100% dos documentos. Portanto, um modelo especializado pode melhorar simultaneamente qualidade e latência local, mas soberania continua sendo uma troca entre capacidade, controle, custo e responsabilidade operacional.

A validação externa em 1.003 documentos portugueses reforçou e delimitou essa conclusão. No contrato reduzido de empresa, data e total, Qianfan obteve 41,58% de documentos completos contra 69,39% do Gemini, diferença de −27,82 pontos percentuais, IC95% `[−30,91; −24,73]`. O local permaneceu próximo nos campos data (96,46% versus 97,37%) e total (95,61% versus 97,90%), mas a extração exata de empresa ampliou a diferença documental. Em contrapartida, apresentou mediana de 2,96 s, egress zero e nenhum custo de API, enquanto o Gemini registrou 4,76 s, transferiu as 1.003 imagens e custou US$ 0,78443925. Essa extensão não demonstra paridade, mas evidencia que a distância entre SLM e LLM depende fortemente do campo e que soberania e eficiência local podem coexistir com necessidade de escalada seletiva.

O trabalho permite concluir que modelos locais executam a tarefa e preservam egress zero, mas nenhum substituiu o Gemini neste contrato. A especialização nativa do Qianfan foi mais promissora que a adaptação DoRA observada, sem autorizar alegação causal ou superioridade direta entre os locais. O próximo experimento de roteamento deve escolher explicitamente o braço local, obter sinais mais informativos e usar um novo teste. TCO completo, energia, não inferioridade formal e transferência para documentos brasileiros permanecem fora das alegações atuais.

# Referências

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. *ABNT NBR 10520:2023: Informação e documentação — Citações em documentos — Apresentação*. 2. ed. Rio de Janeiro: ABNT, 2023.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. *ABNT NBR 14724:2024: Informação e documentação — Trabalhos acadêmicos — Apresentação*. 4. ed. Rio de Janeiro: ABNT, 2024. Versão corrigida publicada em 1 abr. 2025.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. *ABNT NBR 6023:2025: Informação e documentação — Referências — Elaboração*. 3. ed. Rio de Janeiro: ABNT, 2025.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. *ABNT NBR 6024:2012: Informação e documentação — Numeração progressiva das seções de um documento — Apresentação*. 2. ed. Rio de Janeiro: ABNT, 2012.

ARTIFICIAL ANALYSIS. *Artificial Analysis Intelligence Index: Cost per Task*. 2026. Disponível em: <https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v4-1/>. Acesso em: 12 ago. 2026.

AUTORIDADE NACIONAL DE PROTEÇÃO DE DADOS. *Resolução CD/ANPD nº 19, de 23 de agosto de 2024: Regulamento de Transferência Internacional de Dados*. 2024. Disponível em: <https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd/resolucao-cd-anpd-no-19-de-23-de-agosto-de-2024>. Acesso em: 12 ago. 2026.

BRASIL. Ministério da Ciência, Tecnologia e Inovação. *Plano Brasileiro de Inteligência Artificial 2024–2028: IA para o bem de todos*. Brasília, DF: MCTI, 2024. Disponível em: <https://www.gov.br/mcti/pt-br/acompanhe-o-mcti/transformacaodigital/plano-brasileiro-de-inteligencia-artificial>. Acesso em: 23 ago. 2026.

AGGARWAL, Pranjal et al. AutoMix: Automatically Mixing Language Models. In: *Advances in Neural Information Processing Systems*, v. 37, 2024. DOI: <https://doi.org/10.52202/079017-4164>. Disponível em: <https://proceedings.neurips.cc/paper_files/paper/2024/hash/ecda225cb187b40ea8edc1f46b03ffda-Abstract-Conference.html>. Acesso em: 23 ago. 2026.

CHARUSAIE, Mohammad-Amin; MOZANNAR, Hussein; SONTAG, David; SAMADI, Samira. Sample Efficient Learning of Predictors that Complement Humans. In: *Proceedings of the 39th International Conference on Machine Learning*. PMLR, v. 162, p. 2972–3005, 2022. Disponível em: <https://proceedings.mlr.press/v162/charusaie22a.html>. Acesso em: 23 ago. 2026.

CHEN, Lingjiao; ZAHARIA, Matei; ZOU, James. FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance. *Transactions on Machine Learning Research*, 2024. Disponível em: <https://openreview.net/forum?id=cSimKw5p6R>. Acesso em: 12 ago. 2026.

COLE, Jeremy et al. Selectively Answering Ambiguous Questions. In: *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing*, p. 530–543, 2023. DOI: <https://doi.org/10.18653/v1/2023.emnlp-main.35>. Disponível em: <https://aclanthology.org/2023.emnlp-main.35/>. Acesso em: 23 ago. 2026.

DONG, Daxiang et al. *Qianfan-OCR: A Unified End-to-End Model for Document Intelligence*. arXiv:2603.13398, 2026. Disponível em: <https://arxiv.org/abs/2603.13398>. Acesso em: 23 ago. 2026. [Preprint e model card do fornecedor].

FRANCISCO-CRUZ. *InvoicesReceiptsPT* [conjunto de dados]. Hugging Face, revisão `a3f7a8ad4b8cfd37495293153f14e22d072327ea`, 2026. Disponível em: <https://huggingface.co/datasets/Francisco-Cruz/InvoicesReceiptsPT>. Acesso em: 23 ago. 2026. [Corpus português de faturas e recibos; licença Apache-2.0 conforme manifesto local].

DETTMERS, Tim et al. QLoRA: Efficient Finetuning of Quantized LLMs. In: *Advances in Neural Information Processing Systems*, 2023. p. 10088–10115. DOI: <https://doi.org/10.52202/075280-0441>. Disponível em: <https://proceedings.neurips.cc/paper_files/paper/2023/hash/1feb87871436031bdc0f2beaa62a049b-Abstract-Conference.html>. Acesso em: 12 ago. 2026.

FARQUHAR, Sebastian; KOSSEN, Jannik; KUHN, Lorenz; GAL, Yarin. Detecting Hallucinations in Large Language Models Using Semantic Entropy. *Nature*, v. 630, p. 625–630, 2024. DOI: <https://doi.org/10.1038/s41586-024-07421-0>. Disponível em: <https://www.nature.com/articles/s41586-024-07421-0>. Acesso em: 23 ago. 2026.

GEIFMAN, Yonatan; EL-YANIV, Ran. Selective Classification for Deep Neural Networks. In: *Advances in Neural Information Processing Systems*, 2017. Disponível em: <https://arxiv.org/abs/1705.08500>. Acesso em: 12 ago. 2026.

GUO, Chuan et al. On Calibration of Modern Neural Networks. In: *Proceedings of the 34th International Conference on Machine Learning*. PMLR, v. 70, p. 1321–1330, 2017. Disponível em: <https://proceedings.mlr.press/v70/guo17a.html>. Acesso em: 12 ago. 2026.

NATIONAL INSTITUTE OF STANDARDS AND TECHNOLOGY. *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*. Gaithersburg: NIST, 2023. DOI: <https://doi.org/10.6028/NIST.AI.100-1>. Disponível em: <https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-ai-rmf-10>. Acesso em: 23 ago. 2026.

UNITED NATIONS EDUCATIONAL, SCIENTIFIC AND CULTURAL ORGANIZATION. *Recommendation on the Ethics of Artificial Intelligence*. Paris: UNESCO, 2021. Disponível em: <https://www.unesco.org/en/legal-affairs/recommendation-ethics-artificial-intelligence>. Acesso em: 23 ago. 2026.

HENDERSON, Peter et al. Towards the Systematic Reporting of the Energy and Carbon Footprints of Machine Learning. *Journal of Machine Learning Research*, v. 21, n. 248, p. 1–43, 2020. Disponível em: <https://jmlr.org/papers/v21/20-312.html>. Acesso em: 12 ago. 2026.

HU, Edward J. et al. LoRA: Low-Rank Adaptation of Large Language Models. In: *International Conference on Learning Representations*, 2022. Disponível em: <https://openreview.net/forum?id=nZeVKeeFYf9>. Acesso em: 12 ago. 2026.

HU, Qitian Jason et al. *RouterBench: A Benchmark for Multi-LLM Routing System*. arXiv:2403.12031, 2024. Disponível em: <https://arxiv.org/abs/2403.12031>. Acesso em: 23 ago. 2026. [Preprint].

KIM, Geewook et al. OCR-Free Document Understanding Transformer. In: *European Conference on Computer Vision*. 2022. Disponível em: <https://www.ecva.net/papers/eccv_2022/papers_ECCV/html/8042_ECCV_2022_paper.php>. Acesso em: 12 ago. 2026.

KUHN, Lorenz et al. Semantic Uncertainty: Linguistic Invariances for Uncertainty Estimation in Natural Language Generation. In: *International Conference on Learning Representations*, 2023. Disponível em: <https://arxiv.org/abs/2302.09664>. Acesso em: 23 ago. 2026.

KOSSEN, Jannik et al. *Semantic Entropy Probes: Robust and Cheap Hallucination Detection in LLMs*. arXiv:2406.15927, 2024. Disponível em: <https://arxiv.org/abs/2406.15927>. Acesso em: 23 ago. 2026. [Workshop/preprint].

LEPAGNOL, Pierre et al. Small Language Models are Competitive in Zero-Shot Text Classification. In: *Proceedings of LREC-COLING 2024*, p. 14923–14936, 2024. Disponível em: <https://aclanthology.org/2024.lrec-main.1299/>. Acesso em: 12 ago. 2026.

MATHEW, Minesh; KARATZAS, Dimosthenis; JAWAHAR, C. V. DocVQA: A Dataset for VQA on Document Images. In: *Proceedings of WACV 2021*, p. 2200–2209, 2021. Disponível em: <https://openaccess.thecvf.com/content/WACV2021/html/Mathew_DocVQA_A_Dataset_for_VQA_on_Document_Images_WACV_2021_paper.html>. Acesso em: 12 ago. 2026.

MOZANNAR, Hussein; SONTAG, David. Consistent Estimators for Learning to Defer to an Expert. In: *Proceedings of the 37th International Conference on Machine Learning*. PMLR, v. 119, p. 7076–7087, 2020. Disponível em: <https://proceedings.mlr.press/v119/mozannar20b.html>. Acesso em: 23 ago. 2026.

NOURBAKHSH, Armineh et al. Where Is This Coming From? Making Groundedness Count in the Evaluation of Document VQA Models. In: *Findings of the Association for Computational Linguistics: NAACL 2025*, p. 5341–5361, 2025. DOI: <https://doi.org/10.18653/v1/2025.findings-naacl.295>. Disponível em: <https://aclanthology.org/2025.findings-naacl.295/>. Acesso em: 23 ago. 2026.

ONG, Isaac et al. RouteLLM: Learning to Route LLMs with Preference Data. In: *International Conference on Learning Representations*, 2025. Disponível em: <https://openreview.net/forum?id=8sSqNntaMr>. Acesso em: 12 ago. 2026. Preprint: <https://arxiv.org/abs/2406.18665>.

PADDLEPADDLE. *PaddleOCR: Global Leading OCR Toolkit and Document AI Engine*. Versão 3.7.0. 2026a. Disponível em: <https://github.com/PaddlePaddle/PaddleOCR>. Acesso em: 23 ago. 2026. [Software e documentação de fornecedor; licença Apache-2.0].

PADDLEPADDLE. *PP-ChatOCRv4-doc Pipeline Usage Tutorial*. 2026b. Disponível em: <https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-ChatOCRv4.html>. Acesso em: 23 ago. 2026. [Documentação de fornecedor].

PARK, Seunghyun et al. CORD: A Consolidated Receipt Dataset for Post-OCR Parsing. NeurIPS Workshop on Document Intelligence, 2019. Disponível em: <https://openreview.net/forum?id=SJl3z659UH>. Acesso em: 12 ago. 2026.

PECHER, Branislav; SRBA, Ivan; BIELIKOVA, Maria. Comparing Specialised Small and General Large Language Models on Text Classification: 100 Labelled Samples to Achieve Break-Even Performance. In: *Proceedings of EMNLP 2025*, p. 165–184, 2025. DOI: <https://doi.org/10.18653/v1/2025.emnlp-main.9>. Disponível em: <https://aclanthology.org/2025.emnlp-main.9/>. Acesso em: 12 ago. 2026.

PODDAR, Soham et al. Towards Sustainable NLP: Insights from Benchmarking Inference Energy in Large Language Models. In: *Proceedings of NAACL 2025*, p. 12688–12704, 2025. DOI: <https://doi.org/10.18653/v1/2025.naacl-long.632>. Disponível em: <https://aclanthology.org/2025.naacl-long.632/>. Acesso em: 12 ago. 2026.

PRESIDÊNCIA DA REPÚBLICA. *Lei nº 13.709, de 14 de agosto de 2018: Lei Geral de Proteção de Dados Pessoais*. Brasília, DF, 2018. Disponível em: <https://www.presidencia.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm>. Acesso em: 12 ago. 2026.

QWEN TEAM. *Qwen2.5-VL Technical Report*. arXiv:2502.13923, 2025a. Disponível em: <https://arxiv.org/abs/2502.13923>. Acesso em: 12 ago. 2026. [Fonte de fornecedor/preprint].

QWEN TEAM. *Qwen3-VL Technical Report*. arXiv:2511.21631, 2025b. Disponível em: <https://arxiv.org/abs/2511.21631>. Acesso em: 12 ago. 2026. [Fonte de fornecedor/preprint].

SHAO, Zirui et al. Is Cognition Consistent with Perception? Assessing and Mitigating Multimodal Knowledge Conflicts in Document Understanding. In: *Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing*, p. 30923–30944, 2025. Disponível em: <https://aclanthology.org/2025.emnlp-main.1574/>. Acesso em: 23 ago. 2026.

UNSLOTH. *Qwen3-VL-4B-Instruct-unsloth-bnb-4bit*. 2026. Disponível em: <https://huggingface.co/unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit/tree/24b9da6f9f8fddac102e2240fa0d073f98c65b75>. Acesso em: 12 ago. 2026. [Model card de fornecedor].

ZHANG, Zelun et al. *PaddleOCR-VL-1.6: Expanding the Frontier of Document Parsing with Under-Optimized Region Refinement and Progressive Post-Training*. arXiv:2606.03264, 2026. DOI: <https://doi.org/10.48550/arXiv.2606.03264>. Disponível em: <https://arxiv.org/abs/2606.03264>. Acesso em: 23 ago. 2026. [Preprint de fornecedor].

# Apêndice A — Checklist de conteúdo para a próxima versão Word

- [ ] Capa, folha de rosto, ficha/elementos institucionais confirmados pelo curso.
- [ ] Resumo, abstract, palavras-chave e lista de siglas revisados.
- [ ] Sumário, listas de figuras e tabelas atualizáveis e coerentes com títulos/captions.
- [ ] Citações no corpo mapeadas a exatamente uma referência completa.
- [ ] Cada referência citada no corpo, salvo bibliografia complementar permitida.
- [ ] Tipos de evidência visíveis em matriz, não como elemento bibliográfico irregular.
- [ ] Tabelas do piloto reconstruídas dos JSON auditados, nunca de tabela antiga divergente.
- [ ] Figuras observadas separadas de figuras conceituais e templates confirmatórios.
- [ ] Campo de declaração institucional de uso de IA anexado quando o arquivo oficial for disponibilizado.
- [ ] Renderização visual do DOCX realizada; QA estrutural não substitui inspeção de páginas.

# Apêndice B — Produtos obrigatórios do experimento confirmatório

```text
data/manifests/final_manifest.jsonl
data/gold/final_gold_versioned.jsonl
configs/{R,B,C,L,D}.yaml
configs/router_calibration.yaml
results/<run_id>/audit/<attempt_id>/{metadata,payload,metrics,error}.json
results/<run_id>/predictions/<arm>.jsonl
results/<run_id>/summary.csv
results/<run_id>/figures/
results/<run_id>/environment.json
results/<run_id>/hashes.json
docs/reproducibility/<run_id>.md
```

# Apêndice C — Dicionário mínimo de log

| Campo | Finalidade |
|---|---|
| `run_id`, `attempt_id` | distinguir execução e tentativa sem sobregravação |
| `document_id`, hashes | identificar a entrada exata |
| `arm`, modelo, adapter | explicar configuração avaliada |
| `prompt_hash`, `schema_hash`, `normalizer_hash` | congelar contrato |
| `timestamps_utc`, `exit_code`, `status` | reconstruir duração e falha |
| `raw_output`, `parsed_output`, `normalized_output` | auditar transformação |
| `route`, `a_x`, `tau`, `gate_reasons` | auditar decisão da cascata |
| `latency_*`, VRAM, energia | medir recurso com unidade clara |
| `cost_*`, `egress_*`, `review_*` | calcular economia operacional |
| `error_literal` | manter falhas no denominador |

# Apêndice D — Declaração de uso de IA

**Status: arquivo institucional oficial ausente.** A instituição informa que a declaração oficial de uso de IA deve constar como apêndice, mas o arquivo `Declaracao-uso-IA.docx` ou equivalente não foi localizado localmente. Antes da submissão, este apêndice deve ser substituído pelo formulário institucional oficial, sem inventar cláusulas, assinatura ou aceite.

Declaração factual provisória para revisão editorial: ferramentas de IA foram utilizadas como apoio à organização, revisão e redação assistida, e ao desenvolvimento local assistido de artefatos de pesquisa. A autoria, checagem, decisão metodológica e responsabilidade pelo texto permanecem humanas. O piloto documentado foi processado localmente, sem alegação de dispensa de obrigações de proteção de dados ou de conformidade automática.
