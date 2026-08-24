# Congelamento de escopo mínimo S-L-H

Data: 2026-08-23  
Estado do congelamento: escopo e evidência de calibração registrados antes do teste; execução final concluída e anexada abaixo  
Dataset primário: CORD-v1  
Métrica primária: `document_complete_rate`

## Decisão

O caminho crítico passa a usar três papéis canônicos:

- **S — local:** melhor candidato local já medido, Qwen3-VL-4B 4-bit com adapter DoRA treinado nos 796 exemplos elegíveis do `train` oficial;
- **L — externo:** `google/gemini-3.7-flash` via OpenRouter;
- **H — híbrido:** aceita S ou chama L conforme artefato de roteamento calibrado e congelado sem acesso ao gold do teste.

> **Correção de auditoria posterior:** a frase “melhor candidato local” estava incorreta. Qianfan-OCR já havia obtido 47/100 na mesma validação antes do congelamento, contra 42/100 do Qwen DoRA. O escopo original Qwen/L/H-Qwen foi preservado como evidência histórica; Qianfan foi executado posteriormente no `test` como segundo braço local e reportado separadamente em `2026-08-23-three-model-final-test.md`.

O identificador histórico `D` permanece nos arquivos do adapter dedicado/DoRA. Ele não será reutilizado para nomear o roteador, evitando confusão entre ajuste do modelo e decisão híbrida. B, C e os demais modelos já executados permanecem como ablações exploratórias; novo QLoRA/DoRA, R, energia medida, TCO completo, múltiplos domínios e múltiplos LLMs ficam fora do caminho crítico.

## Contrato congelado

| Item | Valor |
|---|---|
| Modalidade | imagem → JSON; sem OCR textual intermediário |
| Base local | `unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit` |
| Snapshot local | `24b9da6f9f8fddac102e2240fa0d073f98c65b75` |
| Adapter S | `adapters/qwen3-vl-cord-v1-total-items-all796-dora` |
| SHA-256 do adapter | `7060d937634296961e0ae0f5a7efc1faa0afed0301e9fc89d6bb5b2607e2cfc5` |
| Geração local | `do_sample=false`, `max_new_tokens=512`, `use_cache=true` |
| Modelo L | `google/gemini-3.7-flash` |
| Limite de saída L | `max_tokens=512` |
| Prompt SHA-256 | `2b4385249cc2885ef6cbf8bd849fa02206b924ea1bbba8cf6437694dfc75c6e2` |
| Schema SHA-256 | `2a1c54806d7ffa0663815497299408e2b31b66ea2bfa29cb4171e1dce2eed9bf` |
| Manifest SHA-256 | `c2c757461d028fa131cb2dbd9b2c1e0394405d22063a68f4d1506be405b1a9d2` |
| Sample de calibração | CORD-v1 `validation`, N=100, seed `20260816` |
| Sample SHA-256 | `d73bc7e354c73256948327d920f3306a22ea7b9c9b242c16b3058d081fb2405c` |
| Política de falha | timeout, erro de API, OOM, JSON inválido e saída ausente permanecem no denominador |

Os runs S e L têm os mesmos 100 `document_id`, ordem, sample, manifesto, prompt e schema. Portanto, são comparáveis como validação exploratória pareada. O preço de L é uma estimativa por tokens no snapshot da execução, não uma fatura.

## Evidência observada de calibração

| Braço/cenário | Qualidade integral | Chamadas externas | Retenção local | Custo de API |
|---|---:|---:|---:|---:|
| S (`always-local`) | 42/100 | 0/100 | 100% | US$ 0 |
| L (`always-L`) | 63/100 | 100/100 | 0% | US$ 0,086108625 |
| `oracle(S,L)` | 69/100 | 27/100 | 73% | US$ 0,0243915 |
| H real | não executado | não observado | não observado | não observado |

O `oracle` usa gold retrospectivamente e é apenas teto analítico. A redução de 71,7% de custo de API e a qualidade de 69% não podem ser atribuídas ao roteador real antes da execução de H.

