# Estudo de caso: Qwen3-VL local versus Gemini Flash na extração CORD-v1

**Data do estudo:** 2026-08-22  
**Projeto:** `teste-sml`  
**Status:** estudo de caso exploratório reproduzível  
**Tarefa:** imagem de recibo CORD-v1 → JSON com `total` e `items`

## Resumo executivo

Este estudo registra uma comparação controlada entre o Qwen3-VL-4B executado
localmente e os modelos `google/gemini-3.7-flash` e `google/gemini-2.5-flash`
via OpenRouter. O objetivo não
foi declarar um vencedor universal, mas verificar se um modelo pequeno,
multimodal e local consegue executar uma tarefa documental específica sem
depender de um LLM externo e se um fine-tuning alinhado ao contrato CORD reduz a
distância para modelos de referência em gerações diferentes do Gemini Flash.

O Qwen base B acertou integralmente 39 de 100 documentos. O adapter legado C,
que não havia sido treinado para o contrato CORD, acertou 36. Depois foi criado
um adapter dedicado D com o schema e o prompt exatos da tarefa: D acertou 41.
O Gemini 3.7 acertou 63 e o Gemini 2.5 acertou 54, com três respostas não
parseáveis no segundo run. Portanto, o trabalho comprova viabilidade local e
um ganho modesto com adaptação específica, mas não comprova equivalência ou
proximidade global com o Gemini.

Também foram executados `openai/gpt-5.6-luna` e `openai/gpt-5-nano` via
OpenRouter. O Luna acertou 43 documentos e o Nano 27; ambos tiveram zero falhas
técnicas com `reasoning=low` e `max_tokens=2048`.

Em uma extensão executada em 2026-08-23, o `baidu/Qianfan-OCR` BF16 foi
avaliado localmente no mesmo sample, prompt, schema e avaliador. Ele acertou
47/100 documentos, o melhor ponto observado entre os modelos locais, acima do
Qwen D (41), da ablação DoRA (42), do GPT-5.6 Luna (43) e do GPT-5 Nano (27).
Permaneceu abaixo do Gemini 2.5 (54) e do Gemini 3.7 (63). As diferenças contra
Qwen, Luna e Gemini 2.5 não foram estatisticamente conclusivas em N=100; isso
não deve ser descrito como equivalência.

## 1. Pergunta e hipótese

### Pergunta

Um Qwen3-VL-4B local, ajustado especificamente para `total + items/menu` do
CORD-v1, consegue entregar resultado próximo ao Gemini 3.7 Flash no mesmo
conjunto de imagens?

### Hipóteses registradas

1. O Qwen3-VL base consegue executar a extração multimodal localmente e produzir
   JSON estruturado.
2. O adapter C legado não é uma comparação causal justa para CORD, pois foi
   treinado em outro schema OCR.
3. Um fine-tuning SFT específico do CORD melhora o Qwen em relação a B/C.
4. A proximidade com L precisa ser medida por pares no mesmo conjunto, não por
   validade de JSON, inspeção qualitativa ou comparação contra um gold genérico.

## 2. Dados e controle experimental

