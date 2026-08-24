# Especificação de métricas e análise estatística

## Unidade e denominador

A unidade pareada é o documento. Todo documento elegível do `final_test` produz uma linha por braço. JSON inválido, falha de schema, OOM, timeout, resposta parcial e erro de API permanecem no denominador e contam como incorretos na métrica primária. Não usar análise complete-case como resultado principal.

## Métrica primária

**Taxa de documento semanticamente integralmente correto:** proporção de documentos em que todos os campos aplicáveis obrigatórios coincidem com o gold após normalização congelada e nenhuma regra de consistência falha. Campo não aplicável não penaliza; campo aplicável ausente ou inventado penaliza.

## Métricas secundárias

- exact match normalizado por campo;
- macro-F1 somente entre campos/classes aplicáveis, com definição de macro explicitada;
- taxa de documento 100% correto por template conhecido/não visto;
- validade JSON/schema e consistência, reportadas separadamente de correção semântica;
- latência ponta a ponta e por etapa, mediana/p95;
- falha operacional por tipo;
- custo marginal e custo por documento correto;
- `no_external_transfer_rate = documentos sem qualquer payload externo / documentos elegíveis`;
- volume de bytes/documentos enviados externamente e taxa de revisão humana.

## Normalização

Datas em ISO 8601; moeda em ISO 4217; valores com `Decimal`; strings com Unicode normalizado, espaços colapsados e casefold somente onde semanticamente válido. Não remover dígitos ou sinais que mudem identidade. O normalizador é versionado e congelado em `model_val`, nunca ajustado no teste.

## Não inferioridade e incerteza

A comparação SLM/QLoRA versus LLM-only é de não inferioridade somente após o orientador justificar margem **Δ** em unidades da métrica primária. Δ permanece **não decidido**. Não escolhê-lo com base no `final_test`.

Reportar diferença pareada entre braços e IC bilateral por bootstrap agrupado por estabelecimento/template. A unidade de reamostragem é o cluster; documentos permanecem pareados entre braços. Seeds, número de reamostragens e método de intervalo devem ser congelados. Testes secundários são exploratórios ou recebem controle de multiplicidade pré-declarado.

## Tamanho amostral

Será calculado antes da coleta oficial a partir de Δ, poder, alfa, taxa esperada e correlação pareada estimada no `pilot`, com inflação por efeito de cluster. As 1.003 imagens brutas não constituem automaticamente amostra válida nem definem poder.

