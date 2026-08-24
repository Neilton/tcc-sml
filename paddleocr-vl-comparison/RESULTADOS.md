# Resultado do gate — PaddleOCR-VL 1.6 no CORD-v1

## Decisão

O `PaddleOCR-VL 1.6` **não avança para N=100 ainda**. Ele foi instalado e
executado localmente na RTX 5060 Ti, mas o pipeline completo é um sistema de
OCR/layout, não um extrator de JSON `total + items` instruído. O adaptador v2
é determinístico e não inventa dados, porém a nova inferência N=5 não concluiu
o primeiro documento dentro do limite operacional observado.

Isso não demonstra que o OCR do modelo seja ruim. As saídas brutas contêm
tabelas legíveis, por exemplo `2 CHOCOLATE ECLAIR`, `26,000` e `TOTAL 26,000`.
Ele demonstra que, sem um componente KIE adicional treinado e avaliado em
separado, esse pipeline não responde à tarefa estrita deste experimento.

## Ambiente confirmado

- GPU: NVIDIA GeForce RTX 5060 Ti, 16.311 MiB de VRAM.
- Runtime: `paddlepaddle-gpu 3.2.1`, CUDA habilitado e tensor alocado em
  `Place(gpu:0)`.
- Pipeline: `paddleocr 3.7.0`, `PaddleOCR-VL 1.6`, `PP-DocLayoutV3`,
  `pipeline_version="v1.6"`, layout ativo.
- Pesos locais: `/home/neilton/.paddlex/official_models/PaddleOCR-VL-1.6`.
- Amostra: os mesmos cinco documentos CORD congelados dos diagnósticos
  comparáveis; SHA-256
  `53a1dc5563fbd0db8e09d2a9bb75473b3a16fa9b4d5a15cc32e7a1f6b06ffad5`.

## Execuções preservadas

| Run | Status | Interpretação |
|---|---|---|
| `2026-08-23-paddleocr-vl16-cord-smoke-n5` | diagnóstico inválido | O primeiro adaptador ignorava `parsing_res_list`. |
| `...-parser-v2` | interrompido, sem previsões | `max_new_tokens=512` introduziu uma rota de geração anormalmente lenta; não é configuração oficial adotada. |
| `...-parser-v3-defaults` | diagnóstico inconsistente | Preservou saída bruta, mas os campos serializados ficaram vazios apesar de tabelas presentes. |
| `...-parser-v4-nocache` | inferência bruta preservada; serialização inválida | Tem tabelas OCR reais, mas os campos CORD gravados ficaram nulos. |
| `...-deterministic-v2` | interrompido sem checkpoint | Mesmo N=5, adaptador v2; a primeira inferência ultrapassou 258 s sem gerar saída e o processo foi encerrado. |

As cinco saídas brutas de `...-parser-v4-nocache` foram reprocessadas em
memória pelo `deterministic_table_v2`. Cada `parsed_output` foi então
reproduzido novamente a partir de seu `raw_output`; nenhum valor foi somado,
completado ou obtido fora da saída do Paddle. Esse diagnóstico gerou: total
3/4, descrição 4/8, quantidade 3/8, valor 7/8 e documento completo 1/5.
Ele **não é uma nova execução N=5**, pois reutiliza inferência e latências do
artefato antigo; serve apenas para demonstrar que o adaptador transforma, e
não inventa, os dados já retornados pelo modelo.

Mesmo no nível operacional, a latência teve cauda incompatível com a hipótese
de roteamento rápido: 2,92 s, 4,02 s, 3,72 s, 123,73 s e 239,79 s; mediana
4,02 s e máximo 239,79 s. O artefato está em
`runs/2026-08-23-paddleocr-vl16-cord-smoke-n5-parser-v4-nocache/`.

## Consequência para o TCC

O candidato local comparável permanece `baidu/Qianfan-OCR`, que executou o
contrato JSON diretamente e teve resultado N=100 auditável. O PaddleOCR-VL
1.6 continua fora do ranking de qualidade CORD até completar uma nova N=5
ponta a ponta com o adaptador v2. A falha atual não permite atribuir uma nota
de qualidade ao modelo; ela é uma limitação operacional de geração nesta
configuração/hardware.

Uma continuação legítima seria avaliar `PaddleOCR-VL 1.6 + componente KIE`
como novo sistema, com dados de calibração e teste separados. Isso não deve
ser tratado como “apenas mais um modelo” nem usado para substituir os
resultados Qianfan/Gemini.
