# GLM-OCR — comparação isolada no CORD-v1

Este diretório é independente de `teste-sml`. Ele mede o `zai-org/GLM-OCR`
como braço `G`, usando exatamente os cinco documentos congelados do smoke
Qwen3-VL-8B e o mesmo prompt/schema CORD.

## Ambiente e pesos

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install "transformers>=5.3.0" "torch>=2.10" accelerate pillow jsonschema huggingface_hub
huggingface-cli download zai-org/GLM-OCR --local-dir models/GLM-OCR
```

O experimento executa, por padrão, a inferência direta oficial por
`Transformers` (BF16, GPU). O host WSL desta máquina não disponibiliza UVA ao
motor V1 do vLLM; o SGLang instalado também não registra a arquitetura
`GlmOcrForConditionalGeneration`. Ambos são registrados como limitações de
runtime, sem alterar os dados do teste.

## Smoke CORD N=5

Com os pesos locais presentes:

```bash
/home/neilton/dev/tcc-sml/glm-ocr-comparison/.venv/bin/python run_glm_cord_smoke.py
```

Os artefatos são gravados em `runs/<run-id>/` como `G-results.json`,
`G-metrics.json` e `G-metadata.json`.

O resultado executado e a comparação pareada N=5 estão em
[`RESULTADOS.md`](RESULTADOS.md). O smoke é exploratório; não deve ser
interpretado como validação estatística ou evidência de paridade com LLMs de
nuvem.

O download dos pesos é a única ação de rede. A inferência é local e as imagens
CORD não deixam a máquina.
