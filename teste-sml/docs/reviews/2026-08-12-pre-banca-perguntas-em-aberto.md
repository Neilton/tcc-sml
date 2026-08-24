# Pré-banca: perguntas em aberto, evidências e comparação com TCCs de referência

**Data:** 12 de agosto de 2026  
**Status:** diagnóstico pré-experimental; documento de trabalho para decisão, não evidência de resultados  
**Objeto:** PoC de extração estruturada de recibos por OCR local, SLM base, SLM ajustado por QLoRA e cascata com LLM externo.

## Objetivo

Registrar, sem preencher lacunas com suposições, as perguntas que ainda impedem uma defesa empírica sólida. O documento também confronta o projeto com dois TCCs de referência da turma USP e separa o que pode ser resolvido por redação do que exige decisão, dados ou experimento.

## Veredito executivo

O pipeline proposto é tecnicamente promissor e tem relevância aplicada: combina extração local, adaptação eficiente, validação estrutural, roteamento seletivo e mensuração de custo, latência e transferência externa. Entretanto, a tese empírica permanece inconclusiva. Ainda não há execução comparativa oficial, gold humano, baseline LLM-only aplicado a todo o teste, definição operacional de “próximo do LLM”, margem de não inferioridade, poder amostral ou calibração do roteador.

A implementação definitiva e a coleta oficial devem aguardar as decisões bloqueadoras deste documento. O preflight seguro pode prosseguir: inventário de hardware e dependências, verificação de integridade do adapter, catalogação de dados e licenças e congelamento dos contratos experimentais não antecipam resultados nem contaminam o teste.

O estado atual é, portanto, o de uma proposta metodológica avançada, não o de uma demonstração concluída. Qualquer conclusão agora sobre qualidade, economia, soberania, privacidade ou proximidade entre SLM e LLM seria prematura.

## Mapa de evidências externas

### Artigos acadêmicos revisados por pares

