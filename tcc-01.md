





UNIVERSIDADE DE SÃO PAULO
Instituto de Ciências Matemáticas e de Computação















































USP - São Carlos
2026



Neilton Rocha da Silva






Arquiteturas modulares de linguagem: eficiência operacional e viabilidade econômica na transição de LLMs para Small language models em ambientes corporativos / acadêmicos.



Trabalho de conclusão de curso apresentado ao Departamento de Ciências de Computação do Instituto de Ciências Matemáticas e de Computação, Universidade de São Paulo - ICMC/USP, como parte dos requisitos para obtenção do título de Especialista em Inteligência Artificial e Big Data.

Área de concentração: Inteligência Artificial
					
						Orientador: Prof. Dr. Alfredo Colenci Neto







USP - São Carlos
2026

RESUMO
SILVA, N. R.  Estudo sobre a eficiência operacional e viabilidade econômica na transição de LLMs para Small language models em ambientes corporativos / acadêmicos.   2026.  23 f.  Trabalho de Conclusão de Curso (MBA em Inteligência Artificial e Big Data) – Instituto de Ciências Matemáticas e de Computação, Universidade de São Paulo, São Carlos, 2026.

A crescente adoção de large language models (LLMs) em ambientes corporativos evidencia limitações relacionadas a custo computacional, latência e exposição de dados sensíveis a provedores externos. O presente trabalho investiga em que medida arquiteturas modulares baseadas em small language models (SLMs), na faixa de 1 a 7 bilhões de parâmetros, constituem uma alternativa viável aos grandes modelos fundacionais em tarefas específicas de processamento de linguagem natural, considerando técnicas de otimização como QLoRA e o paradigma de cascatas de modelos com roteamento inteligente. A análise fundamenta-se em evidências empíricas de que a qualidade dos dados de treinamento supera a escala de parâmetros como determinante de desempenho, e de que a interposição de modelos compactos em pipelines orquestrados pode reduzir custos operacionais em até 98% sem degradação mensurável de qualidade. O objetivo é estabelecer critérios técnicos e econômicos para orientar decisões de arquitetura de IA em contextos corporativos regulados, com atenção aos requisitos de conformidade impostos pela LGPD e pelo GDPR.

Palavras-chave: small language models; large language models; arquiteturas modulares; cascatas de modelos; QLoRA; processamento de linguagem natural.





ABSTRACT
SILVA, N. R. Study on the operational efficiency and economic feasibility of transitioning from LLMs to Small Language Models in corporate and academic environments. 2026. 23 p. Final Course Project (MBA in Artificial Intelligence and Big Data) – Institute of Mathematical and Computer Sciences, University of São Paulo, São Carlos, 2026.
The increasing adoption of Large Language Models (LLMs) in corporate environments highlights limitations related to computational cost, latency, and the exposure of sensitive data to external providers. This paper investigates to what extent modular architectures based on Small Language Models (SLMs) in the 1 to 7 billion parameter range constitute a viable alternative to large foundational models for specific Natural Language Processing (NLP) tasks. The study considers optimization techniques such as QLoRA and the paradigm of model cascades with intelligent routing. The analysis is grounded in empirical evidence suggesting that training data quality outweighs parameter scale as a determinant of performance, and that the interposition of compact models within orchestrated pipelines can reduce operational costs by up to 98% without measurable quality degradation. The objective is to establish technical and economic criteria to guide AI architecture decisions in regulated corporate contexts, with a focus on compliance requirements imposed by LGPD and GDPR.
Keywords: small language models; large language models; modular architectures; model cascades; QLoRA; natural language processing.



SUMÁRIO

1 INTRODUÇÃO	7
1.1	Contextualização	7
1.2	Justificativa e motivação 	8
1.3	Questão de pesquisa e objetivos	8
2	FUNDAMENTAÇÃO TEÓRICA
      2.1 Inteligência Artificial Generativa 
      2.2.2 Modelos de Pesos Abertos 
      2.3 Small Language Models (SLMs)
      2.4 Arquiteturas Modulares e Técnicas de Otimização 
      2.4.1 Fine-tuning e QLoRA 
      2.4.2 Cascatas de Modelos e Roteamento Inteligente
      2.5 Trade-offs entre LLMs e SLMs: síntese comparativa	26
3 METODOLOGIA 
4 DESENVOLVIMENTO 
5 CONCLUSÃO E CONSIDERAÇÕES FINAIS 
REFERÊNCIAS
	



1 INTRODUÇÃO
Contextualização
O desenvolvimento da inteligência artificial entrou em uma fase de maturidade onde a eficiência substituiu a escala bruta como métrica primária de inovação. A emergência dos Large Language Models (LLMs), consolidada pelo paradigma do GPT-3 (BROWN et al., 2020), estabeleceu um patamar de capacidade linguística, mas impôs barreiras de infraestrutura quase intransponíveis. Contudo, o cenário de 2025-2026 marca a transição para o smart data paradigm (SHAH et al., 2026), onde a qualidade e a curadoria dos dados permitem que modelos compactos alcancem desempenho superior em domínios específicos.
Estudos recentes sugerem que arquiteturas na faixa de 1 a 7 bilhões de parâmetros, quando otimizadas via técnicas de compressão de atenção e hardware-aware co-design (ZHAO et al., 2025), podem superar a capacidade de raciocínio de modelos significativamente maiores em benchmarks específicos de domínio. Essa evidência impõe uma reavaliação do design de sistemas de IA, especialmente em contextos corporativos onde o vetor de decisão é balizado pelo equilíbrio entre desempenho, soberania de dados e custo operacional.
No cenário brasileiro e global, organizações de todos os portes enfrentam o desafio de integrar capacidades avançadas de processamento de linguagem natural a seus fluxos operacionais sem comprometer requisitos de conformidade com legislações de proteção de dados, como a Lei Geral de Proteção de Dados Pessoais (LGPD, Lei nº 13.709/2018) ou o Regulamento Geral sobre a Proteção de Dados (GDPR, Regulamento UE 2016/679). A dependência de APIs proprietárias hospedadas em nuvens públicas, característica do consumo de LLMs como serviço, cria um vetor de exposição regulatória que muitas organizações não estão em posição de absorver (PINHEIRO, 2018; VOIGT; BUSSCHE, 2017).
É nessa interseção, entre a maturidade dos modelos de linguagem, as limitações práticas de sua implantação em larga escala e o surgimento de arquiteturas alternativas eficientes, que o presente trabalho se insere.

