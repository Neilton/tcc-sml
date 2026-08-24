# Avaliação do projeto PaddleOCR para o TCC

Data da auditoria: 23 ago. 2026.

## Resposta curta

O PaddleOCR pode contribuir para o trabalho, mas é necessário separar três produtos:

1. `PaddleOCR-VL 1.6` (0,9B): parsing de layout e reconhecimento de elementos;
2. `PP-StructureV3`: parsing estrutural com coordenadas mais granulares;
3. `PP-ChatOCRv4`: KIE por chaves usando OCR, um LLM e, opcionalmente, um MLLM.

Somente o terceiro foi projetado para devolver pares chave–valor. Como ele depende de outro modelo generativo, não é correto atribuir sua qualidade ao PaddleOCR-VL 0,9B isolado.

## Estado oficial verificado

- Repositório: `PaddlePaddle/PaddleOCR`, licença Apache-2.0.
- Release estável consultada: `v3.7.0`, publicada em 11 jun. 2026.
- A release 3.7.0 introduz PP-OCRv6; o candidato documental usado localmente permanece PaddleOCR-VL 1.6.
- PaddleOCR-VL 1.6 foi publicado em 28 maio 2026 e o preprint reporta 96,33% no OmniDocBench v1.6.
- O benchmark mede parsing documental, texto, fórmulas, tabelas e ordem de leitura; não mede o contrato CORD `total + items`.
- A documentação do PP-Structure informa que o KIE da geração V2 será descontinuado e recomenda PP-ChatOCRv4.
- PP-ChatOCRv4 aceita uma lista de chaves e retorna um dicionário de chave–valor, mas requer um serviço LLM. O serviço pode ser Qianfan ou um endpoint local compatível com OpenAI; o MLLM é opcional.

## Compatibilidade com o experimento

| Opção | Fluxo | O que mede | Pode entrar como SLM 0,9B? |
|---|---|---|---|
| PO-A | PaddleOCR-VL 1.6 → parser determinístico | sistema local OCR/layout + regras | sim, se parser e contrato forem congelados; não como modelo isolado |
| PO-B | PaddleOCR-VL 1.6 ajustado no CORD → JSON | novo modelo local especializado | potencialmente, após treino e teste separados |
| PO-C | PP-ChatOCRv4 → LLM local → chave–valor | arquitetura local composta | não como 0,9B isolado; registrar ambos os modelos |
| PO-D | PP-ChatOCRv4 → serviço Qianfan/cloud | arquitetura híbrida | não; há custo e egress externos |

## Evidência local já existente

O ambiente isolado confirmou RTX 5060 Ti, `paddleocr 3.7.0`, `paddlepaddle-gpu 3.2.1`, CUDA e `pipeline_version="v1.6"`. As saídas brutas continham texto e tabelas reais. O parser determinístico reprocessou cinco saídas preservadas sem preencher valores ausentes e obteve 1/5 documento integralmente correto. Isso é diagnóstico de `PaddleOCR-VL + regras`, não nova inferência N=5.

A nova tentativa ponta a ponta não concluiu o primeiro documento em 258 segundos. Por isso não há resultado comparável N=5 novo, nem autorização para N=100.

## Possível causa operacional e teste controlado

O procedimento manual usado localmente coincide com o guia oficial Blackwell: PaddlePaddle GPU 3.2.1 para CUDA 12.9 e `paddleocr[doc-parser]`. O mesmo guia lista RTX 5060 Ti, mas declara que precisão e velocidade foram verificadas somente na RTX 5070 e recomenda a imagem Docker oficial para reduzir problemas de ambiente.

O guia também recomenda um serviço VLM com vLLM ou SGLang para melhorar desempenho além da configuração padrão. Assim, a próxima investigação operacional deve comparar uma única imagem, após warm-up, em duas configurações oficiais:

1. backend Paddle atual;
2. backend vLLM em ambiente/container oficial `sm120`.

O teste deve manter imagem, pipeline, parâmetros e parser idênticos e registrar latência por estágio. Alterar `max_new_tokens` ou reduzir resolução sem ablação separada confundiria o diagnóstico.

## Recomendação

Não executar N=100 agora. A sequência mais defensável é:

1. reproduzir N=1 e N=5 no container oficial Blackwell com vLLM, preservando saída bruta;
2. se a cauda de latência desaparecer, repetir o gate `PaddleOCR-VL + parser determinístico`;
3. se a qualidade continuar abaixo do gate, escolher entre SFT do 0,9B no CORD ou encerrar PO-A como resultado negativo;
4. avaliar PP-ChatOCRv4 somente como novo sistema composto, com o modelo LLM local explicitamente nomeado e sem usar o `final_test` para desenvolvimento.

Entre as alternativas, PO-B é a pergunta científica mais limpa sobre capacidade do SLM. PO-C é a opção de engenharia mais próxima da função KIE oferecida atualmente pelo projeto, mas já testa uma arquitetura de múltiplos modelos.

## Fontes primárias

- Repositório oficial: <https://github.com/PaddlePaddle/PaddleOCR>
- Release 3.7.0: <https://github.com/PaddlePaddle/PaddleOCR/releases/tag/v3.7.0>
- Guia PaddleOCR-VL: <https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL.html>
- Guia Blackwell: <https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/pipeline_usage/PaddleOCR-VL-NVIDIA-Blackwell.en.md>
- PP-ChatOCRv4: <https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-ChatOCRv4.html>
- Preprint PaddleOCR-VL 1.6: <https://arxiv.org/abs/2606.03264>
- Evidência local: `paddleocr-vl-comparison/RESULTADOS.md`
