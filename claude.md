# Sobre o meu trabalho

Este trabalho de conclusao de curso analisa a transicao do uso de LLMs (Large Language Models) para SLMs (Small Language Models) em ambientes corporativos e academicos.

## Tema central

A pesquisa investiga se arquiteturas modulares com modelos menores (entre 1 e 7 bilhoes de parametros), combinadas com tecnicas como QLoRA e cascatas com roteamento inteligente, podem entregar desempenho comparavel ao de modelos grandes, com menor custo e menor latencia.

## Problema que o trabalho resolve

Muitas organizacoes usam LLMs via API, mas enfrentam:

- alto custo operacional
- latencia
- dependencia de provedores externos
- riscos de privacidade e conformidade (LGPD/GDPR)

O estudo busca mostrar em que cenarios os SLMs sao uma alternativa viavel e quando os LLMs ainda sao necessarios.

## Objetivo geral

Comparar desempenho tecnico e viabilidade economica entre LLMs e SLMs para propor criterios praticos de decisao arquitetural.

## Objetivos especificos

- identificar benchmarks relevantes para comparar modelos
- avaliar impacto de fine-tuning e QLoRA em SLMs
- modelar custos (inferencia, infraestrutura, manutencao, ajuste)
- propor diretrizes de selecao de arquitetura conforme requisitos de negocio

## Pergunta principal da pesquisa

Em que medida arquiteturas modulares baseadas em SLMs podem substituir grandes modelos fundacionais em tarefas especificas, reduzindo custo, latencia e risco de exposicao de dados?

## Contribuicao esperada

A principal contribuicao do trabalho e oferecer um framework de decisao que integre tres dimensoes:

- desempenho tecnico
- viabilidade economica (TCO)
- adequacao regulatoria

Com isso, o estudo ajuda empresas e instituicoes a escolher de forma mais objetiva entre usar LLMs, SLMs ou uma abordagem hibrida.

---

# Boas praticas e padrao esperado (documento vivo)

Referencia-padrao: TCC de Thais Hanashiro (2022), MESMO programa (MBA IABD ICMC/USP) e MESMO orientador (Prof. Dr. Alfredo Colenci Neto). E o melhor proxy do que o orientador espera. Arquivo em `material-apoio/TCC__IABD_Thais_Hanashiro_jun_2022_v3.pdf`.

## Estrutura esperada (do TCC de referencia)

1. Capa + folha de rosto + ficha catalografica
2. Resumo (PT) + Abstract (EN), ambos com Palavras-chave / Keywords  -> JA TENHO
3. Sumario
4. 1 Introducao: 1.1 Contextualizacao, 1.2 Justificativa e motivacao, 1.3 Questao de pesquisa e objetivos  -> JA TENHO
5. 2 Fundamentacao Teorica  -> JA TENHO (forte)
6. 2.x ESTADO DA ARTE com tabelas comparativas de estudos empiricos anteriores  -> FALTA (ver abaixo)
7. 3 Metodologia: 3.1 dataset/material, 3.2 experimentos, 3.2.1 configuracoes  -> FALTA (vazio)
8. 4 Resultados e Analises: tabela de resultados proprios vs baseline + figuras qualitativas + limitacoes  -> FALTA (vazio)
9. 5 Conclusao: sintese + limitacoes honestas + trabalhos futuros  -> FALTA (vazio)
10. Referencias (ABNT)  -> JA TENHO

## Principios metodologicos que o trabalho de referencia segue (e o meu deve seguir)

- PERGUNTA UNICA E RESPONDIVEL: a referencia faz UMA pergunta testavel. Devo estreitar minhas Q1/Q2/Q3 amplas para uma hipotese central verificavel (ex.: "a cascata SLM->LLM atinge a acuracia do LLM puro com <=30% do custo na tarefa de extracao estruturada").
- EXPERIMENTO CONTROLADO DE UMA VARIAVEL: a referencia muda so o backbone e mede o efeito. Meu equivalente = manter tarefa/dataset fixos e variar a arquitetura (LLM puro / SLM base / SLM+QLoRA / cascata).
- BASELINE EXPLICITO: a referencia compara contra os resultados publicados dos autores do dataset. Meu baseline = LLM de fronteira via API (teto de qualidade e custo).
- METRICAS DEFINIDAS NA TEORIA ANTES DOS RESULTADOS: precision/recall/mAP/IoU/FPS na referencia. No meu caso: schema adherence rate, F1 por campo, custo/1k consultas (USD), latencia p50/p95, % escalado, TCO por volume.
- LIMIAR DE ACEITACAO: a referencia mede latencia contra 0,033 s/img (tempo real). Devo definir meus limiares (ex.: custo-alvo, latencia-alvo, confianca minima para nao escalar).
- TABELAS E FIGURAS NUMERADAS COM FONTE: "Fonte: autoria propria" / "Fonte: adaptado de...". Devo gerar tabelas/figuras proprias, nao so citar de terceiros.
- LIMITACOES HONESTAS NA CONCLUSAO: a referencia admite falhas (objetos pequenos, inferencia lenta). Devo reportar onde a cascata falha e onde o LLM ainda e necessario.
- REPRODUTIBILIDADE: a referencia nomeia framework (detectron2) e usa dataset publico. Devo manter repo GitHub com codigo, schema, dados e scripts dos experimentos.

## Lacunas atuais do meu TCC (checklist de evolucao)

- [ ] Adicionar secao "Estado da Arte" com TABELA comparativa de estudos empiricos (FrugalGPT, phi-1.5, QLoRA, DeepSeek etc.): colunas autor / tecnica / tarefa-dataset / metrica / resultado. Hoje minha 2.5 e so texto.
- [ ] Estreitar a pergunta de pesquisa para UMA hipotese central testavel.
- [ ] Escrever Cap. 3 Metodologia: escolha e justificativa do dataset, desenho experimental (os braços A-E), configuracoes (modelos, hardware, hiperparametros QLoRA, framework: Ollama/vLLM/Unsloth), operacionalizacao das metricas.
- [ ] Definir baseline (LLM de fronteira) e limiares de aceitacao (custo, latencia, confianca de roteamento).
- [ ] Executar experimento e escrever Cap. 4: tabela resultados proprios vs baseline + figuras + analise estatistica de equivalencia (ex.: TOST) + limitacoes.
- [ ] Escrever Cap. 5 Conclusao com o framework de decisao (tecnico/economico/regulatorio) + limitacoes + trabalhos futuros.
- [ ] Corrigir numeracao do Sumario (2.2.1 esta faltando; pula para 2.2.2).
- [ ] Criar repositorio GitHub de reprodutibilidade (codigo + schema + dados + scripts).
- [ ] Gerar figuras/tabelas proprias com legenda numerada e fonte.

## Diferenca-chave de natureza

O TCC de referencia e EMPIRICO (treina modelos, mede, compara). O meu hoje e uma REVISAO DE LITERATURA que cita ganhos de terceiros (os 98% do FrugalGPT). Para atingir o mesmo padrao, preciso produzir EVIDENCIA PROPRIA medida por mim — esse e o salto principal de Cap. 3-4.