Justificativa e motivação
A hipótese central deste estudo parte de uma observação prática: arquiteturas modulares baseadas em Small Language Models (SLMs) tendem a funcionar melhor em cenários de alta especialização. Em vez de concentrar toda a capacidade em um único modelo, a proposta segue a lógica de Ecossistemas Híbridos de IA (SHAH et al., 2026), onde modelos menores assumem tarefas bem definidas, como categorização, estruturação e filtragem. Modelos maiores continuam relevantes, mas entram apenas quando a ambiguidade realmente exige.
Essa forma de organizar o sistema não surge por acaso. Ela acompanha o que já vem sendo explorado em arquiteturas como Mixture-of-Experts (MoE) e mecanismos de atenção latente (MLA), como no DeepSeek-V3 (ZHAO et al., 2025). Nesses casos, a inteligência deixa de ser tratada como algo centralizado e passa a ser distribuída. Na prática, isso tende a se traduzir em melhor uso de recursos, menor latência e redução de custo de inferência, embora os ganhos observados variem conforme a natureza da tarefa e a qualidade do pipeline de orquestração.
No Brasil, e em outros contextos regulados, a discussão vai além da eficiência. A dependência de APIs proprietárias hospedadas fora do domínio da organização traz implicações que não são apenas técnicas. Existe um risco claro de lock-in tecnológico, além da perda de controle direto sobre os dados. Em determinados cenários, isso se torna um problema de governança. Por isso, a adoção de modelos locais começa a aparecer não só como alternativa, mas como requisito em alguns casos. A LGPD (BRASIL, 2018), em seus artigos 46 a 49, estabelece que os agentes de tratamento devem adotar medidas de segurança aptas a proteger os dados pessoais, o que inclui decisões sobre onde e como os dados são processados.
Quando se olha pelo lado econômico, o uso indiscriminado de modelos grandes para tarefas simples não se justifica. O trabalho FrugalGPT, de Chen, Zaharia e Zou (2023), indica que cascatas de modelos com etapas intermediárias mais leves conseguem reduzir custos de forma significativa, chegando a até 98% por cento nos cenários avaliados pelos autores, sem degradação estatisticamente significativa na qualidade das respostas finais dentro dos benchmarks testados. A Figura 1 ilustra o diagrama de cascata proposto no estudo, onde consultas são roteadas dinamicamente entre modelos de custo crescente com base na confiança estimada da resposta.
Do ponto de vista científico, este trabalho se apoia na ideia de que curadoria pesa mais do que escala. A eficácia dos SLMs não vem apenas do ajuste fino, mas do processo de destilação de conhecimento. Modelos maiores são usados para gerar e filtrar dados sintéticos de alta qualidade, que depois são utilizados no treinamento de modelos menores. Com isso, esses modelos conseguem absorver padrões de raciocínio e estrutura e operar de forma especializada após o fine-tuning, como discutido em abordagens de expert-parallelism (ZHAO et al., 2025).
Na parte técnica, a validação proposta inclui a mensuração da taxa de adesão ao esquema, que mede a capacidade dos modelos de gerar saídas estruturadas válidas em JSON. É uma métrica direta, fácil de verificar, e especialmente relevante em aplicações que dependem de consistência sintática para integração com sistemas. Isso permite comparar, de forma objetiva, o comportamento de modelos especializados e generalistas.
A motivação prática do estudo é estabelecer critérios claros para tomada de decisão em arquitetura de IA. O objetivo é entender em que situações o uso de SLMs oferece vantagens reais e quando o uso de LLMs ainda faz mais sentido.

Questão de pesquisa e objetivos
A partir do contexto e da justificativa apresentados, esta pesquisa organiza-se em torno da seguinte questão central: em que medida a adoção de arquiteturas modulares baseadas em small language models consegue substituir eficazmente os grandes modelos fundacionais em tarefas de raciocínio específicas, superando as restrições de latência, custo e privacidade inerentes ao processamento em nuvens públicas?
Para tornar essa questão verificável, ela é estreitada na seguinte hipótese central, formulada de modo falsificável (H1): em tarefas corporativas de saída estruturada, especificamente a geração de conteúdo otimizado para mecanismos de busca e a estruturação de dados provenientes de reconhecimento óptico de caracteres, uma arquitetura modular composta por um small language model de três bilhões de parâmetros, ajustado por QLoRA e operado em cascata com roteamento por confiança, alcança qualidade estatisticamente equivalente à de um large language model de fronteira, a um custo total igual ou inferior a trinta por cento e com latência local de percentil noventa e cinco abaixo de um segundo na maioria das consultas não escaladas. A confirmação da hipótese exige a satisfação simultânea dos quatro critérios; sua refutação, em qualquer deles, delimita as condições sob as quais o large language model permanece necessário, o que constitui em si um resultado de interesse para o framework de decisão proposto.
Para operacionalizar essa investigação, foram formuladas as seguintes questões de pesquisa:
Q1: Quais são os critérios técnicos e econômicos que determinam a viabilidade de substituição de LLMs por SLMs em tarefas de processamento de linguagem natural específicas?
Q2: Em que medida arquiteturas modulares com cascatas de modelos conseguem reproduzir o desempenho de LLMs de grande escala com menor custo operacional?
Q3: Quais técnicas de adaptação e otimização, como fine-tuning, QLoRA e roteamento inteligente, ampliam o desempenho dos SLMs em domínios específicos?
O objetivo geral deste trabalho é produzir uma análise comparativa de desempenho e viabilidade econômica entre SLMs e LLMs, estabelecendo diretrizes práticas para a adoção de arquiteturas de inteligência artificial modulares em contextos corporativos. Como objetivos específicos, o trabalho propõe: (i) identificar os benchmarks de desempenho relevantes para comparação entre modelos de diferentes escalas; (ii) avaliar o impacto de técnicas de otimização no desempenho de SLMs; (iii) modelar a estrutura de custos associada a cada abordagem arquitetural; e (iv) propor critérios de seleção de arquitetura baseados em requisitos de negócio.
Para fins de operacionalização, este trabalho adota as seguintes definições. Eficiência refere-se à relação entre a qualidade da saída produzida e o custo computacional necessário para produzi-la, medida em termos de custo por consulta (USD/1M tokens) e latência (tempo de resposta em milissegundos). Viabilidade econômica é avaliada pela comparação do custo total de propriedade (TCO) entre arquiteturas, incluindo custos de inferência, fine-tuning, infraestrutura e manutenção operacional. Desempenho é mensurado pela taxa de adesão ao esquema (capacidade de gerar saídas JSON estruturadas válidas) e, complementarmente, por benchmarks padronizados como MMLU (HENDRYCKS et al., 2021), HellaSwag (ZELLERS et al., 2019) e HumanEval (CHEN et al., 2021). Soberania de dados refere-se à capacidade da organização de manter o processamento de dados sensíveis dentro de seu perímetro de controle, sem transferência a provedores externos.
O restante deste trabalho está organizado da seguinte forma. O Capítulo II apresenta a fundamentação teórica, cobrindo os conceitos de inteligência artificial generativa, as categorias de modelos de linguagem (LLMs e SLMs), as técnicas de otimização relevantes e uma síntese comparativa das abordagens. O Capítulo III descreve a metodologia adotada, incluindo os critérios de seleção de modelos, os benchmarks utilizados e o desenho experimental. O Capítulo IV apresenta o desenvolvimento do trabalho e a análise dos resultados obtidos. O Capítulo V encerra com as conclusões e considerações finais, discutindo as implicações práticas dos achados e as direções para trabalhos futuros.

