# Arquiteturas Modulares de Small Language Models para Geração de Conteúdo SEO e Estruturação de Dados de OCR: Desenho e Protocolo Experimental de uma Prova de Conceito de Viabilidade Técnico-Econômica

**Neilton Rocha da Silva¹** · Orientador: **Prof. Dr. Alfredo Colenci Neto¹**

¹ Instituto de Ciências Matemáticas e de Computação (ICMC), Universidade de São Paulo — São Carlos, Brasil
`tech@catalunyacapital.com.br`

---

*Preprint — Protocolo de estudo (Registered Report). Prova de conceito do Trabalho de Conclusão de Curso (MBA em Inteligência Artificial e Big Data, ICMC/USP). A Seção 4 (Resultados) será preenchida após a execução; nenhum resultado empírico é reportado nesta versão.*

---

## Resumo

A adoção de *Large Language Models* (LLMs) por meio de interfaces de programação proprietárias impõe custos de inferência elevados, latência dependente de rede e a transferência de dados sensíveis a provedores externos, o que constitui um vetor de risco regulatório sob a LGPD e o GDPR. Este artigo apresenta o **desenho e o protocolo experimental** de uma prova de conceito que investiga em que medida uma arquitetura modular baseada em um *Small Language Model* (SLM) de 3 a 7 bilhões de parâmetros, ajustado por QLoRA e operado em cascata com roteamento por confiança, iguala a qualidade de um LLM de fronteira em tarefas específicas a uma fração do custo, sem expor dados a terceiros. Duas tarefas representativas e mensuráveis são avaliadas: (A) geração de conteúdo de blog otimizado para mecanismos de busca (SEO) e (B) compreensão de dados de reconhecimento óptico de caracteres (OCR) com estruturação em CSV e Markdown. O desempenho é mensurado pela Taxa de Adesão ao Esquema (*Schema Adherence Score*), por métricas objetivas de SEO e por F1 por campo, complementadas por modelagem de Custo Total de Propriedade (TCO) e por testes estatísticos de equivalência. O experimento é integralmente executado em hardware de consumidor (GPU NVIDIA RTX 5060 Ti de 16 GB), demonstrando a viabilidade de soberania de dados. O protocolo define cinco configurações comparativas e critérios de sucesso falsificáveis. A fundamentação apoia-se em evidências recentes de paridade SLM–LLM em tarefas restritas e na aceleração de geração estruturada por decodificação restrita.

**Palavras-chave:** small language models; QLoRA; cascata de modelos; roteamento por confiança; saída estruturada; SEO; OCR; viabilidade econômica; soberania de dados.

---

## 1. Introdução

O desenvolvimento de modelos de linguagem entrou em uma fase em que a eficiência operacional, e não a escala bruta de parâmetros, tornou-se a métrica determinante de inovação aplicada. Embora LLMs de centenas de bilhões de parâmetros ofereçam generalização superior, seu consumo via APIs em nuvem é economicamente oneroso para fluxos repetitivos de alto volume, introduz latência de rede e expõe dados sensíveis a terceiros — um problema crítico em jurisdições regidas pela Lei Geral de Proteção de Dados (LGPD) e pelo Regulamento Geral sobre a Proteção de Dados (GDPR).

Evidências recentes indicam que SLMs na faixa de 1 a 8 bilhões de parâmetros, quando especializados por ajuste fino, atingem paridade estatística com LLMs massivos em tarefas restritas [1], operam a custo de inferência 10 a 30 vezes inferior [2] e constituem os executores naturais de subtarefas estruturadas e repetitivas em sistemas agênticos [2]. Paralelamente, técnicas de decodificação restrita garantem conformidade sintática absoluta de saídas estruturadas e podem acelerar a geração em até 50% [3].

Este trabalho operacionaliza essas evidências em uma prova de conceito que mede, com dados próprios, a viabilidade técnica e econômica de substituir um LLM de fronteira por uma arquitetura modular de SLM em duas tarefas corporativas. A contribuição é tripla: (i) um protocolo experimental reprodutível em hardware de consumidor; (ii) a integração de desempenho técnico, custo total de propriedade e adequação regulatória num único enquadramento; e (iii) um framework de decisão calibrado para orientar a escolha entre SLM local, cascata e LLM puro.

**Pergunta de pesquisa.** Em que medida uma arquitetura modular (SLM local + QLoRA + cascata com roteamento por confiança) iguala um LLM de fronteira em tarefas específicas, com menor custo, latência e exposição de dados, executando em hardware de consumidor?

