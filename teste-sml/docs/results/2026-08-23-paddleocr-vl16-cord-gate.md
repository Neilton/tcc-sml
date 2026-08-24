# PaddleOCR-VL 1.6 — gate de comparabilidade CORD-v1

O `PaddleOCR-VL 1.6` foi executado localmente em RTX 5060 Ti com
`paddleocr 3.7.0` e o pipeline completo (layout + OCR). O teste foi isolado em
`/home/neilton/dev/tcc-sml/paddleocr-vl-comparison` e reutilizou o N=5 CORD
congelado.

Ele não entra na tabela de qualidade dos modelos: o produto oficial retorna
layout/OCR, não o contrato JSON `total + items`. O adaptador
`deterministic_table_v2` só reorganiza valores visíveis na saída bruta e os
revalida após persistência; ele não completa nem calcula campos ausentes. Ao
reprocessar as cinco inferências brutas anteriores, obteve 1/5 documento
completo, total 3/4, descrição 4/8, quantidade 3/8 e valor 7/8. Este é um
diagnóstico de adaptação, não uma nova medição N=5.

Uma nova N=5 ponta a ponta com esse adaptador foi interrompida sem o primeiro
checkpoint após 258 s de inferência no mesmo primeiro recibo que antes havia
completado. Assim, ainda não há N=5 válido ou N=100 para o Paddle; não se
reporta o `0/5` técnico antigo como acurácia do modelo.

O achado operacional é válido: a execução completa teve cauda de latência de
123,73 s e 239,79 s nos dois recibos densos, embora os três primeiros tenham
levado 2,92 s, 4,02 s e 3,72 s. Isso a torna inadequada como rota local rápida
sem um desenho de sistema diferente.

Evidência detalhada e hashes:
[`paddleocr-vl-comparison/RESULTADOS.md`](../../../paddleocr-vl-comparison/RESULTADOS.md).