FUNDAMENTAÇÃO TEÓRICA
2.1 Inteligência Artificial Generativa
A inteligência artificial generativa constitui o segmento da IA dedicado à criação de conteúdo original (texto, código, imagens, áudio e vídeo) a partir de padrões aprendidos em vastos conjuntos de dados. Sua base arquitetural é o modelo transformer, introduzido por Vaswani et al. (2017) no artigo Attention Is All You Need, que propôs um mecanismo de autoatenção capaz de modelar dependências de longo alcance em sequências de texto sem a necessidade de redes neurais recorrentes. Essa inovação representou uma ruptura com os paradigmas anteriores de processamento sequencial e abriu caminho para o treinamento de modelos de escala sem precedentes.
O mecanismo de autoatenção opera atribuindo pesos variáveis à relevância de cada token em uma sequência em relação aos demais, permitindo ao modelo capturar contextos semânticos complexos de forma paralela e eficiente. Sobre essa fundação, os modelos de linguagem de grande escala foram escalados progressivamente, explorando a relação entre quantidade de parâmetros, volume de dados de treinamento e desempenho, relação que orientou a evolução da área e justificou investimentos crescentes em infraestrutura computacional.
Bommasani et al. (2021) introduziram o conceito de foundation models, modelos fundacionais treinados em larga escala sobre dados heterogêneos e posteriormente adaptados a tarefas específicas por meio de fine-tuning. Esse paradigma transformou a forma como a inteligência artificial é desenvolvida e implantada: em vez de treinar modelos do zero para cada aplicação, organizações passaram a partir de uma base pré-treinada e a realizar ajustes para domínios específicos. Tal abordagem reduziu a barreira de entrada para a adoção de IA de alto desempenho, ao mesmo tempo em que concentrou o poder computacional nas poucas organizações capazes de treinar modelos fundacionais de grande escala, criando uma assimetria estrutural que este trabalho busca, em parte, endereçar.
A partir dessa base comum, a IA generativa aplicada ao processamento de linguagem natural bifurcou-se em duas categorias arquiteturais distintas, diferenciadas pela escala de parâmetros, pelos requisitos de infraestrutura e pelo modelo de implantação. De um lado, os Large Language Models (LLMs), com dezenas a centenas de bilhões de parâmetros, consumidos predominantemente via APIs proprietárias em nuvens públicas. De outro, os Small Language Models (SLMs), na faixa de centenas de milhões a cerca de 7 bilhões de parâmetros, projetados para execução local ou em infraestrutura dedicada. Essa bifurcação não é meramente quantitativa. Ela implica diferenças qualitativas em custo operacional, latência, soberania de dados e adequação regulatória que constituem o eixo central de análise deste trabalho. As seções seguintes examinam cada uma dessas categorias em detalhe.
2.2 Large Language Models (LLMs)
Os large language models representam a categoria de modelos de linguagem caracterizada por arquiteturas transformer com bilhões a trilhões de parâmetros, treinados em corpus textuais de escala planetária. Seu marco inaugural na escala atual foi o GPT-3, publicado por Brown et al. (2020), com 175 bilhões de parâmetros, que demonstrou capacidades emergentes de raciocínio, tradução, sumarização e geração de código sem necessidade de fine-tuning específico, apenas a partir de poucos exemplos fornecidos no contexto da consulta, em uma abordagem denominada few-shot learning.
A característica mais relevante dos LLMs, e ao mesmo tempo sua principal limitação operacional, é a dependência de infraestrutura computacional massiva tanto no treinamento quanto na inferência. Um único forward pass em um modelo de dezenas de bilhões de parâmetros requer hardware especializado (GPUs ou TPUs de alto desempenho) e impõe latências que inviabilizam aplicações em tempo real sem infraestrutura dedicada. Essa dependência cria uma assimetria estrutural no mercado de IA: as capacidades mais avançadas estão disponíveis exclusivamente através de APIs proprietárias de grandes corporações tecnológicas, submetendo as organizações usuárias a riscos de lock-in, variação de preço e exposição de dados sensíveis a terceiros.
O ecossistema de LLMs pode ser categorizado em dois eixos complementares: por família de modelos e por modelo de distribuição. No eixo de distribuição, distinguem-se os modelos proprietários, acessíveis exclusivamente via APIs comerciais, sem acesso aos pesos ou à arquitetura interna, e os modelos de pesos abertos (open-weight), cujos parâmetros são disponibilizados publicamente sob licenças que variam de restritivas a permissivas, permitindo execução local, fine-tuning e, em certos casos, uso comercial irrestrito. Essa distinção é determinante para decisões de arquitetura em ambientes corporativos regulados, uma vez que o modelo de distribuição condiciona diretamente a soberania sobre os dados processados. As subseções seguintes examinam as principais famílias de LLMs em cada eixo.
2.2.1 Modelos Proprietários
GPT e família OpenAI. A família GPT (Generative Pre-trained Transformer) da OpenAI representa a linhagem mais influente de LLMs, tanto pelo desempenho quanto pelo impacto na percepção pública da inteligência artificial generativa. O GPT-3 (Brown et al., 2020) estabeleceu a viabilidade do few-shot learning em escala, enquanto o GPT-4, lançado em 2023, introduziu capacidades multimodais e desempenho comparável ao de especialistas em uma ampla gama de benchmarks profissionais. Em agosto de 2025, a OpenAI lançou o GPT-5, unificando capacidades de raciocínio avançado sob uma única linha de modelos, com desempenho de 94,6% no benchmark AIME 2025 (matemática) e 74,9% no SWE-bench Verified (programação). A evolução dessa família ilustra a trajetória de escala dominante na indústria: cada geração sucessiva multiplica parâmetros, dados e custo computacional em busca de ganhos adicionais de desempenho, aprofundando a dependência de infraestrutura proprietária e limitando a soberania computacional das organizações usuárias.
Gemini e família Google DeepMind. A família Gemini, desenvolvida pelo Google DeepMind, constitui a principal resposta do ecossistema Google à dominância da OpenAI. Diferencia-se pela arquitetura nativamente multimodal, capaz de processar texto, imagens, áudio e vídeo de forma integrada desde o treinamento, ao invés de adicionar capacidades multimodais por camadas posteriores. A série Gemini 2.5, disponibilizada em 2025, introduziu janelas de contexto de até 1 milhão de tokens, equivalente a aproximadamente 1.500 páginas de texto, permitindo o processamento de documentos extensos, bases de código e artigos de pesquisa em uma única consulta. Em novembro de 2025, o Google lançou a geração Gemini 3, cujo modelo Gemini 3 Flash superou o desempenho da geração anterior em 18 de 20 benchmarks com velocidade três vezes superior, alcançando 91,9% no GPQA Diamond (raciocínio) e 81% no MMMU-Pro (compreensão multimodal). A distribuição da família segue o modelo de acesso via API (Google AI Studio, Vertex AI) e integração com o ecossistema de produtos Google, mantendo o padrão proprietário de dependência de infraestrutura em nuvem.
Claude e família Anthropic. A Anthropic, fundada por ex-pesquisadores da OpenAI, desenvolveu a família Claude com ênfase em segurança, raciocínio e compreensão de contextos longos. O modelo opera sob o paradigma de Constitutional AI, uma abordagem de alinhamento que treina o modelo para seguir princípios éticos explícitos. A família Claude adota uma estrutura de três camadas, Haiku (velocidade), Sonnet (equilíbrio) e Opus (capacidade máxima), que permite às organizações selecionar o nível de desempenho adequado à complexidade de cada tarefa. A geração Claude 4, lançada em maio de 2025, trouxe avanços significativos em raciocínio e uso de ferramentas, seguida pelo Claude Sonnet 4.5 em setembro de 2025, que alcançou 77,2% no SWE-bench Verified, o maior resultado registrado para programação à época. A distribuição segue o modelo proprietário via API e interface de chat, sem disponibilização dos pesos do modelo.
Microsoft Copilot. O Microsoft Copilot representa a principal implementação comercial de LLMs em ambiente de produtividade corporativa, integrando modelos da família GPT ao ecossistema Microsoft 365. Sua arquitetura combina o poder generativo dos LLMs com recuperação de contexto organizacional em tempo real (e-mails, documentos, calendários e reuniões) através de uma camada de orquestração denominada Microsoft Graph. Esse modelo de integração ilustra o padrão dominante de implantação de LLMs em empresas: consumo via API com enriquecimento contextual, sem controle sobre os pesos do modelo ou sobre a infraestrutura de inferência, implicando dependência direta de provedores externos e exposição de dados corporativos a terceiros, o que coloca em questão sua viabilidade em setores regulados ou organizações com requisitos estritos de privacidade.
2.2.2 Modelos de pesos abertos
Em contraposição aos modelos proprietários, o ecossistema de modelos de pesos abertos (open-weight) experimentou uma aceleração sem precedentes entre 2024 e 2026, atingindo níveis de desempenho comparáveis aos dos modelos proprietários de fronteira em diversas tarefas. Essa convergência alterou fundamentalmente o cálculo econômico da adoção de LLMs, ao permitir que organizações executem modelos competitivos em infraestrutura própria, eliminando custos recorrentes de API e riscos de exposição de dados.
Llama e família Meta. A família Llama, desenvolvida pela Meta, consolidou-se como a referência do ecossistema de modelos abertos. A série Llama 4, lançada em abril de 2025, introduziu pela primeira vez a arquitetura Mixture-of-Experts (MoE) na linha Llama, com variantes que alcançam até 400 bilhões de parâmetros totais com apenas 17 bilhões ativos por token (variante Maverick), oferecendo desempenho competitivo com eficiência computacional significativamente superior a modelos densos de escala equivalente. A disponibilização sob a Meta Community License permite uso comercial com restrições limitadas, e o amplo suporte de ferramentas da comunidade (Ollama, vLLM, SGLang) facilita a implantação em ambientes corporativos.
DeepSeek. A família DeepSeek, desenvolvida pelo laboratório chinês homônimo, representou um dos marcos mais significativos de 2025 no ecossistema aberto. O modelo DeepSeek-R1 demonstrou capacidades de raciocínio comparáveis às do GPT-4 com custo de treinamento substancialmente inferior, alcançando 97,3% no benchmark MATH-500. A versão DeepSeek-V3.2, lançada em dezembro de 2025, integrou raciocínio encadeado (chain-of-thought) diretamente em fluxos de uso de ferramentas, e a variante Speciale atingiu desempenho de nível medalha de ouro em competições internacionais de matemática e programação (IMO 2025, IOI 2025, ICPC World Finals). A disponibilização sob licença MIT, a mais permissiva entre os modelos de fronteira, confere total liberdade para uso comercial, acadêmico e pessoal, posicionando a família como referência para organizações que buscam soberania total sobre seus modelos.
Mistral. A Mistral AI, fundada na França, distingue-se pela eficiência arquitetural de seus modelos. O Mistral 7B (Jiang et al., 2023) demonstrou que técnicas como grouped-query attention e sliding window attention permitem que modelos compactos processem contextos longos com eficiência superior à de modelos maiores convencionais. A família Mixtral expandiu essa abordagem para a arquitetura MoE, alcançando desempenho competitivo em até 141 bilhões de parâmetros com ativação parcial. Os modelos são disponibilizados sob licença Apache 2.0, inteiramente permissiva, e possuem suporte consolidado em plataformas de inferência de produção.
A distinção entre modelos proprietários e de pesos abertos é determinante para o argumento central deste trabalho. Enquanto os primeiros oferecem maior capacidade zero-shot e menor esforço de implantação inicial, impõem dependência estrutural de provedores externos, com implicações de custo recorrente, latência e conformidade regulatória. Os modelos abertos, por sua vez, viabilizam a execução on-premise e o fine-tuning especializado, porém exigem investimento em infraestrutura de inferência, equipe técnica para manutenção e atualização dos modelos, e governança interna sobre o ciclo de vida dos artefatos de IA. Essa análise de trade-offs constitui o enquadramento necessário para avaliar as arquiteturas modulares baseadas em SLMs que serão examinadas nas seções seguintes.
2.3 Small Language Models (SLMs)
Os small language models emergem como uma categoria arquitetural distinta, caracterizada por parâmetros na faixa de centenas de milhões a cerca de 7 bilhões, com foco em eficiência computacional sem sacrifício de desempenho em domínios específicos. A premissa fundamental que sustenta essa categoria é que a qualidade e a curadoria dos dados de treinamento têm maior impacto sobre o desempenho do modelo do que a mera escala de parâmetros, hipótese confirmada empiricamente por Li et al. (2023) com a família phi da Microsoft Research.
O modelo phi-1.5, com 1,3 bilhão de parâmetros, superou modelos cinco a dez vezes maiores em benchmarks de raciocínio matemático e linguístico ao ser treinado com dados de qualidade equivalente à de textos acadêmicos e livros didáticos, o que Li et al. (2023) denominam textbook quality. Essa evidência desafia a premissa de que a coleta indiscriminada de dados em larga escala é condição suficiente para alto desempenho, apontando para uma nova fronteira de pesquisa centrada na engenharia de dados como vetor primário de qualidade do modelo.
O modelo Mistral 7B (Jiang et al., 2023) reforça essa tese ao demonstrar que técnicas como grouped-query attention e sliding window attention permitem que modelos compactos processem contextos longos com eficiência superior à de modelos maiores convencionais. A disponibilidade desses modelos sob licenças abertas adiciona uma dimensão estratégica relevante: organizações podem executar inferência localmente, eliminando a exposição de dados a APIs externas e satisfazendo requisitos regulatórios de privacidade, inclusive os impostos pela LGPD no contexto brasileiro.
Em contextos corporativos onde a privacidade dos dados constitui um requisito não negociável, como sistemas financeiros, de saúde ou jurídicos, a possibilidade de implantar modelos on-premise com desempenho competitivo representa uma mudança de paradigma. A Samsung Semiconductor (2024) documenta essa tendência no contexto de dispositivos edge, onde a execução local de modelos compactos elimina a latência de rede e os riscos de exposição de dados inerentes ao processamento em nuvem, viabilizando aplicações de IA em ambientes de conectividade limitada ou restrita. É necessário, contudo, reconhecer as limitações inerentes a essa categoria. SLMs apresentam capacidade reduzida de generalização zero-shot quando comparados a modelos fundacionais de grande escala. Tarefas que exigem raciocínio sobre domínios não contemplados nos dados de fine-tuning tendem a produzir resultados significativamente inferiores. Além disso, a adoção de arquiteturas modulares baseadas em SLMs impõe custos operacionais que não são evidentes na comparação direta de custo por token: o esforço recorrente de curadoria de dados de treinamento, a engenharia de pipelines de orquestração, o monitoramento de falhas em cascata e a necessidade de reajuste periódico dos modelos à medida que o domínio evolui constituem investimentos contínuos que devem ser ponderados contra a simplicidade operacional do consumo de LLMs via API. A literatura disponível ainda carece de estudos longitudinais que quantifiquem esse custo total de propriedade em ambientes de produção reais.
2.4 Arquiteturas Modulares e Técnicas de Otimização
A adoção de SLMs em sistemas de produção raramente ocorre de forma isolada. Arquiteturas modulares, que combinam modelos de diferentes escalas em pipelines orquestrados, representam o estado da arte em eficiência operacional para sistemas de processamento de linguagem natural em produção. Nesse paradigma, cada componente do pipeline opera no ponto ótimo de eficiência para a complexidade da tarefa que lhe é atribuída, em oposição ao acionamento uniforme e indiscriminado de modelos de grande escala para qualquer consulta, independentemente de sua complexidade real.
2.4.1 Fine-tuning e QLoRA
O fine-tuning consiste na adaptação de um modelo pré-treinado a um domínio ou tarefa específica através do treinamento adicional em um conjunto de dados menor e de alta relevância temática. Em contraste com o treinamento do zero, o fine-tuning aproveita o conhecimento geral já codificado nos pesos do modelo base, reduzindo dramaticamente os requisitos computacionais e de volume de dados. Hu et al. (2022) introduziram o LoRA (Low-Rank Adaptation), técnica que reduz o custo do fine-tuning ao decompor as atualizações de pesos em matrizes de baixo rank, operando com uma fração dos recursos computacionais do fine-tuning convencional sem comprometer a qualidade do resultado final.
O QLoRA (Quantized LoRA), proposto por Dettmers et al. (2023), avança sobre o LoRA ao combinar quantização de 4 bits com adaptação de baixo rank, possibilitando o fine-tuning de modelos de dezenas de bilhões de parâmetros em hardware de consumidor acessível. Essa técnica democratiza radicalmente o acesso ao fine-tuning especializado: uma organização pode adaptar um modelo ao seu domínio específico sem depender de infraestrutura de data center, obtendo um modelo proprietário de alto desempenho com recursos computacionais compatíveis com ambientes corporativos convencionais.
2.4.2 Cascatas de Modelos e Roteamento Inteligente
O paradigma das cascatas de modelos, formalizado por Chen, Zaharia e Zou (2023) no estudo FrugalGPT, propõe que consultas sejam roteadas dinamicamente entre modelos de diferentes escalas com base na complexidade estimada da tarefa. Consultas de baixa complexidade, como categorização, extração de entidades e classificação binária, são processadas por modelos compactos de baixo custo. Apenas consultas que excedam o limiar de confiança do modelo menor são escaladas para modelos de maior capacidade.
Os resultados reportados são expressivos: nos cenários avaliados, a interposição de filtros de menor escala antes do acionamento de LLMs reduziu custos operacionais em até 98% sem degradação mensurável da qualidade das respostas finais (Chen; Zaharia; Zou, 2023). Cabe observar que esses resultados foram obtidos em tarefas de classificação e extração de entidades, e sua generalização para domínios de maior ambiguidade semântica requer validação adicional. Esse achado reposiciona os SLMs não como alternativas inferiores aos LLMs, mas como componentes especializados de uma arquitetura de inteligência distribuída, onde cada camada opera no ponto ótimo de eficiência para a complexidade que lhe é apresentada. 