- Dataset: [CORD-v1](https://github.com/clovaai/cord), materializado localmente
  a partir do Parquet original.
- Splits oficiais: `train=800`, `validation=100`, `test=100`.
- Quatro linhas de treino foram excluídas por dois hashes de imagem com
  ground-truth conflitante, deixando 796 exemplos elegíveis no `train`.
- Gold limitado a `total` e `items/menu`; valores são preservados como texto e
  campos ausentes permanecem `null`.
- Treino D: 636 exemplos; validação interna: 160 exemplos; seed 42.
- Avaliação B/C/D/L: os mesmos 100 documentos do `validation`, mesma ordem e
  mesmo prompt/schema. O `test` oficial permaneceu fechado.
- Denominadores de campo variam porque documentos sem total ou sem determinado
  campo não são aplicáveis àquela métrica.

O manifesto e os locators preservam SHA-256 da imagem, Parquet, ground truth e
do próprio materializador. O Parquet bruto não foi regravado.

## 3. Configurações comparadas

| Braço | Configuração | Egress | Uso |
|---|---|---|---|
| B | Qwen3-VL-4B base | Não | baseline local |
| C | Qwen3-VL-4B + adapter legado | Não | comparação histórica, fora do contrato CORD |
| D | Qwen3-VL-4B + adapter SFT CORD | Não | experimento principal de adaptação |
| L37 | Gemini 3.7 Flash via OpenRouter | Sim, autorizado | referência multimodal externa |
| L25 | Gemini 2.5 Flash via OpenRouter | Sim, autorizado | referência Flash histórica mais antiga com endpoint ativo confirmado |
| L56 | GPT-5.6 Luna via OpenRouter | Sim, autorizado | referência OpenAI multimodal cost-sensitive |
| N5 | GPT-5 Nano via OpenRouter | Sim, autorizado | referência OpenAI de menor custo |
| QF | Qianfan-OCR BF16 | Não | candidato local especializado em document KIE |

A chave `OPENROUTER_API_KEY` é lida do `.env`. Nenhum resultado, log ou
metadata deste estudo contém a chave.

## 4. Implementação realizada

Foi criado um materializador SFT específico em
`ocr-routing-poc/cord_pilot/src/cord_pilot/sft.py`. Ele:

- seleciona somente `train` elegível;
- cria uma divisão interna determinística;
- materializa as imagens pelo locator Parquet;
- confere o hash SHA-256;
- grava mensagens multimodais no formato esperado pelo Qwen3-VL;
- preserva a proveniência de cada documento.

O treinador em `src/finetune_qlora.py` passou a aceitar
`--cord-train-data` e `--cord-val-data`, validar o schema CORD e salvar o adapter
em diretório separado. O adapter legado não foi sobrescrito.

O braço D foi adicionado ao runner local para carregar o novo adapter e registrar
seu hash na metadata. O treino utilizou 3 épocas, 240 passos, 39.321.600
parâmetros treináveis e `learning_rate=2e-6`. O melhor `eval_loss` interno foi
2,109 no checkpoint final.

## 5. Resultados verificados

| Métrica | B | C | D | L37 | L25 |
|---|---:|---:|---:|---:|---:|
| Documento completo | 39/100 (39,0%) | 36/100 (36,0%) | 41/100 (41,0%) | 63/100 (63,0%) | 54/100 (54,0%) |
| Total EM | 82/98 (83,7%) | 78/98 (79,6%) | 82/98 (83,7%) | 88/98 (89,8%) | 87/98 (88,8%) |
| Descrição EM | 147/221 (66,5%) | 159/221 (71,9%) | 161/221 (72,9%) | 201/221 (91,0%) | 180/221 (81,4%) |
| Quantidade EM | 186/210 (88,6%) | 185/210 (88,1%) | 188/210 (89,5%) | 200/210 (95,2%) | 181/210 (86,2%) |
| Valor EM | 189/220 (85,9%) | 171/220 (77,7%) | 189/220 (85,9%) | 199/220 (90,5%) | 185/220 (84,1%) |
| Falha técnica/parse | 0/100 | 0/100 | 0/100 | 0/100 | 3/100 |
| Mediana de geração | 9,06 s | 10,94 s | 13,55 s | 4,74 s | 4,53 s |

Na comparação pareada de completude documental:

- B versus D: ambos 39; somente D 2; somente B 0; ambos errados 59;
  McNemar exato `p=0,5000`.
- C versus D: ambos 29; somente D 12; somente C 7; ambos errados 52;
  McNemar exato `p=0,3593`.
- D versus L: ambos 35; somente D 6; somente L 28; ambos errados 31;
  McNemar exato `p=0,0001951`.

O D melhorou cinco pontos percentuais de completude sobre C e dois sobre B.
Em relação a L, ficou 22 pontos percentuais abaixo na métrica mais estrita.
D ficou relativamente próximo em total e valor, mas manteve uma diferença
grande em descrição e em completude documental.

### 5.1 Comparação com o Gemini Flash mais antigo disponível

O modelo usado como referência histórica foi exatamente
`google/gemini-2.5-flash`. No mesmo conjunto de 100 documentos, ele obteve
54/100 (54,0%) em completude, 87/98 (88,8%) em total, 180/221 (81,4%) em
descrição, 181/210 (86,2%) em quantidade e 185/220 (84,1%) em valor. A mediana
de geração foi 4,53 s; três das 100 respostas foram `invalid_json`.

O modelo `google/gemini-2.0-flash-001` também foi tentado como candidato mais
antigo, mas o OpenRouter respondeu `404 No endpoints found`. Ele não foi
incluído como resultado válido.

### 5.2 Comparação OpenAI: GPT-5.6 Luna versus GPT-5 Nano

| Métrica | GPT-5.6 Luna | GPT-5 Nano |
|---|---:|---:|
| Documento completo | 43/100 (43,0%) | 27/100 (27,0%) |
| Total EM | 81/98 (82,7%) | 82/98 (83,7%) |
| Descrição EM | 161/221 (72,9%) | 134/221 (60,6%) |
| Quantidade EM | 191/210 (91,0%) | 174/210 (82,9%) |
| Valor EM | 181/220 (82,3%) | 170/220 (77,3%) |
| Falha técnica/parse | 0/100 | 0/100 |
| Mediana de geração | 4,43 s | 6,12 s |

O Luna venceu o Nano em completude por 16 pontos percentuais. Na análise
pareada, ambos foram corretos em 22 documentos; somente o Luna foi correto em
21; somente o Nano em 5; ambos erraram em 52 (`p=0,0025`). O custo estimado foi
US$ 0,0747 para o Luna e US$ 0,0291 para o Nano.

### 5.3 Extensão local: Qianfan-OCR

| Métrica | Qianfan-OCR local | Qwen D | Qwen DoRA | Gemini 3.7 | Gemini 2.5 | GPT-5.6 Luna |
|---|---:|---:|---:|---:|---:|---:|
| Documento completo | **47/100 (47,0%)** | 41/100 (41,0%) | 42/100 (42,0%) | 63/100 (63,0%) | 54/100 (54,0%) | 43/100 (43,0%) |
| Total EM | 85/98 (86,7%) | 82/98 (83,7%) | 83/98 (84,7%) | 88/98 (89,8%) | 87/98 (88,8%) | 81/98 (82,7%) |
| Descrição EM | 174/221 (78,7%) | 161/221 (72,9%) | 162/221 (73,3%) | 201/221 (91,0%) | 180/221 (81,4%) | 161/221 (72,9%) |
| Quantidade EM | 189/210 (90,0%) | 188/210 (89,5%) | 189/210 (90,0%) | 200/210 (95,2%) | 181/210 (86,2%) | 191/210 (91,0%) |
| Valor EM | 178/220 (80,9%) | 189/220 (85,9%) | 188/220 (85,5%) | 199/220 (90,5%) | 185/220 (84,1%) | 181/220 (82,3%) |
| Falha técnica/parse | 0/100 | 0/100 | 0/100 | 0/100 | 3/100 | 0/100 |
| Mediana de geração | **3,67 s** | 13,55 s | 27,62 s | 4,74 s | 4,53 s | 4,43 s |

Na completude pareada, Qianfan contra D teve 13 acertos exclusivos contra 7 de
D (`p=0,2632`); contra DoRA, 10 contra 5 (`p=0,3018`); contra Luna, 15 contra
11 (`p=0,5572`). Contra Gemini 2.5, Qianfan teve 9 acertos exclusivos e Gemini
16 (`p=0,2295`), o que não prova equivalência. Gemini 3.7 permaneceu
significativamente melhor, com 21 acertos exclusivos contra 5 do Qianfan
(`p=0,00249`). O Qianfan superou significativamente o GPT-5 Nano
(`p=0,000180`).

### 5.4 Extensão no `test` oficial

Qianfan foi executado posteriormente nos mesmos 100 documentos do teste final. Obteve 42%, contra 53% do Gemini 3.7: diferença −11 p.p., IC95% `[−20; −2]`, McNemar `p=0,0266`. Qwen DoRA obteve 32% contra 53%: diferença −21 p.p., IC95% `[−31; −11]`, `p=0,000104`. Os contrastes principais são cada modelo local contra Gemini; Qianfan×Qwen permanece descritivo. O relatório completo está em `../results/2026-08-23-three-model-final-test.md`.

## 6. Interpretação e limites

### O que foi demonstrado

- Um VLM pequeno local pode executar a tarefa inteira com zero falhas técnicas.
- A validade do JSON não é o gargalo: B/C/D tiveram 100% de sucesso técnico.
- Alinhar prompt, schema, gold e treino ao CORD produz ganho mensurável sobre o
  adapter legado.
- Um modelo local especializado em document KIE, o Qianfan-OCR, elevou o melhor
  ponto local de 42% para 47% e reduziu a distância para o Gemini 2.5 a 7 pp.
- A comparação contra L agora é uma comparação real, no mesmo conjunto e com a
  mesma definição de tarefa.

### O que não foi demonstrado

- Não foi demonstrada equivalência entre nenhum modelo local e Gemini.
- O `test` oficial foi executado, mas não foi demonstrada generalização fora de CORD-v1; a inclusão de Qianfan no teste é extensão retrospectiva.
- Não foram medidos custo total de propriedade, energia ou egress como estudo
  operacional completo.
- O resultado D é de uma única receita de fine-tuning; não é uma busca completa
  de hiperparâmetros.
- O `validation` usado na comparação é exploratório e não substitui um teste
  confirmatório independente.

## 7. Decisão arquitetural resultante

O estudo apoia uma arquitetura seletiva, não a substituição incondicional do
LLM:

```text
imagem → Qianfan/Qwen local → schema + verificadores semânticos
                            ├─ confiança alta: entrega local
                            ├─ confiança baixa: Gemini/OpenRouter
                            └─ caso ambíguo: revisão humana
```

Encerrada a busca de checkpoints, o próximo experimento recomendado é
implementar verificador/reranker semântico
para detectar duplicação de itens, contagem implausível, prefixos espúrios e
totais inventados. Em seguida, calibrar um roteador em conjunto separado e
medir qualidade do sistema misto, taxa de fallback, custo real e egress.

## 8. Reprodução

A partir de `teste-sml`:

```bash
# preparar SFT CORD
PYTHONPATH=ocr-routing-poc/cord_pilot/src \
  .venv/bin/python -m cord_pilot.sft \
  --output ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1

# validar o dataset sem treinar
.venv/bin/python src/finetune_qlora.py \
  --cord-train-data ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/train.jsonl \
  --cord-val-data ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/model_val.jsonl \
  --validate-only --epochs 3

# executar a avaliação D já treinada
cd ocr-routing-poc/cord_pilot
PYTHONPATH=src ../../.venv/bin/python -m cord_pilot.local_pilot \
  --arm D --size 100 --seed 20260816 \
  --run-id 2026-08-22-cord-dedicated-validation-n100 \
  --project-root ../.. \
  --adapter-path ../../adapters/qwen3-vl-cord-v1-total-items

# verificar toda a suíte
cd ../..
.venv/bin/python -m pytest -q
```

## 9. Artefatos e rastreabilidade

- [Protocolo SFT CORD](../results/2026-08-22-cord-sft-protocol.md)
- [Relatório comparativo B/C/D/L](../results/2026-08-22-cord-v1-bc-vs-gemini37.md)
- [Dataset SFT manifest](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-sft-v1/dataset_manifest.json)
- [Resultados D](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/D-results.json)
- [Resultados Gemini 2.5](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini25-validation-n100/L-results.json)
- [Metadata Gemini 2.5](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini25-validation-n100/L-metadata.json)
- [Resultados GPT-5.6 Luna](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gpt56luna-validation-n100/L-results.json)
- [Resultados GPT-5 Nano](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gpt5nano-validation-n100/L-results.json)
- [Métricas D](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/D-metrics.json)
- [Metadata D](../../ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-dedicated-validation-n100/D-metadata.json)
- [Manifesto de treino do adapter D](../../adapters/qwen3-vl-cord-v1-total-items/training_manifest.json)
- [Resultado Qianfan-OCR](../results/2026-08-23-qianfan-ocr-cord-v1.md)

## Veredito do caso

O resultado defensável é: **modelos locais são viáveis para esta tarefa; o
Qianfan-OCR produziu o melhor ponto local, 47%, e superou os pontos observados
de GPT-5.6 Luna e GPT-5 Nano, mas ainda não alcançou o Gemini 3.7 Flash em
qualidade global**. A distância para o Gemini 2.5 caiu para 7 pp, porém o estudo
não pré-registrou uma margem de equivalência e não prova paridade. O caso deve
ser usado como evidência de viabilidade, especialização e desenho de
roteamento.