**Hipótese central (H1).** A cascata atinge qualidade estatisticamente equivalente ao LLM puro, com custo igual ou inferior a 30% e latência local sub-segundo na maioria das consultas.

## 2. Trabalhos Relacionados

**Paridade SLM–LLM em tarefas específicas.** Zadenoori et al. [1] demonstram, em classificação de requisitos de software, uma diferença média de F1 de apenas 2% entre SLMs de 7–8B e LLMs até 300 vezes maiores, estatisticamente não significativa (p = 0,296, teste de Scheirer-Ray-Hare). Jhandi et al. [4] mostram que um modelo de 350M de parâmetros, ajustado por SFT, atinge 77,55% no ToolBench, superando generalistas muito maiores. Pham et al. [5] sistematizam o trade-off custo–desempenho de quinze SLMs (SLM-Bench).

**Cascatas e roteamento.** O paradigma de cascatas com roteamento dinâmico, formalizado pelo FrugalGPT [6], é refinado pelo RouteLLM [7], que define a métrica *Performance Gap Recovered* (PGR) e sua média sobre o custo (APGR). O RouteLMT [8] sonda ativações internas do modelo pequeno para estimar o ganho marginal antes da decodificação. O R2V-Agent [9] introduz roteamento em nível de passo, atingindo 94,3% de sucesso no HumanEval+ com apenas 0,60% de escalonamento ao LLM. A posição de Belcák et al. [2] (NVIDIA) defende arquiteturas heterogêneas SLM-first.

**Geração estruturada.** Geng et al. [3] (JSONSchemaBench) demonstram que a decodificação restrita garante 100% de conformidade de esquema e acelera a geração em até 50%; Dong et al. [10] propõem motores de gramática eficientes (XGrammar). Marquez Ayala et al. [11] (ServiceNow) reportam que um SLM ajustado supera o *prompting* de LLMs em geração de fluxos estruturados, com melhoria média de 10%.

**Otimização e execução local.** A adaptação de baixo posto quantizada (QLoRA) [12] viabiliza o ajuste fino de modelos em hardware acessível. Zhang e Huang [13] demonstram, em um estudo de dispositivo único, que CPUs podem superar GPUs móveis na inferência de SLMs muito pequenos, reforçando o potencial de execução na borda.

## 3. Metodologia

### 3.1 Arquitetura
A entrada (tema, para a Tarefa A; imagem/documento, para a Tarefa B) é pré-processada — na Tarefa B, por OCR local. Um SLM ajustado por QLoRA, com decodificação restrita, gera a saída no esquema-alvo. Um roteador/verificador avalia validade de esquema, confiança (limiar τ) e qualidade mínima; consultas aprovadas retornam a saída do SLM, e as demais são escaladas a um LLM de fronteira.

### 3.2 Modelos
SLM principal: **Qwen3-4B-Instruct-2507** (não-thinking); braço de escala: **Qwen3.5-9B** (modelo de raciocínio, rodado com raciocínio desligado para comparabilidade). LLMs de fronteira via **OpenRouter**: o baseline/teto (braço A) é **Gemini 3.5 Flash** (`google/gemini-3.5-flash`) e o topo da cascata (alvo do escalonamento no braço D) é **DeepSeek v4 flash** (`deepseek/deepseek-v4-flash`).

### 3.3 Técnicas
Ajuste fino por **QLoRA 4-bit** [12]; **decodificação restrita** (Outlines/XGrammar) [3,10]; **cascata com roteamento por confiança** [6,7,9]; **destilação** de dados do LLM professor para a Tarefa A.

### 3.4 Dados
Tarefa A: artigos SEO de alta qualidade destilados do LLM de fronteira, curados e divididos em treino/validação/teste. Tarefa B: datasets públicos de documentos (SROIE, FUNSD, CORD, DocILE) ou documentos em português, com gold estruturado por campo.

### 3.5 Métricas
*Schema Adherence Score* (SAS, primária); score SEO composto (Tarefa A); F1 por campo (Tarefa B); custo por 1.000 consultas; latência TTFT/TPOT (p50, p95); throughput; consumo de VRAM; percentual de escalonamento; modelagem de TCO com cálculo do ponto de break-even.

### 3.6 Protocolo experimental
Cinco configurações são submetidas ao mesmo conjunto de teste, nas duas tarefas: (A) LLM puro; (B) SLM base; (C) SLM + QLoRA; (D) cascata; (E, opcional) escala 7B/VLM. Estudos de ablação: varredura do limiar τ; decodificação restrita ligada vs desligada; com vs sem QLoRA. Validação estatística: TOST (equivalência D vs A); Scheirer-Ray-Hare; Wilcoxon signed-rank (latência).

