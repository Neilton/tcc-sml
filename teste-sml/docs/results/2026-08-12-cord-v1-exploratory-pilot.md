# Resultados preliminares — piloto exploratório CORD-v1 N=5

**Status:** exploratório/preliminar; não é validação do schema integral do TCC.  
**Fluxo avaliado:** imagem → Qwen3-VL multimodal. **Não** é evidência de OCR textual → SLM.  
**Amostra:** cinco documentos do split oficial `validation`, seed 20260816, seleção congelada por SHA-256 antes das previsões. O split `test` não foi acessado para decisões ou resultados.

## Braços executados

- **B:** snapshot base local `24b9da6f9f8fddac102e2240fa0d073f98c65b75`.
- **C:** mesmo snapshot, processor, prompt, schema e parâmetros, com adapter SHA-256 `bace4499372ff2652f92360b9b43583064567a10dc26904ed48606cbb712e235`.
- Uma geração determinística por documento, sem reparo. Offline hard gate ativo; nenhuma API, OpenRouter, Ollama, cloud ou egress.
- Não foram executados nesta amostra: OCR+regras, cascata/fallback e LLM-only.

## Resultados observados

| Métrica | B base | C adapter |
|---|---:|---:|
| N | 5 | 5 |
| JSON/schema válido | 5/5 | 5/5 |
| Documento integralmente correto | 2/5 (40%) | 2/5 (40%) |
| Total string EM, aplicáveis | 3/4 (75%) | 3/4 (75%) |
| Invenção de total quando ausente | 1/1 | 1/1 |
| Item description EM, aplicáveis | 6/8 (75%) | 6/8 (75%) |
| Item quantity EM, aplicáveis | 6/8 (75%) | 8/8 (100%) |
| Item amount string EM, aplicáveis | 7/8 (87,5%) | 7/8 (87,5%) |
| Falha técnica | 0/5 | 0/5 |
| Latência de geração, mediana [mín.–máx.] | 9,93 s [6,52–15,45] | 10,67 s [6,58–16,95] |
| Tempo de load | 5,76 s | 6,46 s |
| Pico torch allocated observado | 5.020.981.760 bytes | 5.273.278.976 bytes |
| Pico torch reserved observado | 5.150.605.312 bytes | 5.651.824.640 bytes |
| Pico NVML used observado | 9.118.416.896 bytes | 9.153.019.904 bytes |

Todos os parâmetros, buffers e principais tensores auditados ficaram em `cuda:0`; não houve offload silencioso para CPU. Pré/pós-processamento, leitura de Parquet/imagem, processor/tokenização, I/O e serialização ocorreram em CPU/RAM. O runtime informou Flash Attention 2 indisponível e usou XFormers; isso deve permanecer no registro de ambiente.

## Interpretação permitida

Nos cinco documentos, B e C produziram JSON válido em todos os casos. C acertou duas quantidades a mais que B, mas os dois tiveram a mesma taxa de documento completo, total e demais campos. Com N=5, uma única amostra de validation e sem repetição por seed, essa diferença é apenas descritiva. Não demonstra equivalência, não inferioridade, efeito causal do QLoRA, generalização, qualidade de OCR nem vantagem econômica.

O erro mais importante é a invenção de total no único documento cujo gold não possui `total_price`, ocorrida nos dois braços. Isso reforça a necessidade de schema com aplicabilidade, validação semântica, roteamento/revisão humana e amostra maior.

## Limitações

- Gold automático derivado do CORD somente para `total + items/menu`; não é gold humano.
- Subitens, descontos, `unitprice`, `itemsubtotal` e schema integral do TCC estão fora do alvo.
- Matching de itens é ordenado por posição.
- Ausência de braços R, LLM-only e cascata impede responder à pergunta comparativa final.
- Amostra pequena e dirigida para smoke operacional; não há IC, teste de hipótese ou conclusão de não inferioridade.
- O adapter legado foi treinado em corpus pequeno/misto e continua exploratório.

## Artefatos auditáveis

- Manifesto e freeze: `ocr-routing-poc/cord_pilot/runs/2026-08-12-manifest/`.
- B N=5: `ocr-routing-poc/cord_pilot/runs/audit/B-n5-success-001/`.
- C N=5: `ocr-routing-poc/cord_pilot/runs/audit/C-n5-success-001/`.
- Smokes: `ocr-routing-poc/cord_pilot/runs/audit/B-smoke-success-001/` e `C-smoke-success-001/`.
- Tentativa B interrompida: `ocr-routing-poc/cord_pilot/runs/audit/B-smoke-timeout-10s-reconstructed/attempt.json`; campos não observados permanecem nulos e o registro é explicitamente reconstruído.

## Próximo gate

Antes de qualquer uso de `test`, congelar também avaliador, audit metadata completo e política de execução. A validação final continua dependente de braço LLM-only, gold de domínio, margem Δ, tamanho amostral e política LGPD/egress. Nenhum desses pontos foi resolvido pelo piloto.