[Figura 5: Resultados de custo-benefício do FrugalGPT no dataset HEADLINES. (a) Cascata aprendida pelo FrugalGPT: J1-L processa inicialmente, com limiar de confiança de 0,37 para escalar a GPT-4. (b) Exemplos onde modelos menores acertam e GPT-4 erra. (c) Redução de custo de 80% com melhoria de acurácia de 1,5% em relação ao GPT-4 isolado, porque apenas 16,6% das consultas são encaminhadas ao GPT-4. Fonte: Adaptado de Chen, Zaharia e Zou (2023, Figura 2).]
Em síntese, as técnicas de otimização e os paradigmas de orquestração examinados nesta seção não eliminam a necessidade de modelos de grande escala, mas redefinem o seu papel dentro da arquitetura. O fine-tuning via QLoRA reduz a barreira de adaptação de modelos a domínios específicos, enquanto as cascatas de modelos permitem que o custo de inferência seja proporcional à complexidade real de cada consulta. Contudo, a eficácia dessas abordagens depende de pressupostos que nem sempre se verificam na prática: a existência de dados de treinamento de alta qualidade para o domínio alvo, a capacidade de estimar com precisão a complexidade das consultas no roteador, e a tolerância do sistema a falhas em etapas intermediárias do pipeline. Essas condições delimitam o espaço de aplicabilidade das arquiteturas modulares e serão operacionalizadas na metodologia deste trabalho.
2.5 Trade-offs entre LLMs e SLMs: síntese comparativa
O referencial teórico apresentado nas seções anteriores permite identificar um conjunto de dimensões ao longo das quais LLMs e SLMs se diferenciam de forma estrutural. LLMs oferecem capacidade superior de generalização zero-shot, desempenho robusto em tarefas de alta ambiguidade e menor esforço inicial de implantação quando consumidos via API. Em contrapartida, apresentam custos de inferência elevados, latência dependente de infraestrutura de rede, e impõem a transferência de dados sensíveis a provedores externos, o que constitui um vetor de risco regulatório em jurisdições regidas pela LGPD ou pelo GDPR.
SLMs, por sua vez, viabilizam a execução local com custo de inferência substancialmente inferior, permitem fine-tuning especializado para domínios restritos e eliminam a exposição de dados a terceiros. Entretanto, apresentam limitações relevantes: menor capacidade de generalização fora do domínio de treinamento, necessidade de engenharia de dados recorrente para manutenção de desempenho, e maior complexidade operacional quando integrados em arquiteturas de cascata.
As técnicas de otimização examinadas (QLoRA, cascatas de modelos, roteamento inteligente) oferecem mecanismos para mitigar parcialmente as limitações dos SLMs, mas introduzem pressupostos próprios: a disponibilidade de dados de treinamento de qualidade, a capacidade de estimar a complexidade das consultas com precisão suficiente para o roteamento, e a tolerância do sistema a falhas em etapas intermediárias do pipeline.
A literatura existente apresenta lacunas relevantes para o contexto deste trabalho. Em primeiro lugar, os estudos comparativos entre LLMs e SLMs concentram-se predominantemente em benchmarks acadêmicos padronizados (HENDRYCKS et al., 2021; ZELLERS et al., 2019; CHEN et al., 2021), com representação limitada de tarefas corporativas reais, como extração de informações de documentos regulatórios ou geração de saídas estruturadas para integração com sistemas. Em segundo lugar, a modelagem de custo total de propriedade (TCO) das arquiteturas modulares, incluindo os custos de engenharia de dados, orquestração e manutenção, permanece pouco explorada na literatura. Em terceiro lugar, a interseção entre requisitos de conformidade regulatória (LGPD, GDPR) e decisões de arquitetura de IA carece de frameworks práticos que orientem organizações na seleção entre abordagens.
Este trabalho busca contribuir para o preenchimento dessas lacunas por meio de uma análise que integra desempenho técnico, viabilidade econômica e adequação regulatória em um único enquadramento de decisão.
3 METODOLOGIA
Este capítulo descreve o percurso metodológico adotado para responder à questão central de pesquisa e operacionalizar os objetivos definidos no Capítulo 1. O desenho proposto integra três dimensões de análise, desempenho técnico, viabilidade econômica e adequação regulatória, em um único enquadramento comparativo entre arquiteturas baseadas em LLMs e arquiteturas modulares baseadas em SLMs, endereçando diretamente as lacunas identificadas na seção 2.5. As seções seguintes detalham a classificação da pesquisa, o desenho do estudo, os critérios de seleção dos modelos, as tarefas e o corpus, as métricas e instrumentos de medição, o procedimento experimental, o modelo de custo total de propriedade e os critérios de validade.
3.1 Classificação e natureza da pesquisa
Quanto à natureza, esta pesquisa classifica-se como aplicada, uma vez que se destina a gerar conhecimento dirigido à solução de um problema concreto: a decisão de arquitetura de inteligência artificial em ambientes corporativos regulados (GIL, 2017). Quanto aos objetivos, caracteriza-se como exploratória e descritiva, pois examina um fenômeno ainda pouco consolidado na literatura, o desempenho comparado de arquiteturas modulares em tarefas corporativas, e descreve sistematicamente suas propriedades de custo, desempenho e conformidade.
Quanto à abordagem, predomina o método quantitativo, fundamentado na mensuração objetiva de métricas de desempenho, latência e custo, complementado por um componente qualitativo na avaliação de soberania de dados e adequação regulatória, dimensões que não se reduzem a indicadores numéricos. Quanto aos procedimentos técnicos, a pesquisa combina o procedimento experimental, isto é, a execução controlada de modelos sobre um conjunto de tarefas definido, com a análise documental de resultados de benchmark publicados e de especificações públicas de preço e infraestrutura, necessária à modelagem econômica.
3.2 Desenho da pesquisa
O desenho da pesquisa organiza-se em quatro frentes interdependentes, cada uma vinculada a uma das questões formuladas na seção 1.3. A primeira frente conduz a comparação de desempenho entre SLMs e LLMs em tarefas específicas (Q2), combinando um experimento controlado de geração estruturada com a contextualização por benchmarks publicados. A segunda frente investiga o impacto de técnicas de adaptação e otimização, em particular o fine-tuning via QLoRA e o roteamento inteligente em cascata, sobre o desempenho dos SLMs em domínios restritos (Q3). A terceira frente modela a estrutura de custos de cada abordagem arquitetural, estabelecendo o custo total de propriedade e o respectivo ponto de equilíbrio (Q1). A quarta frente consolida os achados em um conjunto de critérios de seleção de arquitetura orientados por requisitos de negócio. O Quadro 1 sintetiza a articulação entre questões, objetivos específicos, procedimentos e métricas.
Quadro 1 – Articulação entre questões de pesquisa, objetivos, procedimentos e métricas
Questão
Objetivo específico
Procedimento
Métrica / Instrumento
Q1
(iii) Modelar a estrutura de custos de cada abordagem
Modelagem de TCO a partir de preços e especificações públicas de infraestrutura
Custo por consulta (USD/1M tokens); ponto de equilíbrio por volume de consultas
Q2
(i) Identificar benchmarks relevantes; (iii) modelar custos
Experimento de geração estruturada e simulação de cascata com roteamento
Taxa de adesão ao esquema; precisão, revocação e F1; custo e latência por consulta
Q3
(ii) Avaliar o impacto das técnicas de otimização
Fine-tuning via QLoRA de um SLM; calibração do limiar de roteamento
Variação de desempenho antes e após o ajuste; proporção de consultas escaladas
Transversal
(iv) Propor critérios de seleção de arquitetura
Síntese decisória integrando desempenho, custo, latência e soberania de dados
Matriz de decisão por perfil de requisito de negócio