**Critério de sucesso (falsificável).** A cascata deve apresentar: (i) equivalência estatística de qualidade a A; (ii) custo ≤ 30%; (iii) SAS ≥ 99%; (iv) latência p95 local sub-segundo nas consultas não escaladas.

### 3.7 Infraestrutura
Execução em hardware de consumidor: estação com CPU Intel Core i7-12700, GPU NVIDIA GeForce RTX 5060 Ti de 16 GB (arquitetura Blackwell) e 64 GB de RAM, para treino e serving; nó de borda Apple Mac Mini M4 de 16 GB, para inferência on-device. Software: Ollama/vLLM (serving), Unsloth (QLoRA), Outlines/XGrammar (gramática), Tesseract/PaddleOCR (OCR).

## 4. Resultados

**[PENDENTE — a preencher após a execução dos braços A–E.]** Esta seção conterá: tabela de resultados por configuração e tarefa (SAS, score SEO, F1, custo, latência, % escalonamento); curva de TCO/break-even; gráficos de latência com e sem decodificação restrita; e os testes estatísticos de equivalência. Nenhum resultado é reportado nesta versão do protocolo.

## 5. Discussão (resultados esperados)

Com base na literatura verificada, espera-se que: (i) na Tarefa B (extração estruturada), o SLM ajustado alcance paridade de F1 com o LLM, replicando [1]; (ii) a decodificação restrita eleve a SAS a níveis próximos de 100% e reduza a latência [3]; (iii) a cascata recupere a maior parte da lacuna de qualidade com escalonamento minoritário [7,9]; e (iv) a curva de TCO demonstre um ponto de break-even a partir do qual a execução local supera economicamente o consumo de API. A confirmação ou refutação dessas expectativas, incluindo a caracterização de onde o SLM falha, constitui a contribuição empírica do trabalho.

## 6. Conclusão

Apresentou-se o desenho e o protocolo experimental de uma prova de conceito que avalia a substituição de LLMs de fronteira por arquiteturas modulares de SLM em duas tarefas corporativas mensuráveis, com critérios de sucesso falsificáveis e execução em hardware de consumidor. A execução do protocolo e a análise dos resultados serão reportadas em versão subsequente, juntamente com o framework de decisão técnico-econômico-regulatório derivado das medições.

## Referências

[1] ZADENOORI, M. A. et al. *Does Model Size Matter? A Comparison of Small and Large Language Models for Requirements Classification*. arXiv:2510.21443, 2025.
[2] BELCÁK, P. et al. *Small Language Models are the Future of Agentic AI*. arXiv:2506.02153, 2025.
[3] GENG, S. et al. *Generating Structured Outputs from Language Models: Benchmark and Studies (JSONSchemaBench)*. arXiv:2501.10868, 2025.
[4] JHANDI, P. et al. *Small Language Models for Efficient Agentic Tool Calling*. arXiv:2512.15943, 2025.
[5] PHAM, N. T. et al. *SLM-Bench: A Comprehensive Benchmark of Small Language Models on Environmental Impacts*. Findings of EMNLP 2025; arXiv:2508.15478.
[6] CHEN, L.; ZAHARIA, M.; ZOU, J. *FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance*. TMLR, 2024; arXiv:2305.05176.
[7] ONG, I. et al. *RouteLLM: Learning to Route LLMs with Preference Data*. arXiv:2406.18665, 2024.
[8] LUO, Y. et al. *RouteLMT: Learned Sample Routing for Hybrid LLM Translation Deployment*. arXiv:2604.22520, 2026.
[9] HEMADRI, R. V. et al. *R2V-Agent: Teaching SLMs When to Ask for Help*. arXiv:2605.16604, 2026.
[10] DONG, Y. et al. *XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models*. arXiv:2411.15100, 2024.
[11] MARQUEZ AYALA, O. et al. *Fine-Tune an SLM or Prompt an LLM? The Case of Generating Low-Code Workflows*. arXiv:2505.24189, 2025.
[12] DETTMERS, T. et al. *QLoRA: Efficient Finetuning of Quantized LLMs*. NeurIPS 2023; arXiv:2305.14314.
[13] ZHANG, H.; HUANG, J. *Challenging GPU Dominance: When CPUs Outperform for On-Device LLM Inference*. arXiv:2505.06461, 2025.

*Todas as referências foram verificadas contra fonte primária (arXiv/ACL) em 31/05/2026. Itens em verificação não foram incluídos.*
