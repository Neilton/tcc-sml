# Resultado — GLM-OCR no CORD-v1 (smoke N=5)

## Escopo

Este é o braço `G`: `zai-org/GLM-OCR` (0,9B), em BF16 e GPU local, por
inferência direta `Transformers`. Ele usa o mesmo sample congelado do
diagnóstico Qwen3-VL-8B, o mesmo prompt e o mesmo schema CORD.

| Item | Valor verificado |
|---|---|
| Run GLM | `2026-08-23-glm-ocr-cord-smoke-n5-transformers-cu130` |
| Sample SHA-256 | `53a1dc5563fbd0db8e09d2a9bb75473b3a16fa9b4d5a15cc32e7a1f6b06ffad5` |
| Prompt SHA-256 | `2b4385249cc2885ef6cbf8bd849fa02206b924ea1bbba8cf6437694dfc75c6e2` |
| Schema SHA-256 | `2a1c54806d7ffa0663815497299408e2b31b66ea2bfa29cb4171e1dce2eed9bf` |
| Inferência | local, sem rede; imagens não saíram da máquina |

## Comparação pareada disponível (N=5)

| Modelo | Precisão | Completo | Total EM | Descrição EM | Qtd. EM | Valor EM | Falha de schema/runtime | Mediana de geração |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-VL-8B-Instruct base | 4-bit | 1/5 (20,0%) | 3/4 (75,0%) | 5/8 (62,5%) | 6/8 (75,0%) | 7/8 (87,5%) | 0/5 | 9,560 s |
| GLM-OCR | BF16 | 1/5 (20,0%) | 2/4 (50,0%) | 4/8 (50,0%) | 1/8 (12,5%) | 3/8 (37,5%) | 1/5 (20,0%) | 3,175 s |

Fontes dos artefatos: o Qwen está em
`../teste-sml/ocr-routing-poc/cord_pilot/runs/2026-08-23-cord-qwen3vl8b-base-diagnostic-n5/`;
o GLM está em `runs/2026-08-23-glm-ocr-cord-smoke-n5-transformers-cu130/`.

## Leitura correta

- O GLM-OCR **executou localmente** e retornou JSON para os cinco documentos.
- O resultado não mostra ganho de qualidade neste prompt/schema CORD: ele empatou
  em completude (1/5), mas ficou abaixo do Qwen3-VL-8B nos quatro campos.
- A latência de geração do GLM foi menor neste smoke, mas N=5 não sustenta uma
  conclusão de produção, custo ou paridade.
- O quarto documento devolveu `subtotal` e `tax`, propriedades fora do schema;
  por isso conta como `schema_invalid` e continua no denominador. Não foi removido.
- Ambos os braços são multimodais imagem→modelo. Esta comparação não prova
  desempenho de um SLM que receba apenas OCR textual, nem proximidade a Gemini
  ou OpenAI.

## Diagnósticos de runtime (não entram na tabela)

1. SGLang 0.5.18 não registrou `GlmOcrForConditionalGeneration`.
2. vLLM 0.27.1 reconheceu a arquitetura, mas o motor V1 falhou com `UVA is not
   available` no WSL/Windows desta máquina.
3. A primeira passagem do runner usou acidentalmente o Python do projeto antigo
   (Torch 2.10). Seus artefatos permanecem em
   `runs/2026-08-23-glm-ocr-cord-smoke-n5/` somente para auditoria e não foram
   usados nesta comparação. O run acima foi refeito pelo ambiente isolado,
   Torch 2.13.0+cu130 e Transformers 5.12.1.