| Fonte | O que sustenta | O que **não** sustenta |
|---|---|---|
| [RouteLLM — ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5503a7c69d48a2f86fc00b3dc09de686-Abstract-Conference.html) | Roteadores aprendidos podem explorar preferências para equilibrar qualidade e custo; fornece precedente para avaliação sistemática de roteamento. | Não valida o roteador heurístico desta PoC, o domínio de recibos, a confiança proposta nem qualquer percentual local esperado. |
| [QLoRA — NeurIPS 2023](https://proceedings.neurips.cc/paper_files/paper/2023/hash/1feb87871436031bdc0f2beaa62a049b-Abstract-Conference.html) | Demonstra fine-tuning eficiente com modelo congelado quantizado em 4 bits e adapters LoRA, com forte redução de memória. | Não demonstra que o adapter legado, o corpus OCR atual ou Qwen3-VL alcançarão a qualidade necessária. |
| [ServiceNow — KDD 2025](https://www.servicenow.com/research/publication/orlando-marquez-fine-kdd2025.html) | Mostra que fine-tuning de modelos menores pode melhorar geração estruturada em um domínio aplicado. | Não é evidência sobre OCR, recibos, multimodalidade, QLoRA local ou equivalência com o LLM escolhido. |
| [IBM Research — guia de SFT de pequenos LLMs, ICLR 2025](https://research.ibm.com/publications/unveiling-the-secret-recipe-a-guide-for-supervised-fine-tuning-small-llms) | Oferece evidência experimental sobre configurações e dinâmica de SFT em modelos de 3B–7B. | Não substitui ablação, curva de aprendizagem, seeds e validação do treinamento específico deste trabalho. |
| [PRISM — AAAI 2026](https://ojs.aaai.org/index.php/AAAI/article/download/40041/44002) | Dá precedente revisado por pares para roteamento sensível à privacidade entre edge e cloud e para medir trade-offs de qualidade, latência e energia. | Não prova conformidade com a LGPD, não valida simples envio de OCR textual e não calibra o roteador desta PoC. |
| [Portcullis — AAAI 2025](https://ojs.aaai.org/index.php/AAAI/article/view/32088) | Demonstra uma arquitetura de gateway verificável para detecção/substituição de PII antes de inferência por terceiros. | Não torna automaticamente seguro o uso de OpenRouter, não elimina obrigações legais e não foi implementado neste projeto. |

### Pesquisa industrial e position papers

| Fonte | O que sustenta | O que **não** sustenta |
|---|---|---|
| [FrugalGPT](https://arxiv.org/abs/2305.05176) | Formaliza cascatas de LLMs e mostra que seleção adaptativa pode reduzir custo nos cenários avaliados. | O preprint não prova ganhos no presente domínio nem autoriza transferir os percentuais publicados para a PoC. |
| [Microsoft Research — SLMs como labelers de relevância](https://www.microsoft.com/en-us/research/publication/fine-tuning-small-language-models-as-efficient-enterprise-search-relevance-labelers/) | Mostra um caso industrial de destilação/fine-tuning de SLMs com pares anotados para reduzir custo e aumentar throughput. | Não é avaliação de OCR ou extração JSON e, na página consultada, o trabalho é apresentado como publicação em arXiv, não como validação independente do presente método. |
| [NVIDIA — SLMs para agentes](https://research.nvidia.com/labs/lpr/slm-agents/index.html) | **Position paper:** sustenta a plausibilidade arquitetural de usar SLMs especializados em tarefas recorrentes. | Não é validação experimental independente desta PoC, não estabelece superioridade geral de SLMs e não prova economia neste hardware. |
| [Artificial Analysis — metodologia](https://artificialanalysis.ai/methodology/) | Referência operacional para observar como benchmarks comerciais definem qualidade, velocidade e preço. | Não é protocolo acadêmico específico para extração de recibos nem substitui gold, teste pareado e incerteza estatística próprios. |

### Casos comerciais

| Fonte | O que sustenta | O que **não** sustenta |
|---|---|---|
| [AWS/Anterior — revisão clínica com Amazon Bedrock](https://aws.amazon.com/aws-startups/learn/anterior-reduces-clinical-review-time-by-75-with-amazon-bedrock/?lang=en-US) | **Evidência comercial:** ilustra valor operacional declarado por fornecedor/cliente em automação documental assistida por LLM. | Não é validação acadêmica independente, não trata recibos, não compara SLM/QLoRA/cascata e não pode sustentar causalidade ou percentuais para este TCC. |

### Fontes oficiais e regulatórias

| Fonte | O que sustenta | O que **não** sustenta |
|---|---|---|
| [LGPD — Lei nº 13.709/2018](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm) | Define princípios, bases, direitos e deveres no tratamento de dados pessoais. | Não declara que processamento “local” seja automaticamente conforme nem dispensa análise de finalidade, necessidade, segurança e direitos. |
| [Resolução CD/ANPD nº 19/2024](https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd/resolucao-cd-anpd-no-19-de-23-de-agosto-de-2024) | Regulamenta transferência internacional e mecanismos aplicáveis. | Não aprova previamente o fluxo da PoC nem substitui identificação de agentes, país, provedor e mecanismo de transferência. |
| [ANPD — RIPD](https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/relatorio-de-impacto-a-protecao-de-dados-pessoais-ripd) | Orienta a documentação de riscos, salvaguardas e tratamento de alto risco. | Não é um RIPD pronto para o projeto e não conclui se sua elaboração é obrigatória neste caso concreto. |
| [OpenRouter — privacidade](https://openrouter.ai/privacy/) e [ZDR](https://openrouter.ai/docs/guides/features/zdr) | Documentam políticas declaradas e opções de retenção zero que precisam entrar na seleção do provedor. | ZDR não significa ausência de transferência, anonimização garantida, conformidade automática ou inexistência de suboperadores. |
| [OpenRouter — seleção de provedores](https://openrouter.ai/docs/guides/routing/provider-selection) e [contabilização de uso](https://openrouter.ai/docs/cookbook/administration/usage-accounting) | Documentam controles de roteamento e campos de uso/custo que podem apoiar rastreabilidade operacional. | Não garantem provedor fixo sem configuração/verificação, não resolvem retries silenciosos e não substituem auditoria dos registros de cobrança. |
| [Banco Central do Brasil — metodologia PTAX](https://www.bcb.gov.br/conteudo/relatorioinflacao/EstudosEspeciais/EE042_A_taxa_de_cambio_de_referencia_Ptax.pdf) | Dá referência oficial para conversão cambial reproduzível de custos em moeda estrangeira. | Não determina qual data/cotação deve ser usada; essa convenção deve ser pré-registrada. |

## Perguntas em aberto

### A. Pergunta de pesquisa, hipótese, contribuição e novidade

#### A1. Qual é exatamente a pergunta causal ou comparativa que o experimento responderá?

- **Severidade:** Bloqueador.
- **Estado atual:** o texto combina qualidade, custo, privacidade operacional, QLoRA e roteamento, sem uma pergunta primária única.
- **Evidência ou decisão necessária:** fixar população, tarefa, comparadores, desfecho primário e horizonte operacional em uma frase testável.
- **Capítulo ou artefato impactado:** Introdução, Metodologia, protocolo pré-registrado e Conclusão.

#### A2. O que significa afirmar que o SLM fica “próximo” do LLM?

- **Severidade:** Bloqueador.
- **Estado atual:** “próximo” não tem métrica, margem, intervalo de confiança nem regra de decisão.
- **Evidência ou decisão necessária:** escolher métrica primária, margem de não inferioridade ou equivalência e teste/IC pareado antes de observar o teste.
- **Capítulo ou artefato impactado:** hipótese, análise estatística e conclusão.

#### A3. Qual é a contribuição própria além de integrar componentes existentes?

- **Severidade:** Alta.
- **Estado atual:** a arquitetura é aplicável, mas a novidade científica ainda se confunde com engenharia de integração.
- **Evidência ou decisão necessária:** declarar se a contribuição é um protocolo comparativo, um roteador calibrado, evidência custo–qualidade–egress ou um artefato reprodutível; limitar a reivindicação ao que for avaliado.
- **Capítulo ou artefato impactado:** Introdução, Trabalhos Relacionados e Conclusão.

#### A4. A hipótese prevê benefício de QLoRA sobre a base e da cascata sobre o QLoRA isolado?

- **Severidade:** Alta.
- **Estado atual:** os braços existem no desenho, mas não há hipóteses direcionais separadas nem critérios de aceitação.
- **Evidência ou decisão necessária:** pré-especificar H1 para B×C e H2 para C×D, incluindo qualidade, custo e transferência externa.
- **Capítulo ou artefato impactado:** Metodologia e plano de análise.

### B. Braços experimentais e comparabilidade

#### B1. Por que não existe um braço A/L LLM-only em todo o conjunto de teste?

- **Severidade:** Bloqueador.
- **Estado atual:** R, B, C e D estão previstos; o LLM de D vê apenas casos selecionados, criando viés de seleção.
- **Evidência ou decisão necessária:** adicionar LLM-only sobre todos os documentos congelados, com o mesmo contrato de saída e política de tentativas.
- **Capítulo ou artefato impactado:** desenho experimental, runner batch, resultados e conclusão.

#### B2. Como comparar modelos que recebem modalidades diferentes?

- **Severidade:** Bloqueador.
- **Estado atual:** B/C recebem imagem+OCR; o fallback recebe apenas OCR textual. Evidência visual perdida fica indisponível ao LLM.
- **Evidência ou decisão necessária:** escolher uma comparação primária de modalidade idêntica ou declarar duas questões distintas e adicionar controles de ablação imagem-only/text-only/imagem+OCR.
- **Capítulo ou artefato impactado:** contratos, método e validade interna.

#### B3. JSON Schema, instruções, temperatura e limites serão idênticos entre braços?

- **Severidade:** Alta.
- **Estado atual:** há risco de restrições e mecanismos de structured output variarem entre runtime local e API.
- **Evidência ou decisão necessária:** congelar schema semântico, normalização, prompt, política de parsing, temperatura e orçamento de tokens; documentar diferenças inevitáveis.
- **Capítulo ou artefato impactado:** protocolo de inferência e apêndice reprodutível.

#### B4. O braço R é um baseline competitivo ou apenas um parser mínimo?

- **Severidade:** Alta.
- **Estado atual:** “OCR+regras” está nomeado, mas a cobertura das regras e o tratamento de ambiguidades não estão fixados.
- **Evidência ou decisão necessária:** especificar regras antes do teste e proibir ajustes orientados por erros do conjunto final.
- **Capítulo ou artefato impactado:** baseline, código versionado e ameaças à validade.

#### B5. Falhas técnicas entram no denominador?

- **Severidade:** Alta.
- **Estado atual:** OOM, timeout, JSON inválido e resposta parcial podem ser excluídos informalmente e inflar desempenho.
- **Evidência ou decisão necessária:** definir falha por documento×braço e incluí-la no denominador; relatar também disponibilidade operacional.
- **Capítulo ou artefato impactado:** runner, logs, métricas e resultados.

### C. Dataset, proveniência, licença, gold, splits, leakage e dificuldade da massa

#### C1. De onde vem cada documento e há autorização para cada uso?

- **Severidade:** Bloqueador.
- **Estado atual:** não existe registro consolidado de origem, licença, consentimento/base legal e restrições de treino/API.
- **Evidência ou decisão necessária:** manifest por documento com fonte, licença/permissão, finalidade, hash e elegibilidade para treino, teste e egress.
- **Capítulo ou artefato impactado:** ficha de dados, Ética/LGPD, Metodologia e anexos.

#### C2. Como o gold será produzido e auditado?

- **Severidade:** Bloqueador.
- **Estado atual:** falta manual de anotação, dois anotadores cegos, adjudicação e concordância.
- **Evidência ou decisão necessária:** protocolo de anotação campo a campo, treinamento dos anotadores, amostra dupla, regra de adjudicação e medida de concordância apropriada.
- **Capítulo ou artefato impactado:** dataset card, manual de anotação e validade de construto.

#### C3. Qual é a população primária e quais documentos ficam fora dela?

- **Severidade:** Bloqueador.
- **Estado atual:** recibos, notas e comprovantes têm schemas e dificuldades distintas.
- **Evidência ou decisão necessária:** restringir análise primária a recibos; tratar outros tipos como exploração futura ou estratos separados com schema próprio.
- **Capítulo ou artefato impactado:** escopo, amostragem e generalização.

#### C4. Como evitar leakage por duplicatas, páginas derivadas, estabelecimento ou template?

- **Severidade:** Bloqueador.
- **Estado atual:** não há deduplicação perceptual/textual nem split por documento original, fornecedor, estabelecimento e template.
- **Evidência ou decisão necessária:** hashes do original e da imagem normalizada, agrupamento de duplicatas e split agrupado; reservar teste de templates não vistos.
- **Capítulo ou artefato impactado:** pipeline de dados e plano estatístico.

#### C5. A amostra representa dificuldade real ou apenas documentos limpos?

- **Severidade:** Alta.
- **Estado atual:** não há taxonomia de qualidade, idioma, iluminação, perspectiva, truncamento, densidade e ambiguidade.
- **Evidência ou decisão necessária:** estratificar dificuldade antes do teste e relatar cobertura, sem selecionar apenas exemplos que o OCR resolve.
- **Capítulo ou artefato impactado:** descrição da amostra e validade externa.

#### C6. Quanto trabalho humano e dificuldade operacional exige construir a massa?

- **Severidade:** Alta.
- **Estado atual:** orçamento de coleta, anonimização, anotação, adjudicação e QA não foi estimado.
- **Evidência ou decisão necessária:** piloto de anotação cronometrado, taxa de desacordo, capacidade semanal e critério de encerramento da coleta.
- **Capítulo ou artefato impactado:** cronograma, custos e limitações.

### D. Treinamento QLoRA, hardware, reprodutibilidade, tempo/custo e eficiência amostral

#### D1. O adapter existente é resultado experimental válido ou somente legado de viabilidade?

- **Severidade:** Bloqueador.
- **Estado atual:** foi treinado com corpus OCR extremamente pequeno e misturado com SEO; isso não sustenta generalização.
- **Evidência ou decisão necessária:** classificá-lo como legado/feasibility ou refazer treinamento OCR-específico com dados permitidos e split sem leakage.
- **Capítulo ou artefato impactado:** braço C, descrição do treinamento e limitações.

#### D2. Quais dados podem ser enviados para treinamento elástico em GPU alugada?

- **Severidade:** Bloqueador.
- **Estado atual:** a estratégia admite dados públicos, sintéticos ou anonimizados e permitidos, mas isso não elimina exposição nem obrigações.
- **Evidência ou decisão necessária:** política de elegibilidade e egress, contrato do provedor, região, retenção, acesso, eliminação e prova de anonimização quando alegada.
- **Capítulo ou artefato impactado:** protocolo PEFT/QLoRA e LGPD.

#### D3. O treinamento é reproduzível em mais de uma execução?

- **Severidade:** Alta.
- **Estado atual:** faltam versões congeladas, seeds, config completa, hashes, curvas, checkpoints e repetição.
- **Evidência ou decisão necessária:** registrar modelo/base revision, tokenizer, quantização, LoRA ranks/targets, optimizer, epochs/steps, batch efetivo, seeds e pelo menos avaliação de variabilidade factível.
- **Capítulo ou artefato impactado:** artefatos de treino e apêndice.

#### D4. Qual é a eficiência amostral do QLoRA?

- **Severidade:** Alta.
- **Estado atual:** um único tamanho de corpus não separa efeito de dados, treino e acaso.
- **Evidência ou decisão necessária:** curva de aprendizagem ou ablação com subconjuntos predefinidos e validação fixa, se o orçamento permitir.
- **Capítulo ou artefato impactado:** resultados de treinamento e discussão.

#### D5. Tempo, VRAM, energia e custo do treino são medidos de forma auditável?

- **Severidade:** Alta.
- **Estado atual:** as métricas foram planejadas, mas não há método executado.
- **Evidência ou decisão necessária:** relógio monotônico, pico e série de VRAM/NVML, integração de potência quando disponível, método estimativo quando não, tarifa/contrato cloud e download apenas de adapter/config/métricas.
- **Capítulo ou artefato impactado:** eficiência, TCO e limitações.

### E. Roteamento, calibração, recoverability e revisão humana

#### E1. O roteador é heurístico ou calibrado?

- **Severidade:** Bloqueador.
- **Estado atual:** é heurístico e deve ser chamado assim até existir calibração independente.
- **Evidência ou decisão necessária:** conjunto de calibração separado de treino e teste, definição de score e limiar congelado.
- **Capítulo ou artefato impactado:** arquitetura, metodologia e redação das conclusões.

#### E2. Qual risco residual é aceito em cada nível de cobertura local?

- **Severidade:** Bloqueador.
- **Estado atual:** não há curva risk–coverage, taxa de falso aceite nem custo de escalonamento desnecessário.
- **Evidência ou decisão necessária:** curvas no conjunto de calibração e teste; selecionar limiar sob restrição explícita de risco.
- **Capítulo ou artefato impactado:** roteador, resultados e critérios de sucesso.

#### E3. O que acontece quando o OCR remove evidência essencial?

- **Severidade:** Bloqueador.
- **Estado atual:** um LLM textual não pode recuperar de forma confiável informação ausente; pode apenas inferi-la ou aluciná-la.
- **Evidência ou decisão necessária:** rota explícita para re-OCR/multimodal local e, se persistir, revisão humana; marcar campo como ausente em vez de inventar.
- **Capítulo ou artefato impactado:** fluxo de erro, schema e segurança.

#### E4. Como medir a revisão humana e incluí-la no sistema?

- **Severidade:** Alta.
- **Estado atual:** revisão humana aparece como salvaguarda, mas sem gatilho, interface, tempo ou custo.
- **Evidência ou decisão necessária:** definir fila, SLA, resultado adjudicado, taxa de encaminhamento, tempo e custo por documento.
- **Capítulo ou artefato impactado:** arquitetura operacional, métricas e TCO.

#### E5. Como o roteador reage a template novo e drift?

- **Severidade:** Alta.
- **Estado atual:** não há detector de novidade nem protocolo de recalibração.
- **Evidência ou decisão necessária:** teste em templates não vistos, monitoramento de cobertura/erro e gatilho documentado de recalibração.
- **Capítulo ou artefato impactado:** robustez e operação futura.

### F. Métricas, estatística, margem e tamanho amostral

#### F1. Qual é a métrica primária?

- **Severidade:** Bloqueador.
- **Estado atual:** há várias métricas possíveis, sem hierarquia.
- **Evidência ou decisão necessária:** eleger uma, preferencialmente taxa de documento 100% correto ou exact match normalizado agregado com regra explícita; demais são secundárias.
- **Capítulo ou artefato impactado:** hipótese, protocolo e resultados.

#### F2. Como campos serão normalizados e quando são aplicáveis?

- **Severidade:** Bloqueador.
- **Estado atual:** datas, moedas, separadores, CNPJ/CPF, itens e campos ausentes admitem múltiplas representações.
- **Evidência ou decisão necessária:** normalizador determinístico, `Decimal`, regra de arredondamento, `FormatChecker` e macro-F1 somente em campos aplicáveis.
- **Capítulo ou artefato impactado:** avaliador e manual de anotação.

#### F3. Qual margem de não inferioridade/equivalência é substantivamente aceitável?

- **Severidade:** Bloqueador.
- **Estado atual:** nenhuma margem foi justificada.
- **Evidência ou decisão necessária:** fixar margem com base no impacto operacional e não no resultado observado; definir IC e regra de conclusão.
- **Capítulo ou artefato impactado:** análise estatística e conclusão.

#### F4. Quantos documentos são necessários?

- **Severidade:** Bloqueador.
- **Estado atual:** não há cálculo de tamanho amostral ou poder.
- **Evidência ou decisão necessária:** estimativa piloto externa ao teste, diferença/margem, taxa esperada, correlação pareada, alfa e poder; revisar para clusters.
- **Capítulo ou artefato impactado:** amostragem e cronograma.

#### F5. Qual é a unidade estatística e como tratar dependência?

- **Severidade:** Alta.
- **Estado atual:** campos não são observações independentes; documentos do mesmo estabelecimento/template também não.
- **Evidência ou decisão necessária:** documento como unidade pareada; bootstrap por cluster ou modelo hierárquico quando houver repetição de template/estabelecimento.
- **Capítulo ou artefato impactado:** plano de análise e intervalos de confiança.

#### F6. Como evitar cherry-picking entre muitas métricas e estratos?

- **Severidade:** Alta.
- **Estado atual:** múltiplos campos, braços e subgrupos permitem conclusões seletivas.
- **Evidência ou decisão necessária:** pré-registrar primária, secundárias, correção/método exploratório e publicar matriz completa documento×braço.
- **Capítulo ou artefato impactado:** protocolo e resultados.

### G. Desempenho, latência, energia e reprodutibilidade

#### G1. Qual protocolo de latência representa o uso real?

- **Severidade:** Alta.
- **Estado atual:** warm-up, cold start, concorrência, carregamento do modelo e OCR podem ser medidos de formas incompatíveis.
- **Evidência ou decisão necessária:** separar cold/warm, ponta a ponta e por etapa; fixar concorrência, repetições, percentis e sincronização CUDA.
- **Capítulo ou artefato impactado:** benchmark e resultados.

#### G2. Como energia será medida ou estimada?

- **Severidade:** Alta.
- **Estado atual:** NVML pode estar indisponível e potência da GPU não equivale ao consumo total do sistema.
- **Evidência ou decisão necessária:** integrar amostras de potência com frequência registrada; quando estimar, declarar fórmula, componentes excluídos e incerteza.
- **Capítulo ou artefato impactado:** eficiência energética e limitações.

#### G3. O hardware e o software serão congelados?

- **Severidade:** Alta.
- **Estado atual:** driver, CUDA, runtime, revisão de modelo, OCR e provedor podem mudar.
- **Evidência ou decisão necessária:** snapshot de versões, hashes de artefatos, configuração de GPU/CPU/RAM e data de execução.
- **Capítulo ou artefato impactado:** reprodutibilidade e apêndice.

#### G4. Como registrar OOM, offload e degradação de desempenho?

- **Severidade:** Alta.
- **Estado atual:** fallback de memória/offload pode alterar comparabilidade sem aparecer na métrica.
- **Evidência ou decisão necessária:** logar device map, pico de VRAM, offload, retries, batch e status final por documento.
- **Capítulo ou artefato impactado:** runner, logs e ameaças à validade.

### H. Custo, TCO e comparação local/cloud/centro de pesquisa

#### H1. Qual custo por documento será comparado?

- **Severidade:** Bloqueador.
- **Estado atual:** custo marginal, TCO e custo por documento correto ainda podem ser confundidos.
- **Evidência ou decisão necessária:** apresentar separadamente custo marginal computacional, TCO por cenário e custo total por documento correto.
- **Capítulo ou artefato impactado:** modelo econômico e conclusão.

#### H2. O cálculo inclui todas as rotas e o braço LLM-only?

- **Severidade:** Bloqueador.
- **Estado atual:** faltam custo do braço L, fallback, revisão humana, re-OCR, falhas e respostas sem custo reportado.
- **Evidência ou decisão necessária:** contabilização por documento×braço, tokens e cobrança observada; política conservadora para custo ausente.
- **Capítulo ou artefato impactado:** logs de uso, TCO e resultados.

#### H3. Como comparar estação local, GPU elástica e centro de pesquisa?

- **Severidade:** Alta.
- **Estado atual:** os três perfis foram planejados, mas fronteiras de custo e subsídios não estão alinhadas.
- **Evidência ou decisão necessária:** mesma carga, horizonte, utilização e SLA; separar preço de mercado, custo contábil e recurso subsidiado.
- **Capítulo ou artefato impactado:** cenários de infraestrutura e discussão.

#### H4. Como amortizar treino e equipamento?

- **Severidade:** Alta.
- **Estado atual:** não há vida útil, volume ou taxa de utilização congelados.
- **Evidência ou decisão necessária:** cenários transparentes de volume, vida útil, manutenção, depreciação/amortização e sensibilidade.
- **Capítulo ou artefato impactado:** TCO e análise de sensibilidade.

#### H5. Qual câmbio e data-base serão usados?

- **Severidade:** Média.
- **Estado atual:** API/cloud podem cobrar em dólar; a conversão ainda não tem convenção.
- **Evidência ou decisão necessária:** adotar PTAX e regra pré-fixada de data/média, reportando também valor original em USD.
- **Capítulo ou artefato impactado:** planilha de custos e apêndice.

### I. LGPD, minimização, transferência, retenção, papéis e adapters

#### I1. Qual base legal e finalidade cobrem coleta, treino, teste e egress?

- **Severidade:** Bloqueador.
- **Estado atual:** não documentado; cada etapa pode ter finalidade e risco distintos.
- **Evidência ou decisão necessária:** análise jurídica/institucional documentada, minimização e compatibilidade de finalidade.
- **Capítulo ou artefato impactado:** Ética/LGPD, protocolo de dados e termo aplicável.

#### I2. Quem são controlador, operador e suboperadores?

- **Severidade:** Bloqueador.
- **Estado atual:** papéis da instituição, pesquisador, cloud, OpenRouter e provedor final não estão mapeados.
- **Evidência ou decisão necessária:** mapa de agentes, contratos, regiões e cadeia de suboperadores.
- **Capítulo ou artefato impactado:** governança e política de egress.

#### I3. Que dados pessoais podem aparecer e quais deixam o ambiente local?

- **Severidade:** Bloqueador.
- **Estado atual:** OCR pode conter CPF, nome, endereço, cartão, geolocalização e inferências; “texto OCR” continua podendo ser pessoal.
- **Evidência ou decisão necessária:** inventário de campos/PII, minimização ou mascaramento, allowlist de egress e registro por documento.
- **Capítulo ou artefato impactado:** modelo de ameaça, logs e RIPD.

#### I4. Qual política de retenção, eliminação, ACL, criptografia e logs?

- **Severidade:** Bloqueador.
- **Estado atual:** não há política operacional fechada; raw logs podem reproduzir PII.
- **Evidência ou decisão necessária:** prazos, responsáveis, criptografia em trânsito/repouso, controle de acesso, deleção verificável e redaction de logs.
- **Capítulo ou artefato impactado:** governança, implementação e anexos.

#### I5. O adapter pode memorizar dados pessoais?

- **Severidade:** Alta.
- **Estado atual:** não há auditoria de memorização nem linhagem completa do corpus legado.
- **Evidência ou decisão necessária:** excluir dados não autorizados, manter proveniência e executar testes de exposição/memorização proporcionais antes de distribuir adapter.
- **Capítulo ou artefato impactado:** treinamento, publicação e LGPD.

#### I6. Qual linguagem é defensável sobre “local” e “soberania”?

- **Severidade:** Alta.
- **Estado atual:** processamento local reduz egress, mas não implica conformidade ou soberania ampla.
- **Evidência ou decisão necessária:** usar “redução de transferência externa e maior controle operacional local”; renomear a métrica para `no_external_transfer_rate`.
- **Capítulo ou artefato impactado:** resumo, discussão, métricas e conclusão.

### J. Robustez, segurança e cenários de falha

#### J1. Como tratar OCR vazio, truncado ou acima do contexto?

- **Severidade:** Alta.
- **Estado atual:** não há contrato fechado de erro, chunking ou detecção de truncamento.
- **Evidência ou decisão necessária:** testes adversos, limite explícito, status semântico e rota para re-OCR/revisão.
- **Capítulo ou artefato impactado:** pipeline, testes e logs.

#### J2. Como modelar múltiplas datas, totais, moedas, descontos e acréscimos?

- **Severidade:** Bloqueador.
- **Estado atual:** o schema pode exigir campos inexistentes e a regra de total não cobre desconto, imposto, frete e gorjeta.
- **Evidência ou decisão necessária:** opcionalidade explícita, enumeração de tipos de total, regras com `Decimal` e tolerância/rounding documentados.
- **Capítulo ou artefato impactado:** JSON Schema, validador e gold.

#### J3. O documento pode executar prompt injection?

- **Severidade:** Alta.
- **Estado atual:** texto do recibo entra no contexto sem protocolo adversarial demonstrado.
- **Evidência ou decisão necessária:** delimitação de dados, instrução de não execução, conjunto de testes de injection e validação estrita da saída.
- **Capítulo ou artefato impactado:** segurança, prompts e testes.

#### J4. Como tratar falhas do adapter e da GPU?

- **Severidade:** Alta.
- **Estado atual:** corrupção, incompatibilidade, CUDA OOM e offload não têm política final.
- **Evidência ou decisão necessária:** hash/manifest do adapter, verificação de carga, classificação de erro e fallback seguro sem mascarar falha experimental.
- **Capítulo ou artefato impactado:** preflight, runner e disponibilidade.

#### J5. Como tratar API 401, 429, 5xx, timeout, resposta parcial e troca de provedor?

- **Severidade:** Alta.
- **Estado atual:** “uma chamada externa” conflita com retry automático de SDK; roteamento de provedor pode mudar modalidade, custo e retenção.
- **Evidência ou decisão necessária:** desabilitar ou registrar cada tentativa, fixar provedor elegível, limitar retries e preservar todos os status no denominador.
- **Capítulo ou artefato impactado:** cliente API, logs e custo.

#### J6. Como recuperar execução interrompida sem duplicar cobrança ou sobrescrever evidência?

- **Severidade:** Alta.
- **Estado atual:** CLI por imagem; faltam batch runner, manifest, retomada idempotente e resultados documento×braço.
- **Evidência ou decisão necessária:** chave única de execução, escrita atômica/append seguro, resume, detecção de JSONL parcial, colisão de `run_id` e disco cheio.
- **Capítulo ou artefato impactado:** runner experimental e reprodutibilidade.

#### J7. Logs e secret scan podem vazar dados ou gerar conclusões erradas?

- **Severidade:** Alta.
- **Estado atual:** raw OCR/JSON pode conter PII; scan de segredos pode ter falsos positivos.
- **Evidência ou decisão necessária:** redaction, allowlist de campos, armazenamento protegido e revisão humana dos achados sem imprimir valores de chaves.
- **Capítulo ou artefato impactado:** observabilidade, segurança e protocolo de incidentes.

### K. Escopo, validade externa e redação/conclusão

#### K1. Para quais documentos, idiomas e ambientes os resultados valerão?

- **Severidade:** Bloqueador.
- **Estado atual:** a ambição inclui recibos, notas e comprovantes, mas a evidência provável será estreita.
- **Evidência ou decisão necessária:** população-alvo explícita, amostragem e teste em templates não vistos; restringir conclusão à cobertura observada.
- **Capítulo ou artefato impactado:** escopo, validade externa e conclusão.

#### K2. O TCC distinguirá resultado confirmatório de exploração?

- **Severidade:** Alta.
- **Estado atual:** métricas, infraestruturas e tipos documentais podem multiplicar análises pós-hoc.
- **Evidência ou decisão necessária:** separar análise primária congelada de análises exploratórias claramente rotuladas.
- **Capítulo ou artefato impactado:** Metodologia, Resultados e Discussão.

#### K3. As conclusões negativas também serão reportadas?

- **Severidade:** Alta.
- **Estado atual:** não há resultados; existe risco de enfatizar apenas ganho de custo ou qualidade favorável.
- **Evidência ou decisão necessária:** critérios de sucesso/falha prévios e publicação da matriz completa, inclusive OOM, timeouts e degradações.
- **Capítulo ou artefato impactado:** Resultados e Conclusão.

#### K4. O texto separará possibilidade técnica, evidência observada e recomendação?

- **Severidade:** Alta.
- **Estado atual:** algumas formulações arquiteturais podem soar como benefício já demonstrado.
- **Evidência ou decisão necessária:** revisão de linguagem com categorias “proposto”, “observado” e “inferido”, sempre acompanhadas da base empírica.
- **Capítulo ou artefato impactado:** documento inteiro.

## Comparação com TCCs de referência da turma USP

### Escopo e limitações da comparação documental

Foram lidas integralmente as camadas textuais dos dois PDFs localizados em `material-apoio/tcc/` e o conteúdo textual do DOCX atual. Os PDFs não foram alterados. Não foi possível fazer renderização visual integral neste ambiente porque a cadeia Poppler/renderização não estava disponível; por isso, valores presentes somente em gráficos ou tabelas como imagem não foram transcritos. As citações de páginas abaixo seguem a paginação dos PDFs. Para o DOCX, usam-se capítulos e seções, pois não foi gerada uma versão intermediária paginada.

Esta é uma comparação de adequação a **TCC/MBA aplicado**, no qual relevância prática, método explícito e ciclo experimental completo são centrais. Não se presume equivalência com uma dissertação de mestrado acadêmico, que normalmente exige contribuição científica original mais forte, revisão e posicionamento mais extensos, maior rigor inferencial e potencial de generalização/publicação.

### Ficha 1 — Thaís Hanashiro/Moraes (2022)

**Título:** *Aprendizagem profunda aplicada à separação de materiais recicláveis* (`TCC__IABD_Thais_Hanashiro_jun_2022_v3.pdf`, 51 páginas).

- **Problema:** baixa eficiência e riscos da separação manual de recicláveis; necessidade de identificar materiais em esteira realista (Introdução, pp. 12–14).
- **Pergunta/objetivo:** avaliar o desempenho de implementações de uma arquitetura de detecção/classificação em imagens realistas e mapear algoritmos aplicáveis; treinar variações sobre ZeroWaste (p. 14).
- **Revisão teórica:** reciclagem, redes neurais, CNNs, classificação multirrótulo, segmentação e famílias Mask R-CNN, SSD e YOLO (pp. 16–36).
- **Método:** comparação de Mask R-CNN/Detectron2 com backbone ResNet-50 e variante ResNeXt-101, usando transferência de COCO (pp. 38–42).
- **Dados/amostra:** ZeroWaste, originado de vídeos de instalação real; o texto descreve 1.874 imagens totalmente segmentadas e 6.212 não rotuladas, além de subconjuntos e 3.000 imagens ZeroWasteAug usadas no experimento; há também menção a 4.661 frames anotados que requer leitura do contexto do dataset (pp. 38–42).
- **Experimento:** treinamento com batch 2 e learning rate 0,0025; comparação entre configuração de referência e backbone mais profundo (p. 42).
- **Métricas:** average precision/mAP de máscaras e tempo de inferência (pp. 42–44).
- **Resultados:** o texto relata melhoria mínima de 71% da variante ResNeXt-101 frente às referências comparadas, com dificuldades em objetos pequenos/oclusos; tempo de 0,368 s/imagem, acima do requisito de 0,033 s para tempo real (p. 44 e Conclusão, p. 46). Números detalhados de tabelas gráficas não puderam ser recuperados da camada textual.
- **Limitações:** um dataset principal, poucas configurações comparadas, ausência de intervalos/testes de incerteza e incapacidade de cumprir tempo real; contagens do corpus merecem explicação mais clara.
- **Conclusão:** fecha a pergunta aplicada com ganho de detecção, mas reconhece limitações de contorno, oclusão e velocidade (p. 46).

### Ficha 2 — Cayn Ferraz (2022)

**Título:** *Estudo de modelo de predição e correlação de indicadores para a avicultura de postura baseado em valores históricos* (`TCC_MBA___IA___Big_Data___Cayn__Ferraz.pdf`, 64 páginas).

- **Problema:** apoiar previsão e entendimento de indicadores produtivos/econômicos da avicultura de postura (Introdução, pp. 10–13).
- **Pergunta/objetivo:** investigar correlações, impacto de água/ração, relação com produção/economia e prever ovos e consumo de ração (pp. 12–13).
- **Revisão teórica:** produção avícola, indicadores e métodos de árvores, Naive Bayes, Random Forest, clustering, KNN, regressão linear e XGBoost (pp. 15–29).
- **Método:** limpeza/outliers, análise exploratória e correlação; split aleatório 80/20; padronização, PCA com mais de 90% da variância, polinômio de grau 2; regressão linear e XGBoost em quatro marcos de preparação (pp. 31–33).
- **Dados/amostra:** base descrita com 322.871 linhas e 10 colunas; valores foram gerados aleatoriamente dentro de faixas de manuais de fabricantes, isto é, são teoricamente plausíveis, mas não observações produtivas reais (pp. 36–37).
- **Experimento:** comparação de preprocessamentos e dos dois modelos ao longo do capítulo de Desenvolvimento (pp. 35–60).
- **Métricas:** MAE, MSE e R² (pp. 31–33 e figuras do capítulo de Desenvolvimento).
- **Resultados:** o texto indica melhor comportamento da regressão após normalização/transformação polinomial e apresenta resultados de XGBoost em figuras (pp. 45–60); vários valores exatos estão apenas nas imagens e não foram recuperáveis pela camada textual.
- **Limitações:** dados sintéticos baseados em faixas, split aleatório com risco de leakage estrutural, ausência de IC/testes e inconsistência textual: a conclusão menciona 22.871 linhas e chama a base de “real”, mas também reconhece geração baseada em manuais (pp. 61–62), enquanto a descrição aponta 322.871 linhas.
- **Conclusão:** considera os resultados satisfatórios como demonstração aplicada, recomenda aplicação futura em dados reais e modelos temporais (pp. 61–62); a validade externa permanece limitada pelos dados sintéticos.

### Ficha 3 — TCC atual de Neilton (2026)

**Arquivo:** `TCC_Neilton_MBA_USP_2026 - final.docx`.

- **Problema:** custo, dependência externa e controle operacional no uso de LLMs para tarefas estruturadas, com foco atual da PoC em extração de recibos por OCR.
- **Pergunta/objetivo:** comparar SLM local, adaptação QLoRA e cascata com LLMs em qualidade, latência e custo; a formulação precisa ser estreitada para a população OCR primária.
- **Revisão teórica:** cobre SLM/LLM, PEFT/QLoRA, roteamento, eficiência e infraestrutura; precisa conectar cada fundamento às hipóteses e atualizar o recorte OCR.
- **Método:** há desenho de braços, schemas, métricas e cenários, mas o DOCX e a PoC aprovada ainda divergem em nomenclatura e número de braços; as seções metodológicas não substituem execução.
- **Dados/amostra:** corpus OCR e adapter legado são insuficientes para generalização; faltam manifest, licença, gold, splits agrupados, deduplicação e poder amostral.
- **Experimento:** ainda não executado; capítulos de Desenvolvimento e Conclusão estão marcados como “a ser desenvolvido”.
- **Métricas:** amplo conjunto proposto, mas sem primária, margem e protocolo estatístico congelados.
- **Resultados:** inexistentes no estado atual.
- **Limitações:** confundimento de modalidade, ausência de LLM-only, roteador heurístico, risco de leakage, LGPD/egress não fechados e ausência de runner batch reprodutível.
- **Conclusão:** não pode ser empírica no estado atual; deve aguardar o protocolo e a execução.

### Matriz comparativa

As classificações se referem ao padrão observável dos dois TCCs completos, não a um padrão abstrato de mestrado acadêmico.

| Critério | Estado atual do TCC | Justificativa verificável | Potencial após execução |
|---|---|---|---|
| Completude do ciclo científico | **abaixo** | Desenvolvimento e Conclusão estão pendentes e não há resultados; ambos os TCCs de 2022 executam e encerram o ciclo. | **potencialmente acima após execução**, se o protocolo congelado produzir resultados completos, inclusive falhas. |
| Clareza da hipótese | **abaixo** | “Próximo do LLM” não tem métrica/margem; Hanashiro delimita a comparação de arquiteturas e Ferraz enumera perguntas produtivas. | **próximo/equivalente** se houver hipótese primária e hipóteses secundárias pré-especificadas. |
| Adequação do método | **abaixo** | faltam LLM-only, equivalência de modalidade e calibração; os referenciais ao menos conectam método a objetivo. | **potencialmente acima após execução** com braço L, controles de modalidade, split de calibração e análise pareada. |
| Qualidade, volume e proveniência dos dados | **abaixo** | corpus OCR atual é pequeno/misto e não há ficha completa; Hanashiro usa dataset público real documentado, enquanto Ferraz tem volume alto mas sintético e inconsistente. | **próximo/equivalente** com recibos permitidos, manifest, gold duplo, deduplicação e teste por template; “acima” só com massa real diversificada e auditável. |
| Baseline | **abaixo** | R existe, mas falta LLM-only em todo o teste; os referenciais comparam configurações/modelos, embora com escopo limitado. | **potencialmente acima após execução** com R, B, C, D e L sob contratos comparáveis. |
| Métricas e estatística | **abaixo** | métricas planejadas sem primária, margem, poder e IC; referências usam métricas adequadas, mas também quase não tratam incerteza. | **potencialmente acima após execução** se adotar unidade documento, IC pareado, clusters e regra de não inferioridade. |
| Reprodutibilidade | **abaixo** | não há batch runner/manifest/resume nem versões congeladas; referências descrevem parâmetros centrais, ainda que não plenamente reproduzíveis. | **potencialmente acima após execução** com artefatos, configs, hashes, logs documento×braço e comandos íntegros. |
| Validade das conclusões | **abaixo** | não existem resultados; qualquer conclusão seria antecipada. Hanashiro reconhece velocidade insuficiente; Ferraz limita uso real, apesar de linguagem inconsistente. | **próximo/equivalente** se as conclusões forem estritamente limitadas à amostra, hardware e período avaliados. |
| Profundidade técnica | **próximo/equivalente** | arquitetura inclui VLM/SLM, QLoRA, schema, roteamento, GPU, métricas e TCO; profundidade arquitetural é comparável, mas ainda documental. | **potencialmente acima após execução** se houver ablações, calibração, análise de falhas e rastreabilidade. |
| Relevância aplicada | **próximo/equivalente** | automação documental e redução de egress têm uso concreto, assim como reciclagem e avicultura nos referenciais. | **potencialmente acima após execução** somente se benefício operacional for medido, não presumido. |
| Qualidade de redação e estrutura | **abaixo** | o texto atual contém capítulos não desenvolvidos, divergência entre cenário geral e PoC OCR e afirmações que precisam ser condicionadas. | **próximo/equivalente** após harmonizar pergunta, braços, terminologia, resultados e limites; qualidade superior requer revisão editorial integral. |

### Dois vereditos separados

**Estado atual, sem resultados:** o TCC está abaixo dos dois trabalhos completos como produto acadêmico final. A causa principal não é falta de ambição técnica, mas ausência do ciclo empírico encerrado. Um desenho sofisticado não equivale a evidência. Também há bloqueadores internos — braço L ausente, modalidades distintas, gold inexistente e roteador não calibrado — que impedem uma comparação justa.

**Cenário após correções e experimento:** pode ficar equivalente aos referenciais em completude, clareza, qualidade de redação e validade aplicada. Pode ficar acima no padrão de um TCC/MBA aplicado em baseline, estatística, reprodutibilidade, análise de custo e articulação qualidade–egress, desde que sejam obrigatoriamente implementados: braço LLM-only sobre todo o teste; modalidade comparável ou ablações; dataset permitido com gold e splits agrupados; hipótese/margem/poder pré-fixados; roteador calibrado; runner batch idempotente; versões congeladas; métricas de falha, custo e energia; política LGPD/egress; e conclusão limitada à população observada. Isso não o transforma automaticamente em dissertação de mestrado acadêmico.

### Perguntas de banca que surgem especificamente da comparação

1. Por que o trabalho atual deveria ser considerado concluído se, ao contrário dos dois referenciais, ainda não apresenta resultados nem conclusão empírica?
2. Hanashiro usa imagens de uma instalação real; qual é o equivalente de realismo e diversidade no corpus de recibos?
3. Se Ferraz já mostra o risco de uma base sintética teoricamente plausível não representar operação real, como o TCC evitará repetir essa limitação?
4. Por que a contagem, proveniência e licença dos dados atuais são menos claras que no uso documentado de ZeroWaste?
5. Quais parâmetros permitem reproduzir QLoRA e inferência com precisão maior que a oferecida nos TCCs de 2022?
6. Se os referenciais comparam modelos/configurações diretamente, por que o LLM de referência não é aplicado ao conjunto inteiro?
7. Qual métrica primária desempenha, neste trabalho, o papel que mAP exerce no primeiro TCC e MAE/MSE/R² exercem no segundo?
8. Como a tese sustentará “próximo” com mais rigor que as conclusões descritivas dos referenciais?
9. Qual resultado negativo faria o autor rejeitar a utilidade do QLoRA ou da cascata?
10. A maior profundidade arquitetural é acompanhada de maior controle experimental ou apenas de maior número de componentes?
11. Como o custo humano de produzir gold se compara ao benefício econômico alegado?
12. O TCC está sendo avaliado como projeto aplicado de MBA ou está reivindicando generalização e novidade típicas de mestrado acadêmico sem evidência correspondente?

### Régua ampliada: “Monografias selecionadas da Turma 2”

A [planilha pública](https://docs.google.com/spreadsheets/d/1MlzO4tTiLqoZoXKSybG9cRWS8CY6CuxU/edit?gid=1034212457#gid=1034212457) e seu [CSV público](https://docs.google.com/spreadsheets/d/1MlzO4tTiLqoZoXKSybG9cRWS8CY6CuxU/export?format=csv&gid=1034212457) contêm 69 registros e se apresentam como **“Monografias selecionadas da Turma 2”**. A palavra “selecionadas” é metodologicamente relevante: a lista pode ter viés de seleção e não representa necessariamente a média, a mediana ou a distribuição de qualidade de todos os trabalhos da turma. A comparação abaixo é uma régua dirigida de trabalhos próximos em tema, não uma amostra aleatória nem um ranking da turma.

#### Triagem dirigida da planilha

Os seis PDFs indicados estavam publicamente acessíveis por download em 12 de agosto de 2026. Por economia de escopo, foram lidos integralmente Ygor, Guilherme e Kelsen; os demais foram usados somente como metadado de triagem, sem inferência sobre método ou resultado.

| Autor e título | Proximidade temática | Acessibilidade verificada | Uso no comparativo |
|---|---|---|---|
| [Ygor Jorge Gazola — *Utilização de fallback com ChatGPT em chatbots*](https://drive.google.com/open?id=1cMB3hQcFRyotEQxRsGlAyNtd8KBNAMJb) | Muito alta: fallback para LLM, integração por API e classificador local. | PDF público, 37 páginas, lido integralmente. | Ficha e matriz; contraste direto entre arquitetura proposta e aquilo que foi realmente avaliado. |
| [Guilhereme Rodrigues Barbazza — *Métodos de detecção automática e incremental de textos gerados por modelos de linguagem*](https://drive.google.com/open?id=1QevFZM-cJLDNoESpnPLuSr_bZqf9TYnk) | Alta: LLMs, modelos menores, baseline, mudança de distribuição e atualização eficiente. | PDF público, 54 páginas, lido integralmente. O prenome “Guilhereme” segue a grafia da planilha; o PDF usa “Guilherme”. | Ficha e matriz; referência mais forte da amostra para hipótese, protocolo de transição, métricas e backtest. |
| [Kelsen Henrique Rolim dos Santos — *Classificação de textos de petições jurídicas com base em técnicas de Processamento de Línguas Naturais*](https://drive.google.com/open?id=18cF8CgyZhVQ9pX5CuBausalRAqBvVywP) | Alta: PLN aplicado, documento real, baseline clássico versus BERT, fine-tuning e privacidade documental. | PDF público, 114 páginas, lido integralmente, incluindo apêndices textuais. | Ficha e matriz; referência para dados reais, deduplicação, validação, análise qualitativa e disponibilização de artefatos. |
| [Geraldo Nunes Corrêa — *Previsão de evasão de estudantes que preserva a privacidade usando redes de informação heterogêneas*](https://drive.google.com/open?id=1UFuIzAnu3ttTKYHpRMGa2i6Dz5AAWiXb) | Média: privacidade e ML aplicado, mas tarefa e modalidade distintas. | PDF público acessível; não lido neste recorte. | Somente metadado; não sustenta afirmação sobre método, métricas ou resultados. |
| [Priscilla Nascimento Santos — *Desenvolvimento de um ChatBot para aprimorar o atendimento ao cliente em Redes Sociais*](https://drive.google.com/open?id=115K0q3pAi_e7cvi_KA8gJhyWnuYAE3ry) | Média/alta: chatbot e NLP aplicado, sem evidência de cascata pelo título. | PDF público acessível; não lido neste recorte. | Somente metadado; possível leitura futura se o escopo voltar a chatbots. |
| [Yawri Dahomey Carr Quiros — *Natural Language Processing in the legal domain: Judgment Prediction under article 8 of the ECtHR*](https://drive.google.com/open?id=1yKE5Xy0BjitHTW5e1_EXrHxWQEr-JeL4) | Alta: PLN documental aplicado e avaliação preditiva; domínio distinto. | PDF público acessível; não lido porque Kelsen foi escolhido como o terceiro trabalho de PLN. | Somente metadado; não usado para avaliar resultados ou rigor. |

#### Ficha ampliada — Ygor Jorge Gazola (2023)

- **Problema e objetivo:** reduzir mensagens de fallback de chatbots por meio de classificação do assunto, recuperação de contexto e uso da API do ChatGPT para responder a tópicos não treinados (Resumo, p. 7; Introdução, p. 19; proposta, pp. 25–27).
- **Fundamentação:** Rasa, classificação de texto com CNN e LSTM e noções gerais de LLM/ChatGPT (pp. 21–22).
- **Dados e método efetivamente avaliados:** títulos de notícias da Folha/UOL, tokenização, padding até 250 tokens, rótulos one-hot e divisão treino/validação/teste; CNN com RMSprop e LSTM com Adam (pp. 25–30). A quantidade de amostras e a distribuição dos splits não são informadas na camada textual consultada.
- **Experimento e métricas:** comparação CNN×LSTM por Jaccard, F1 e curvas ROC/AUC (pp. 29–33). O uso de AUC é descrito por classe em cenário multiclasse, mas a agregação não é suficientemente detalhada.
- **Resultados:** Jaccard/F1 de 0,505 para CNN e 0,675 para LSTM; o autor prefere LSTM (p. 31).
- **Conclusão e limitação decisiva:** por falta de dados e ambiente real, a integração completa chatbot–banco–ChatGPT e a redução real de fallback não foram avaliadas; o experimento concentrou-se no classificador, deixando a arquitetura para trabalho futuro (Introdução, p. 19; Conclusão, p. 35).
- **Lição para o TCC atual:** construir a cascata não basta. Se o desfecho central é qualidade/custo/egress do roteamento, o sistema ponta a ponta precisa ser executado e comparado; avaliar somente o SLM ou classificador repetiria a principal lacuna de Ygor.

#### Ficha ampliada — Guilherme Rodrigues Barbazza (2023)

- **Problema e hipótese:** detectar textos sintéticos quando uma nova geração de modelo altera a distribuição; hipótese de que classificadores offline degradam e de que modelos clássicos incrementais podem se adaptar rapidamente (Resumo, p. 7; seção 1.1, pp. 19–20; Conclusão, p. 51).
- **Fundamentação e trabalhos relacionados:** normalização, TF-IDF, Word2Vec, GloVe, classificadores incrementais, Transformers/RoBERTa, métricas e concept drift (pp. 21–34).
- **Dados:** textos humanos do WebText e textos gerados por GPT-2 de 117M e 1.542M parâmetros; partições distintas para treino, validação, teste e aprendizado incremental são documentadas nas Tabelas 1–2 (pp. 35–37).
- **Método:** regressão logística como baseline; Passive Aggressive, SGD e Gaussian NB com representações distintas; RoBERTa como estado da arte; otimização de hiperparâmetros; 10.000 amostras no aprendizado incremental em 20 épocas de 500 (pp. 35–41).
- **Experimento e métricas:** F1 primária, acurácia, precisão, recall e matrizes de confusão; cenário inicial, transição para modelo gerador maior, atualização online, retreino completo de RoBERTa e backtest no cenário anterior (pp. 43–50).
- **Resultados:** no cenário inicial, Passive Aggressive/TF-IDF e RoBERTa atingem F1 0,85; na transição, há queda média de 12,5% nos não neurais e RoBERTa cai 11,76%. Após atualização, RoBERTa vai de 0,75 a 0,78, Passive Aggressive de 0,73 a 0,75, SGD de 0,73 a 0,74 e Gaussian NB permanece 0,69. O backtest revela esquecimento: Passive Aggressive cai de 0,85 para 0,80 e SGD de 0,83 para 0,82 no cenário antigo (pp. 43–48).
- **Limitações/conclusão:** recupera apenas parte do desempenho; quantidade de dados e capacidade computacional limitaram RoBERTa; recomenda modelos neurais e refinamento futuros (pp. 51–52). Não apresenta IC, repetição por seed ou teste de significância.
- **Lição para o TCC atual:** separar calibração/teste, incluir baseline competitivo, medir drift e executar backtest são padrões diretamente transferíveis. Um retrain OCR-específico também deve provar ganho no domínio-alvo sem degradar casos já cobertos.

#### Ficha ampliada — Kelsen Henrique Rolim dos Santos (2023)

- **Problema e hipótese:** automatizar classificação de petições reais por Tipo e Assunto; testar se técnicas tradicionais podem ser eficazes, se BERT sempre supera Bag of Words e se mais exemplos implicam melhor classe (Resumo, p. 9; seção 1.2, p. 27; Conclusão, p. 71).
- **Fundamentação/trabalhos relacionados:** PLN, representações, TF-IDF, Word2Vec, Transformers/BERT/GPT, métricas e domínio jurídico (pp. 29–42).
- **Dados:** cerca de 350 mil petições produzidas na Defensoria Pública de Rondônia/SOLAR. O trabalho examina desbalanceamento e identifica repetição exata de conteúdo; a Tabela 1 registra os quinze documentos mais repetidos (pp. 44–47).
- **Método:** limpeza, Bag of Words com validação cruzada e GridSearchCV, comparação de classificadores, fine-tuning de diferentes BERTs, logs em TensorBoard e conjunto inédito para validação final (pp. 43–60).
- **Métricas:** acurácia, precisão, cobertura/recall e F1 média/ponderada, com resultados por classe e matrizes de confusão nos apêndices (pp. 36–39, 61–67 e 81–106).
- **Resultados:** Tipo alcança acurácia 97,2% e F1 média 91,2%; Assunto alcança acurácia 89,6% e F1 média 83,8%. Bag of Words é superior para Tipo e BERT para Assunto; BERT sem ajuste tem desempenho quase nulo na validação descrita (pp. 66–71).
- **Análise qualitativa:** demonstra que rótulos de usuários e taxonomia de governança podem ser ambíguos; algumas “falhas” refletem classes equivalentes ou gênero/subespécie. Para Assunto, certos documentos não contêm evidência semântica suficiente (pp. 68–69).
- **Conclusão/reprodutibilidade:** quatro modelos, códigos e modelos foram publicados; conclusões retomam explicitamente as hipóteses, inclusive uma não confirmada (pp. 71–72). Faltam IC/testes de significância e a mera repetição identificada não demonstra por si só split agrupado sem leakage.
- **Lição para o TCC atual:** qualidade do gold e suficiência de evidência no documento são parte do problema, não ruído descartável. O OCR/LLM não deve ser penalizado por um rótulo incoerente nem autorizado a inventar campo cuja evidência não existe.

#### Segunda matriz — régua ampliada da turma

| Critério | Ygor — fallback | Guilherme — detecção incremental | Kelsen — PLN jurídico | TCC atual: estado e condição para atingir a régua |
|---|---|---|---|---|
| Completude | Parcial: fecha CNN×LSTM, mas não testa a arquitetura de fallback que dá título ao trabalho. | Completa: hipótese, cenários, atualização, backtest e conclusão. | Completa: problema real, dois paradigmas, validação, análise qualitativa e conclusão. | **Abaixo** hoje. Deve executar R/B/C/D/L ponta a ponta; não basta avaliar C isoladamente. |
| Método | Split e modelos descritos, porém pouca informação amostral e integração não avaliada. | Protocolo coerente com drift, baseline e conjuntos por etapa. | Pipeline detalhado, busca de hiperparâmetros e conjunto inédito; risco residual de duplicação/leakage precisa cautela. | **Potencialmente acima após execução** se modalidade, splits agrupados, calibração e regras forem congelados. |
| Experimento | Compara classificadores auxiliares, não mede redução de fallback. | Simula mudança de geração, atualiza, retreina e faz backtest. | Compara Bag of Words e BERT em duas tarefas e examina erros. | Deve incluir ablações, LLM-only e failure modes. Sem isso, fica abaixo de Guilherme/Kelsen e repete Ygor. |
| Métricas/estatística | Jaccard/F1/AUC; sem IC, significância e detalhes de agregação. | F1 primária, acurácia, precisão, recall, matrizes; sem IC/seeds. | Métricas gerais/por classe e matrizes; sem IC/significância. | **Potencialmente acima** com métrica primária semântica, IC pareado, margem/poder e clusters; hoje **abaixo** por ausência de resultado. |
| Conclusão | Honesta sobre falta do ambiente, mas não demonstra a proposta central. | Retoma hipóteses e quantifica recuperação e esquecimento. | Retoma hipóteses, inclusive não confirmação, e limita a inferência ao domínio. | Hoje **abaixo**. Pode ficar **próximo/equivalente ou acima** se concluir pelo que os dados mostram, inclusive resultado negativo. |

#### Novas perguntas de banca derivadas da régua de fallback e PLN

1. O título e a pergunta prometem avaliar a cascata inteira ou, como em Ygor, o experimento terminará avaliando apenas o classificador/SLM auxiliar?
2. Qual métrica demonstra redução de fallback com manutenção de qualidade, e não apenas maior número de respostas?
3. Um fallback que responde com JSON válido, mas semanticamente errado, conta como sucesso ou falso aceite?
4. Como o trabalho separa ganho do roteador, ganho do QLoRA e ganho do LLM externo?
5. Onde está o equivalente ao cenário de transição e ao backtest de Guilherme para template novo e para casos antigos após o retrain?
6. O adapter OCR-específico melhora templates novos sem degradar os já vistos, e essa diferença tem IC?
7. Por que o baseline clássico/regras não pode superar o modelo maior em campos estruturais simples, como ocorreu com Bag of Words para Tipo em Kelsen?
8. O gold contém ambiguidades de taxonomia ou rótulos humanos inconsistentes semelhantes às encontradas nas petições de Kelsen?
9. Quando o recibo não contém evidência do campo, a métrica penaliza corretamente ausência, revisão ou alucinação?
10. Duplicatas e documentos quase idênticos foram mantidos no mesmo grupo de split, ou a aparente qualidade decorre de leakage?
11. O conjunto de validação foi usado para escolher prompt, schema, adapter e limiar tantas vezes que deixou de ser validação independente?
12. Quais artefatos públicos ou auditáveis permitirão reproduzir o resultado sem publicar PII?

#### Veredito atualizado com a amostra ampliada

**Estado atual:** permanece abaixo dos trabalhos completos mais rigorosos da amostra selecionada, especialmente Guilherme e Kelsen, em completude, evidência e fechamento de hipótese. A comparação com Ygor reforça o risco central: uma arquitetura de fallback pode ser relevante e ainda assim não ser empiricamente avaliada. O TCC atual não deve declarar a cascata eficaz se executar apenas componentes isolados.

**Potencial após correções:** pode atingir ou superar a régua de um TCC/MBA aplicado selecionado em desenho comparativo, estatística, rastreabilidade, custo e análise de transferência externa, desde que cumpra os gates deste documento. Para ficar acima de Guilherme em método, precisa de baseline completo, cenário de novidade, calibração e backtest; para ficar acima de Kelsen em qualidade de evidência, precisa de massa real autorizada, gold auditável, deduplicação/split agrupado, análise qualitativa de erros e artefatos reproduzíveis. Isso continua sendo comparação com monografias de especialização selecionadas, não equivalência automática a mestrado acadêmico.

### Auditoria final: o que continuaria sem resposta se o plano atual fosse executado literalmente

“Coberto” significa que o plano já contém uma resposta metodológica verificável; código planejado, por si só, não é evidência de resultado. “Pendente” inclui decisões, protocolos ou execução ainda inexistentes. A auditoria usa a spec e o plano de implementação datados de 12 de agosto de 2026, a comparação USP e o preflight.

| Requisito/questão | Como o plano atual responde | Evidência necessária | Estado | Ação concreta |
|---|---|---|---|---|
| Braço LLM-only sobre todo o teste | Prevê somente R/B/C/D e chama API apenas no D selecionado. | Resultado L por todos os `document_id`, mesmo schema e política de falha. | **pendente** | Adicionar braço L antes do runner e do congelamento do teste. |
| Comparabilidade de modalidade | B/C recebem imagem+OCR; fallback recebe texto OCR. | Comparação primária com entrada equivalente ou ablações declaradas. | **pendente** | Orientador escolher L textual ou multimodal e definir análise primária/secundária. |
| Runner batch, manifest e retomada | Plano original parte de CLI por imagem e resumo, sem desenho completo do corpus. | Matriz única documento×braço, idempotência e resume testados. | **pendente** | Inserir tarefa específica de batch runner após congelar manifesto e splits. |
| População primária | Spec inclui recibos, notas/faturas e comprovantes. | Critério de inclusão/exclusão e contagem por tipo. | **pendente** | Fixar recibos como população confirmatória; demais tipos exploratórios. |
| Gold humano | Plano menciona métricas “com gold”, sem protocolo de anotação. | Manual, dupla anotação cega, adjudicação e concordância. | **pendente** | Adotar protocolo metodológico criado nesta fase antes da coleta oficial. |
| Proveniência/licença/PII | Preflight inventaria dados; plano não exige manifest por documento. | Fonte, permissão, hash, elegibilidade por uso e tratamento de PII. | **pendente** | Nenhuma imagem entra em piloto/estudo sem registro completo e revisão humana. |
| Splits sem leakage | Não há `model_val`, `router_calibration`, `pilot` e `final_test` agrupados. | Split reproduzível por `merchant_id`/`template_id`, relatório de interseções vazio. | **pendente** | Implementar especificação de splits antes de treino/calibração. |
| Métrica primária e “próximo” | Prevê F1 por campo e exact accuracy, sem hierarquia, margem ou IC. | Métrica primária, Δ justificado, poder e análise pareada. | **pendente** | Congelar definições; manter Δ e tamanho amostral como decisão do orientador. |
| Falhas no denominador | Envelopes preservam erros, mas a regra estatística não estava explícita. | Relatório com failures/OOM/timeouts por braço incluídos no N. | **coberto documentalmente nesta fase** | Implementação futura deve testar denominador e proibir complete-case silencioso. |
| Roteador calibrado | Spec reconhece score heurístico; plano fixa limiar operacional. | Calibration split, risk–coverage, false accept e comparação same-budget. | **pendente** | Manter nome “heurístico” até executar protocolo de calibração sem usar teste. |
| Casos irrecuperáveis | Plano envia OCR ruim ao LLM textual e depois revisão humana. | Detecção de perda de evidência e rota re-OCR/revisão. | **pendente** | Incluir estado `insufficient_evidence` e impedir fallback textual como reparo. |
| Adapter legado | Plano o trata como braço C principal. | Linhagem, corpus OCR-específico ou classificação explícita de viabilidade. | **pendente** | Decidir retrain OCR-específico ou rotular C-legado como exploratório. |
| Robustez/drift/backtest | Testes focam contrato; não há protocolo de template novo e regressão. | Resultados separados conhecido/não visto e backtest após ajuste. | **pendente** | Adicionar estratos e regressão, inspirados na régua de Guilherme/Kelsen. |
| LGPD/egress | Spec reconhece variáveis, cloud e retenção; papéis/base legal não estão aprovados. | Política autorizada, agentes, região/provedor, retenção e allowlist. | **pendente** | Bloquear coleta oficial e API até decisão institucional/orientador. |
| `no_external_transfer_rate` | Plano usa exposição externa/payload, mas não fixa o nome/denominador. | Contagem de documentos sem qualquer egress sobre todos os elegíveis. | **coberto documentalmente nesta fase** | Incorporar nome e fórmula aos contratos futuros. |
| Energia/TCO | Plano define NVML/estimativa e três perfis. | Medição real, tarifa/data, amortização e custo por documento correto. | **pendente** | Executar somente após protocolo e carga congelados; não inferir antes. |
| Reprodutibilidade | Há configs, hashes e telemetria planejados. | Artefatos reais, versões e execução repetida. | **pendente** | Congelar manifestos e versões; cobertura só após evidência. |
| Generalização para toda documentação | O escopo original é amplo. | Teste representativo por tipo documental. | **fora de escopo** da análise primária | Limitar conclusão a recibos e rotular extensão como futura/exploratória. |
| Conformidade jurídica definitiva | Plano técnico reduz egress, mas não realiza parecer jurídico. | Avaliação competente e documentação institucional. | **fora de escopo** do experimento técnico | Não alegar conformidade; registrar controles e decisões de governança. |

## Decisões mínimas antes da implementação definitiva

1. Adicionar braço A/L LLM-only em todo o conjunto de teste.
2. Escolher modalidade comparável entre braços ou formalizar ablações separadas.
3. Restringir a população primária a recibos.
4. Aprovar protocolo de dados, licença, proveniência, deduplicação, gold, anotação e splits por grupo.
5. Definir métrica primária, normalização, margem, IC/teste e poder/tamanho amostral.
6. Reservar split de calibração e denominar o roteador como heurístico até calibrá-lo.
7. Aprovar política LGPD/egress, agentes, retenção, minimização e provedores elegíveis.
8. Decidir entre retrain OCR-específico e classificação explícita do adapter atual como legado de viabilidade.
9. Projetar batch runner por manifest com idempotência, resume e saída documento×braço.
10. Congelar versões, schemas, prompts, retries, hardware e protocolos de latência, energia e custo.

## Perguntas resolvíveis por redação ou documentação

- Formular pergunta primária, contribuições e limites de novidade.
- Distinguir TCC/MBA aplicado de mestrado acadêmico.
- Harmonizar nomes e braços entre DOCX, spec e plano, sem alterar a história experimental.
- Trocar “soberania” por “redução de transferência externa e maior controle operacional local”.
- Renomear a métrica para `no_external_transfer_rate`.
- Definir contratos, schema, opcionalidade, `Decimal`, arredondamento e normalização.
- Documentar papéis, fluxos, retenção, regiões/provedores, política de retries e campos de logs.
- Fixar fronteiras de custo marginal, TCO e cenários de infraestrutura.
- Classificar fontes como revisadas por pares, preprints/industriais, position papers ou casos comerciais.
- Explicitar ameaças à validade e não extrapolar para notas/comprovantes se a amostra primária for de recibos.

Esses itens só são “resolvíveis por documentação” quando a decisão subjacente existe e é verdadeira; redação não pode fabricar autorização, dataset, calibração ou resultado.

## Perguntas que exigem evidência experimental

- Qualidade de R, B, C, D e L no mesmo teste.
- Efeito incremental do QLoRA e da cascata.
- Não inferioridade/equivalência do SLM frente ao LLM.
- Risk–coverage, falsos aceites e escalonamentos desnecessários.
- Generalização para templates e estabelecimentos não vistos.
- Robustez a OCR ruim, ambiguidade, injection, contexto longo, falhas de GPU e API.
- Latência cold/warm, throughput, VRAM, energia e disponibilidade.
- Custo observado por braço, por documento, por documento correto e por cenário.
- `no_external_transfer_rate` e volume efetivamente enviado ao fallback.
- Tempo/custo de revisão humana e recoverability por re-OCR.
- Eficiência amostral, estabilidade por seed e integridade do adapter OCR-específico.

## Sequência recomendada de fechamento

### Gate 0 — governança e pergunta

**Não iniciar coleta oficial antes de:** fixar população primária, pergunta, braço L, modalidade comparável, base legal/permissões, política de egress e classificação do adapter legado.

### Gate 1 — protocolo de dados e estatística

**Não iniciar anotação em escala antes de:** concluir manifest, manual de anotação, dupla anotação/adjudicação, deduplicação, splits agrupados, métrica primária, margem e cálculo de poder. Fazer apenas piloto operacional separado do teste.

### Gate 2 — infraestrutura experimental

**Não executar teste oficial antes de:** implementar e validar runner batch idempotente, schema/normalizador, logs seguros, contratos por braço, tratamento de falhas, congelamento de versões e conjunto de calibração isolado.

### Gate 3 — treino e calibração

Treinar OCR-específico somente com dados elegíveis; registrar config, hashes, métricas, tempo, VRAM, energia e custo. Calibrar o roteador sem tocar no teste. Se usar cloud elástica, baixar somente adapter, configuração e métricas não elimina a exposição nem as obrigações sobre os dados enviados.

### Gate 4 — execução cega

Executar todos os braços sobre o teste congelado; preservar failures/OOM/timeouts no denominador; não ajustar prompts, regras ou limiar após observar os resultados. Mudanças exigem nova versão e novo teste.

### Gate 5 — análise e conclusão

Aplicar análise pareada, IC e clusterização previstos; separar confirmatório de exploratório; calcular qualidade, custo, energia, revisão humana e transferência externa. Somente então escrever Desenvolvimento, Resultados, Discussão e Conclusão, inclusive se as hipóteses falharem.

## Síntese final para decisão

O projeto pode superar o rigor metodológico observável nos TCCs de referência em estatística, rastreabilidade, comparação de baselines e análise econômico-operacional. Hoje, porém, está abaixo deles em completude e validade das conclusões porque ainda não há resultado e porque os principais controles comparativos não foram fechados. A prioridade correta não é implementar mais componentes: é tornar a comparação identificável, autorizada, reprodutível e falsificável.