Fonte: elaborado pelo autor (2026).
3.3 Objetivo prático do experimento
O experimento conduzido neste trabalho consiste na especialização, por ajuste fino, de um small language model executado em hardware de consumidor, com a finalidade de igualar ou superar um large language model de fronteira em duas tarefas corporativas de saída estruturada. A primeira tarefa é a geração de conteúdo textual otimizado para mecanismos de busca (copywriting), e a segunda é a compreensão e estruturação de dados provenientes de reconhecimento óptico de caracteres (OCR). Ambas as tarefas reduzem-se a saída estruturada verificável, condição que viabiliza a comparação objetiva entre modelos sem recurso a julgamento subjetivo, e ambas operacionalizam diretamente a hipótese central enunciada na seção 1.3.
3.4 Critérios de seleção e modelos avaliados
A seleção dos modelos orientou-se por cinco critérios. O primeiro é a faixa de parâmetros: para a categoria SLM, adota-se o intervalo de 1 a 7 bilhões de parâmetros, coerente com a delimitação estabelecida na seção 2.3. O segundo é o regime de distribuição dos pesos, privilegiando-se modelos de pesos abertos, condição necessária à execução on-premise e ao ajuste fino especializado. O terceiro é o licenciamento, com preferência por licenças permissivas que autorizem uso comercial. O quarto é a maturidade do suporte em ferramentas de inferência de produção, fator determinante para a reprodutibilidade e a aplicabilidade corporativa. O quinto é a competência em língua portuguesa, requisito das tarefas avaliadas.
Com base nesses critérios, adota-se como representante principal da categoria SLM o Qwen2.5-3B-Instruct, escolhido por sua competência multilíngue, por seu desempenho em tarefas de saída estruturada e por sua compatibilidade com o hardware de consumidor empregado. O Qwen2.5-7B-Instruct compõe o braço de escala, destinado a mensurar o ganho marginal de capacidade dentro da mesma família. O Phi-3.5-mini é incluído como braço teórico opcional, por sua vinculação à tese de que a qualidade dos dados de treinamento supera a escala de parâmetros (LI et al., 2023). Como referência de grande escala, baseline de qualidade e topo da cascata, adota-se o modelo proprietário de fronteira Gemini 3, acessado via interface de programação de aplicações (API), representativo do padrão dominante de consumo de LLMs em ambiente corporativo. Essa composição permite contrastar não apenas escalas distintas, mas também regimes de distribuição e modelos de implantação distintos.
3.5 Tarefas experimentais e corpus
A Tarefa A consiste na geração de conteúdo de blog otimizado para mecanismos de busca. Dado um tema e, opcionalmente, um conjunto de palavras-chave, o sistema produz um artigo estruturado segundo um esquema previamente definido, contemplando front-matter, hierarquia de títulos, meta description, densidade de palavra-chave, legibilidade e marcação JSON-LD do tipo Article. A tarefa é tratada como geração estruturada, e não como redação livre, de modo a torná-la mensurável e a evitar o registro puramente criativo, no qual a literatura aponta a maior desvantagem dos SLMs em relação aos LLMs. O corpus de ajuste fino é construído por destilação, em que o LLM de fronteira gera artigos de alta qualidade em temas variados, posteriormente curados e particionados em treino, validação e teste, o que operacionaliza o princípio de que a curadoria de dados supera a escala (LI et al., 2023).
A Tarefa B consiste na compreensão e estruturação de dados provenientes de reconhecimento óptico de caracteres. Dado o texto bruto e ruidoso extraído de um documento por um motor de OCR executado localmente, o sistema produz uma representação estruturada válida em CSV e Markdown, aderente a um esquema de campos previamente definido. O corpus é composto por conjuntos públicos de documentos, tais como SROIE, FUNSD, CORD e DocILE, ou por documentos em língua portuguesa anotados manualmente, dos quais se deriva o padrão-ouro (gold standard) por campo, utilizado no cálculo das métricas de extração. A escolha dessas tarefas responde diretamente a uma das lacunas identificadas na seção 2.5, a sub-representação de tarefas corporativas reais nos estudos comparativos, predominantemente ancorados em benchmarks acadêmicos.
O corpus de avaliação é particionado em subconjuntos de treino, validação e teste, com separação estrita destinada a impedir o vazamento de dados de teste no ajuste fino. O processamento de OCR é executado localmente, e os dados são anonimizados previamente ao processamento, em conformidade com os princípios de minimização e proteção estabelecidos pela LGPD (BRASIL, 2018), de modo que a própria construção do experimento seja coerente com o argumento de soberania de dados defendido no trabalho.
3.6 Métricas e instrumentos de medição
O desempenho é mensurado por um indicador primário comum às duas tarefas e por indicadores específicos de cada tarefa. O indicador primário é a Taxa de Adesão ao Esquema (Schema Adherence Score, SAS), definida como a proporção de saídas sintaticamente válidas e conformes ao esquema especificado em relação ao total de saídas geradas, conforme a Equação 1.