## Política de egress

As chamadas externas desta pesquisa são autorizadas somente para imagens públicas do CORD-v1. A chave permanece em `OPENROUTER_API_KEY`, nunca em logs ou artefatos. Nenhum documento privado, institucional ou com segredo operacional integra o braço L. No relatório serão registrados modelo, tokens, custo, latência, status e rota por documento; credenciais e headers sensíveis não serão persistidos.

## Gate de calibração

O `final_test` não pode orientar features, pesos ou threshold. O valor `Q_min = 95%` da qualidade de `always-L` e o risco seletivo máximo de 10% permanecem **critérios técnicos provisórios**, herdados do plano de execução. Eles só serão tratados como critério confirmatório depois de ratificação explícita com o orientador; até lá, qualquer resultado correspondente é exploratório. O artefato final do roteador deverá registrar threshold, features, seed, hashes e decisão antes de avaliar o gold do teste.

## Projeção de custo, não resultado

Assumindo linearmente o mesmo mix documental, preço e uso de tokens:

| Volume | `always-L` | padrão contrafactual do `oracle` |
|---:|---:|---:|
| 100 documentos | US$ 0,0861 | US$ 0,0244 |
| 10.000 documentos | US$ 8,61 | US$ 2,44 |
| 1.000.000 documentos | US$ 861,09 | US$ 243,92 |

As projeções excluem hardware local, energia, amortização, armazenamento, retries, manutenção, revisão humana e câmbio. Elas não são TCO.

## Artefatos-fonte

- S: `ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-all796-dora-validation-n100/D-results.json`
- S metadata: `ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-all796-dora-validation-n100/D-metadata.json`
- S metrics: `ocr-routing-poc/cord_pilot/runs/2026-08-22-cord-all796-dora-validation-n100/D-metrics.json`
- L: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini37-validation-n100/L-results.json`
- L metadata: `ocr-routing-poc/cord_pilot/runs/2026-08-22-openrouter-gemini37-validation-n100/L-metadata.json`

## Gate para prosseguir

1. generalizar o runner para criar amostras `validation` e `test` sem literal fixo;
2. construir features sem gold e labels de oracle somente na calibração;
3. calibrar, avaliar contra baselines e congelar o roteador;
4. somente então executar S, L e H no `final_test` independente;
5. reportar qualidade, cobertura, risco seletivo, custo, latência, transferência externa e intervalos pareados.

Todos os cinco itens foram concluídos. O resultado final não alterou retrospectivamente features ou threshold: S=32%, L=53%, H=53%, `oracle`=57%; H escalou 100/100 documentos. O relatório auditável está em `docs/results/2026-08-23-minimal-slh-final-report.md`.

## Atualização de calibração do roteador

Foram comparados dois alvos com regressão logística e probabilidades out-of-fold estratificadas em cinco partes: (a) benefício do L, definido pelo `oracle`; e (b) incorreção local, no formato de aceitador calibrado. O primeiro somente satisfez o risco seletivo provisório de 10% com 100% de escalada. O segundo, após ampliar apenas features observáveis da saída e da execução, reteve 1/100 documento local, alcançou 63% de qualidade híbrida na calibração, risco seletivo 0% naquele único aceite e custo estimado de US$ 0,08526. Isso equivale a redução de apenas 0,99% frente a `always-L`.

O threshold out-of-fold `0,22` não podia ser aplicado diretamente ao modelo final porque as escalas de score divergiam. Antes de abrir o teste, ele foi mapeado para `0,2599818946831821`, preservando a cobertura local de 1% na escala do modelo ajustado em toda a calibração. O artefato congelado está em `ocr-routing-poc/cord_pilot/runs/2026-08-23-router-calibration/frozen-router-final/`. A baixa cobertura é resultado, não erro ocultado: os sinais de uma única inferência quase não distinguem correção semântica de JSON estruturalmente plausível.
