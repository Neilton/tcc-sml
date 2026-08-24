# PaddleOCR-VL 1.6 — comparação isolada no CORD-v1

Este diretório avalia o pipeline oficial completo `PaddleOCR-VL 1.6` como braço
`PO`, sem modificar o checkout `teste-sml` nem os resultados dos demais
modelos. Ele reutiliza exatamente os samples CORD congelados, o schema e o
avaliador dos experimentos comparáveis.

## O que este experimento mede

O PaddleOCR-VL 1.6 executa detecção de layout e reconhecimento de elementos;
ele não recebe o prompt CORD nem gera diretamente o JSON `total + items`.
Assim, o fluxo medido é:

```text
imagem -> PaddleOCR-VL 1.6 (layout + OCR, GPU) -> texto/layout bruto
       -> parser determinístico local fixo -> JSON CORD -> avaliador CORD
```

Cada previsão preserva o JSON bruto do pipeline em `raw_output`. O parser é
`deterministic_table_v2`, sem LLM adicional, sem reparo e sem valores
inventados. O adaptador somente reorganiza conteúdo retornado pelo pipeline;
se um campo não estiver presente, ele permanece nulo. Cada checkpoint relê a
saída bruta persistida e confirma que o JSON CORD pode ser reproduzido. Por
isso, o resultado é uma medida do **sistema local OCR + regras**, não uma
alegação de que o PaddleOCR-VL isoladamente seja um extrator JSON instruído.

## Protocolo congelado

- Pipeline oficial completo, `pipeline_version="v1.6"`, com layout ativo.
- RTX 5060 Ti em `gpu:0`; orientação e correção geométrica desligadas.
- Imagens originais e uma passagem por documento.
- Amostra N=5 pareada ao diagnóstico Qwen3-VL-8B; N=100 usa a validação CORD
  já congelada, somente após o gate N=5.
- Falhas de runtime, schema e parser permanecem no denominador.

## Ambiente e execução

Em GPU NVIDIA Blackwell, o runtime Paddle é instalado em ambiente separado:

```bash
uv venv --clear --python 3.12 .venv
uv pip install --python .venv/bin/python \
  paddlepaddle-gpu==3.2.1 \
  --index-url https://www.paddlepaddle.org.cn/packages/stable/cu129/
uv pip install --python .venv/bin/python -r requirements.txt
```

O primeiro uso baixa os pesos oficiais. Depois disso, a inferência é local.

```bash
.venv/bin/python run_paddleocr_vl_cord_smoke.py
```

Se o gate N=5 alcançar ao menos 2/5 documentos totalmente corretos, executar:

```bash
.venv/bin/python run_paddleocr_vl_cord_smoke.py --size 100
```

Os artefatos ficam em `runs/<run-id>/` como `PO-results.json`,
`PO-metrics.json`, `PO-metadata.json` e `validation-sample.json`.

## Limite de interpretação

O benchmark público de 96,33% do PaddleOCR-VL 1.6 é de parsing documental no
OmniDocBench v1.6. Não é uma métrica de extração estrita de `total + items` no
CORD-v1; somente este experimento poderá medir essa tarefa.

## Resultado do gate

O adaptador v2 consegue transformar de modo reprodutível as cinco saídas
brutas já preservadas, mas a nova execução ponta a ponta foi interrompida sem
o primeiro checkpoint após 258 s de geração. Portanto, ainda não há N=5 novo
válido nem N=100. Veja a análise e os artefatos em
[`RESULTADOS.md`](RESULTADOS.md).