SAS = N_válidas / N_total                                                  (1)

em que N_válidas é o número de saídas aprovadas por validador automático de esquema e N_total é o número de saídas geradas. Na Tarefa A, o desempenho específico é aferido por um score SEO composto, que agrega a cobertura e a posição das palavras-chave, a conformidade da meta description ao limite de cento e cinquenta e cinco caracteres, a estrutura da hierarquia de títulos, a legibilidade medida pelo índice Flesch, a contagem de palavras em relação à meta e a validade da marcação JSON-LD. Na Tarefa B, o desempenho específico é aferido pela acurácia de extração, expressa por precisão, revocação e F1 por campo, em comparação com o padrão-ouro. Como indicador complementar de capacidade geral, recorre-se a resultados de benchmarks padronizados reportados na literatura, MMLU (HENDRYCKS et al., 2021), HellaSwag (ZELLERS et al., 2019) e HumanEval (CHEN et al., 2021), utilizados para contextualizar, e não para substituir, a avaliação específica de domínio.
A eficiência é avaliada pelo custo por consulta, expresso em dólares por mil consultas, e pela latência, decomposta em tempo até o primeiro token (TTFT) e tempo por token de saída (TPOT), reportados nos percentis cinquenta e noventa e cinco. Registram-se ainda o throughput, em tokens por segundo, o consumo de memória de vídeo (VRAM) e, no braço de cascata, a proporção de consultas escaladas ao LLM de fronteira, variável determinante do custo agregado. A viabilidade econômica é avaliada pela comparação do custo total de propriedade entre as arquiteturas, conforme o modelo detalhado na seção 3.8.
A soberania de dados, por sua natureza qualitativa, é avaliada por uma rubrica derivada dos requisitos legais aplicáveis, contemplando três dimensões: a localização do processamento dos dados, a existência de transferência a terceiros e o grau de controle da organização sobre o ciclo de vida dos dados e dos modelos. A rubrica fundamenta-se nos artigos 46 a 49 da LGPD (BRASIL, 2018) e nas disposições correspondentes do GDPR (EUROPEAN UNION, 2016).
3.7 Desenho experimental e procedimento
O experimento submete o mesmo conjunto de teste a cinco configurações, nas duas tarefas, isolando o efeito de cada componente da arquitetura. O Quadro 2 descreve as configurações e a hipótese que cada uma testa.
Quadro 2 – Configurações experimentais (braços)
Braço	Configuração	Papel
A	LLM de fronteira via API (Gemini 3)	Teto de qualidade e de custo (baseline)
B	SLM base, sem ajuste fino	Piso de desempenho
C	SLM com QLoRA	Ganho atribuível ao ajuste fino (H2)
D	Cascata: braço C, roteador por confiança, braço A	Hipótese central (H1)
E	SLM de sete bilhões com QLoRA, ou modelo de visão para OCR	Curva de escala
Fonte: elaborado pelo autor (2026).

A execução observa um protocolo padronizado destinado a assegurar a comparabilidade entre modelos. As mesmas instruções (prompts) são aplicadas a todos os modelos avaliados, com parâmetros de geração mantidos constantes, em particular baixa temperatura para reduzir a variabilidade estocástica das saídas, e múltiplas repetições por consulta para estimativa de dispersão. Os modelos da categoria SLM são servidos localmente por meio de ferramentas de inferência de produção, enquanto o modelo de referência de grande escala é acessado via API. A geração de saídas estruturadas emprega decodificação restrita (constrained decoding) por meio de motores de gramática, como Outlines ou XGrammar, que asseguram a validade sintática da saída e podem reduzir a latência de geração (GENG et al., 2025).
O mecanismo de cascata é implementado mediante um roteador que aceita a saída do modelo compacto quando o esquema é válido e a confiança estimada atinge um limiar previamente calibrado sobre o conjunto de validação, escalando ao modelo de maior capacidade apenas as consultas que não satisfazem esse critério. Registra-se a proporção de consultas escaladas, variável determinante do custo agregado da arquitetura (CHEN; ZAHARIA; ZOU, 2023).
Para investigar a Q3, um dos SLMs é submetido a fine-tuning especializado por meio da técnica QLoRA (DETTMERS et al., 2023), que combina quantização de quatro bits com adaptação de baixo rank (HU et al., 2022), viabilizando o ajuste em hardware de capacidade compatível com ambientes corporativos convencionais. Mede-se a variação de desempenho do modelo no domínio-alvo antes e após o ajuste, isolando o efeito da técnica. Três estudos de ablação complementam o desenho: a varredura do limiar de roteamento, de zero a um; a comparação da decodificação restrita ligada e desligada, quanto ao efeito sobre a SAS e a latência; e a comparação do modelo com e sem QLoRA.
A validação estatística da equivalência entre a cascata (braço D) e o baseline (braço A) emprega o teste de duas hipóteses unilaterais (TOST). A comparação de desempenho entre configurações e tarefas emprega o teste de Scheirer-Ray-Hare, equivalente não paramétrico da análise de variância, com precedente em estudo comparável da literatura. As diferenças de latência, cujas distribuições são tipicamente assimétricas, são avaliadas pelo teste de postos sinalizados de Wilcoxon.
A hipótese central é considerada confirmada se, no braço de cascata (D), forem satisfeitos simultaneamente quatro critérios falsificáveis: qualidade estatisticamente equivalente à do braço A, segundo o TOST; custo total igual ou inferior a trinta por cento do custo de A; taxa de adesão ao esquema igual ou superior a noventa e nove por cento; e latência local de percentil noventa e cinco abaixo de um segundo nas consultas não escaladas. A não satisfação de qualquer critério não invalida o estudo, pois documenta as condições sob as quais o LLM de fronteira permanece necessário, resultado que integra o framework de decisão proposto.
O ambiente de execução é composto por hardware de consumidor, o que reforça o argumento de democratização discutido na seção 2.4.1. O ajuste fino e o serving principal são conduzidos em uma estação equipada com processador Intel Core i7-12700, placa gráfica NVIDIA GeForce RTX 5060 Ti de 16 GB e 64 GB de memória, e a inferência na borda é avaliada em um nó Apple Mac Mini M4 de 16 GB. As especificações exatas são registradas no repositório de reprodutibilidade, em conformidade com o padrão metodológico adotado.
3.8 Modelagem do custo total de propriedade (TCO)
A modelagem econômica compara duas trajetórias de custo em função do volume de consultas. Na trajetória de consumo via API, o custo é integralmente variável e proporcional ao volume processado, conforme a Equação 2.

C_API(V) = V · c_api                                                       (2)

em que V é o volume de consultas no horizonte de análise e c_api é o custo médio por consulta, dado pela soma dos tokens de entrada e de saída multiplicados pelos respectivos preços unitários. Na trajetória de execução on-premise, o custo compõe-se de uma parcela fixa e de uma parcela variável, conforme a Equação 3.

C_local(V) = C_fixo + V · c_var                                            (3)

em que C_fixo agrega a amortização do hardware de inferência no horizonte considerado e o custo único associado ao ajuste fino, e c_var corresponde ao custo marginal de energia por consulta. Igualando as Equações 2 e 3, obtém-se o volume de equilíbrio (break-even), conforme a Equação 4.

V* = C_fixo / (c_api − c_var),  válida para c_api > c_var                  (4)

O volume V* indica o ponto a partir do qual a execução on-premise se torna economicamente vantajosa em relação ao consumo via API. Esse parâmetro converte a discussão de custo, frequentemente tratada de forma qualitativa na literatura, em um critério quantitativo de decisão, contribuindo para o preenchimento da lacuna de modelagem de TCO apontada na seção 2.5.
3.9 Critérios de seleção de arquitetura
Os resultados das frentes anteriores convergem para a construção de uma matriz de decisão que orienta a seleção de arquitetura segundo o perfil de requisitos da organização. A matriz pondera quatro vetores, o desempenho na tarefa-alvo, o custo total de propriedade no volume esperado, a latência admissível e a exigência de soberania de dados, e associa a cada perfil uma recomendação arquitetural: consumo de LLM via API, execução de SLM on-premise ou arquitetura híbrida em cascata. Esse instrumento constitui a principal contribuição prática do trabalho e estrutura a análise apresentada no Capítulo 4.
3.10 Ameaças à validade e limitações metodológicas
Reconhecem-se ameaças à validade que delimitam o alcance dos achados. Quanto à validade interna, a possível contaminação dos dados de benchmark e a variabilidade estocástica das saídas são mitigadas, respectivamente, pelo uso de tarefas e corpus próprios e pela adoção de múltiplas repetições. Na Tarefa B, o motor de OCR é mantido idêntico em todas as configurações, de modo a isolar o modelo de linguagem como a única variável manipulada, e na Tarefa A a subjetividade inerente à avaliação de conteúdo é mitigada pela ancoragem em métricas objetivas e pela separação estrita dos subconjuntos de treino, validação e teste. Quanto à validade de construção, reconhece-se que a taxa de adesão ao esquema constitui um proxy de desempenho adequado a tarefas de saída estruturada, mas insuficiente para capturar a qualidade de tarefas de raciocínio aberto.
Quanto à validade externa, os resultados obtidos em tarefas de classificação e extração não se generalizam automaticamente a domínios de maior ambiguidade semântica, ressalva já assinalada na seção 2.4.2. Adicionalmente, a volatilidade dos preços de API e a rápida evolução dos modelos impõem que as conclusões econômicas sejam interpretadas como válidas para o cenário e o horizonte considerados, e não como invariantes. Por fim, a modelagem de TCO adota premissas de volume e de infraestrutura que, embora fundamentadas, comportam variação conforme o contexto organizacional.

4. Desenvolvimento
(a ser desenvolvido)



5. Conclusão e Considerações Finais
(a ser desenvolvido)


REFERÊNCIAS
BAI, Yuntao et al. Constitutional AI: Harmlessness from AI Feedback. arXiv preprint arXiv:2212.08073, 2022. Disponível em: https://arxiv.org/abs/2212.08073. Acesso em: 10 abr. 2026.
BOMMASANI, Rishi et al. On the Opportunities and Risks of Foundation Models. arXiv preprint arXiv:2108.07258, 2021. Disponível em: https://arxiv.org/abs/2108.07258. Acesso em: 15 mar. 2026.
BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Dispõe sobre a proteção de dados pessoais e altera a Lei nº 12.965, de 23 de abril de 2014 (Marco Civil da Internet). Diário Oficial da União, Brasília, DF, 15 ago. 2018. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm. Acesso em: 10 abr. 2026.
BROWN, Tom et al. Language Models are Few-Shot Learners. Advances in Neural Information Processing Systems, v. 33, p. 1877-1901, 2020. Disponível em: https://arxiv.org/abs/2005.14165. Acesso em: 15 mar. 2026.
CHEN, Lingjiao; ZAHARIA, Matei; ZOU, James. FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance. Transactions on Machine Learning Research (TMLR), 2024. Originalmente publicado como arXiv preprint arXiv:2305.05176, 2023. Disponível em: https://arxiv.org/abs/2305.05176. Acesso em: 13 dez. 2025.
CHEN, Mark et al. Evaluating Large Language Models Trained on Code. arXiv preprint arXiv:2107.03374, 2021. Disponível em: https://arxiv.org/abs/2107.03374. Acesso em: 10 abr. 2026.
DETTMERS, Tim et al. QLoRA: Efficient Finetuning of Quantized LLMs. In: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 36. (NeurIPS 2023). Disponível em: https://arxiv.org/abs/2305.14314. Acesso em: 13 dez. 2025.
EUROPEAN UNION. Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data (General Data Protection Regulation). Official Journal of the European Union, L 119, p. 1-88, 4 maio 2016. Disponível em: https://eur-lex.europa.eu/eli/reg/2016/679/oj. Acesso em: 10 abr. 2026.
GIL, Antonio Carlos. Como elaborar projetos de pesquisa. 6. ed. São Paulo: Atlas, 2017.
HENDRYCKS, Dan et al. Measuring Massive Multitask Language Understanding. In: INTERNATIONAL CONFERENCE ON LEARNING REPRESENTATIONS (ICLR), 2021. Disponível em: https://arxiv.org/abs/2009.03300. Acesso em: 10 abr. 2026.
HU, Edward J. et al. LoRA: Low-Rank Adaptation of Large Language Models. In: INTERNATIONAL CONFERENCE ON LEARNING REPRESENTATIONS (ICLR), 2022. Disponível em: https://arxiv.org/abs/2106.09685. Acesso em: 15 mar. 2026.
JIANG, Albert Q. et al. Mistral 7B. arXiv preprint arXiv:2310.06825, 2023. Disponível em: https://arxiv.org/abs/2310.06825. Acesso em: 15 mar. 2026.
LI, Yuanzhi et al. Textbooks Are All You Need II: phi-1.5 technical report. arXiv preprint arXiv:2309.05463, 2023. Disponível em: https://arxiv.org/abs/2309.05463. Acesso em: 13 dez. 2025.
PINHEIRO, Patricia Peck. Proteção de dados pessoais: comentários à Lei n. 13.709/2018 (LGPD). São Paulo: Saraiva Educação, 2018. ISBN 9788553608317.
SAMSUNG SEMICONDUCTOR. Beyond the Cloud: A Deep Dive Into On-Device Generative AI. Tech Blog, 2024. Disponível em: https://semiconductor.samsung.com/news-events/tech-blog/beyond-the-cloud-a-deep-dive-into-on-device-generative-ai/. Acesso em: 13 dez. 2025.
SHAH, Ankit Parag et al. Small Language Models: Architecture, Evolution, and the Future of Artificial Intelligence. Preprints.org, jan. 2026. Disponível em: https://doi.org/10.20944/preprints202601.0973.v1. Acesso em: 15 mar. 2026.
TOUVRON, Hugo et al. LLaMA: Open and Efficient Foundation Language Models. arXiv preprint arXiv:2302.13971, 2023. Disponível em: https://arxiv.org/abs/2302.13971. Acesso em: 10 abr. 2026.
VASWANI, Ashish et al. Attention Is All You Need. Advances in Neural Information Processing Systems, v. 30, 2017. Disponível em: https://arxiv.org/abs/1706.03762. Acesso em: 15 mar. 2026.
VOIGT, Paul; BUSSCHE, Axel von dem. The EU General Data Protection Regulation (GDPR): A Practical Guide. Cham: Springer, 2017. ISBN 978-3-319-57959-7.
ZELLERS, Rowan et al. HellaSwag: Can a Machine Really Finish Your Sentence? In: ANNUAL MEETING OF THE ASSOCIATION FOR COMPUTATIONAL LINGUISTICS (ACL), 2019. Disponível em: https://arxiv.org/abs/1905.07830. Acesso em: 10 abr. 2026.
ZHAO, Chenggang et al. Insights into DeepSeek-V3: Scaling Challenges and Reflections on Hardware for AI Architectures. arXiv preprint arXiv:2505.09343v2, dez. 2025. Disponível em: https://arxiv.org/abs/2505.09343. Acesso em: 15 mar. 2026.

