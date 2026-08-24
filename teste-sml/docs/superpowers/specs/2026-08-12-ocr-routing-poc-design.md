# PoC isolada de OCR estruturado com roteamento SLM -> LLM

**Data:** 12/08/2026  
**Status:** design aprovado; implementação ainda não iniciada  
**Escopo:** recibos, notas/faturas e comprovantes em imagem única  
**Princípio:** usar somente integrações reais já disponíveis; não criar mocks, respostas sintéticas ou modo simulado

## Addendum metodológico de 12/08/2026 — pré-condições preservando o design original

Este addendum registra correções inevitáveis identificadas na pré-banca. O texto original abaixo permanece como histórico do desenho inicialmente aprovado. Em caso de conflito, estas pré-condições prevalecem antes de implementação definitiva:

- a população confirmatória é **recibo de página única**; notas/faturas e comprovantes são exploratórios;
- deve existir braço **L — LLM-only** aplicado a todo o `final_test`; sua modalidade textual ou multimodal continua pendente de decisão do usuário/orientador;
- os splits são `train`, `model_val`, `router_calibration`, `pilot` e `final_test`, agrupados por fornecedor/template/duplicata;
- o teste final nunca escolhe prompt, normalização, margem Δ, score ou limiar;
- o roteador é denominado **heurístico** até calibração separada e deve reportar risk–coverage, false accepts e unnecessary escalations;
- a métrica primária é documento semanticamente integralmente correto, com falhas no denominador; Δ de não inferioridade e tamanho amostral ainda não estão aprovados;
- a métrica de retenção local chama-se `no_external_transfer_rate`;
- OCR sem evidência suficiente segue para re-OCR/multimodal local ou revisão humana, não para “recuperação” textual presumida;
- o adapter atual é legado/exploratório até decisão por retrain OCR-específico ou aceitação explícita dessa limitação;
- nenhum dos 1.003 arquivos brutos é promovido automaticamente: proveniência, licença, hash, revisão humana e gold são obrigatórios.

Contratos metodológicos vinculantes:

- `docs/methodology/2026-08-12-dataset-gold-annotation-protocol.md`;
- `docs/methodology/dataset-manifest.schema.json`;
- `docs/methodology/2026-08-12-grouped-split-protocol.md`;
- `docs/methodology/2026-08-12-metrics-statistics-protocol.md`;
- `docs/methodology/2026-08-12-router-calibration-protocol.md`;
- `docs/methodology/2026-08-12-open-decisions.md`.

## 1. Objetivo

Construir um cenário executável e isolado que compare extração estruturada de documentos por quatro braços:

1. **R — OCR + regras:** OCR local seguido de extração determinística;
2. **B — SLM base:** OCR local seguido do Qwen3-VL base na GPU;
3. **C — SLM + QLoRA:** mesmo fluxo com o adapter `adapters/qwen3-vl-tcc-4b`;
4. **D — cascata:** braço C, com fallback para o LLM por API quando a saída local falhar nos gates de roteamento.

A PoC deve produzir uma saída auditável por documento, com dados extraídos, validade, decisão de roteamento, latência, tokens, custo de API e erros. Ela não substitui nem modifica o pipeline atual e não declara superioridade científica antes da avaliação em um conjunto de teste adequado.

## 2. Isolamento e estrutura proposta

A implementação futura ficará sob `ocr-routing-poc/`, sem alterar `src/`, `experiments/`, `schemas/`, `scripts/`, datasets ou adapters existentes.

```text
ocr-routing-poc/
  README.md
  config.example.yaml
  configs/
    research-local.yaml
    elastic-cloud.yaml
    research-center.yaml
  schemas/ocr_record.schema.json
  prompts/
    extraction_system.txt
    fallback_system.txt
  src/
    cli.py
    config.py
    contracts.py
    ingest.py
    ocr_engine.py
    rules_extractor.py
    slm_base.py
    slm_qlora.py
    validator.py
    router.py
    llm_fallback.py
    runner.py
    telemetry.py
    training.py
    energy.py
    summary.py
  training/
    train_qlora.py
    export_adapter.py
  tests/
  outputs/                 # ignorado por Git; uma pasta por execução
```

O cenário pode reutilizar APIs estáveis do projeto por importação, desde que um adaptador local dentro de `ocr-routing-poc/src/` preserve o contrato desta PoC. Não deve editar o módulo reutilizado para acomodar o cenário.

## 3. Arquitetura

```text
imagem
  |
  v
ingestão e hash -> OCR local -> texto OCR
                           |
              +------------+------------+
              |                         |
       braço R: regras          braços B/C/D: SLM GPU
                                        |
                                  parse + schema
                                  + consistência
                                        |
                           +------------+------------+
                           |                         |
                    aprovado localmente      falha/baixa confiança
                           |                         |
                           |              braço D: LLM por API
                           |                         |
                           +------------+------------+
                                        |
                              resultado + telemetria
```

Todos os braços usam exatamente a mesma imagem e o mesmo texto produzido pela engine OCR configurada. B e C recebem o pacote local `{imagem, texto_ocr}`: a imagem permite utilizar o Qwen3-VL e o adapter visual existente, enquanto o texto OCR mantém a etapa aprovada e fornece uma pista textual idêntica aos dois braços. O fallback externo recebe apenas `texto_ocr`, instruções e schema; a imagem nunca é enviada à API.

## 4. Componentes e responsabilidades

- **Ingestão:** aceita PNG, JPEG ou WEBP, valida tamanho/formato, normaliza orientação sem sobrescrever o original e calcula SHA-256. PDF e múltiplas páginas ficam fora desta PoC.
- **OCR local:** encapsula a engine real configurada (`tesseract` por padrão; `paddle` apenas se selecionada antes da execução). Retorna texto, engine, versão e latência.
- **Extrator por regras:** expressões e normalizações determinísticas para tipo, emissor, data, moeda e total. Não inventa campo ausente; uma extração incompleta é registrada como tal.
- **SLM base:** usa o checkpoint Qwen3-VL base já configurado, executado na GPU local, com geração determinística.
- **SLM QLoRA:** carrega o adapter existente sobre o mesmo modelo-base e usa exatamente o mesmo prompt e entrada do braço B. A execução deve falhar explicitamente se o adapter for incompatível; não pode degradar silenciosamente para o modelo base.
- **Validador:** faz parse JSON, valida uma cópia versionada do schema e aplica regras de consistência.
- **Roteador:** transforma evidências do validador em `accept_local` ou `escalate`. Não contém chamada de rede.
- **Fallback LLM:** usa a integração real e a chave já configurada no projeto, com o papel/modelo de cascata. Não registra chave nem conteúdo de raciocínio privado.
- **Runner:** executa os braços selecionados, preserva falhas por braço e nunca substitui resultado ausente por mock.
- **Telemetria:** grava eventos JSONL e um resumo CSV por execução.

## 5. Fluxo por documento

1. Validar a imagem, calcular `document_id` a partir do SHA-256 e registrar a configuração efetiva sem segredos.
2. Executar o OCR local uma única vez. O texto resultante é congelado para todos os braços daquela execução.
3. Executar R, B e C independentemente. O erro de um braço não interrompe os demais.
4. Parsear a resposta, validar o schema e aplicar regras de consistência.
5. No braço D, usar a mesma saída local de C. Se todos os gates passarem, aceitar C; caso contrário, enviar somente o texto OCR ao LLM de fallback.
6. Validar a resposta do fallback com os mesmos gates. Se ela falhar, retornar status `needs_human_review`; não encadear novas chamadas.
7. Gravar resultado final, saída bruta local/API, decisão, motivos, métricas e erros sanitizados.

Não haverá tentativa automática de “reparo” pelo SLM antes do roteamento, pois isso confundiria custo e latência do braço C com os do braço D. Cada braço tem no máximo uma geração local; D tem no máximo uma chamada externa.

## 6. Contratos

### 6.1 Entrada da CLI

```json
{
  "image_path": "/caminho/absoluto/documento.jpg",
  "arms": ["R", "B", "C", "D"],
  "run_id": "20260812T143000Z"
}
```

`image_path` é obrigatório. `arms` deve conter somente R, B, C ou D; D implica executar C uma única vez e reutilizar sua saída.

### 6.2 Entrada comum dos modelos locais

```json
{
  "document_id": "sha256:<hex>",
  "image": "<objeto de imagem em memória>",
  "ocr_text": "texto integral produzido pela engine local",
  "schema_version": "ocr-routing-poc/1"
}
```

### 6.3 Registro estruturado

A cópia local do schema existente mantém os campos `transcription`, `doc_type`, `merchant`, `date`, `total`, `address`, `currency` e `items`. `transcription` deve reproduzir o texto OCR fornecido ou uma normalização declarada; não será avaliada como OCR visual do SLM nesta PoC.

### 6.4 Envelope de saída

```json
{
  "run_id": "20260812T143000Z",
  "document_id": "sha256:<hex>",
  "arm": "D",
  "status": "success",
  "selected_tier": "local_qlora",
  "decision": "accept_local",
  "decision_reasons": [],
  "record": {
    "transcription": "...",
    "doc_type": "receipt",
    "merchant": "...",
    "date": "2026-08-12",
    "currency": "BRL",
    "total": 12.34
  },
  "validation": {
    "json_parse_ok": true,
    "schema_ok": true,
    "consistency_ok": true,
    "confidence_score": 1.0,
    "rule_results": []
  },
  "telemetry": {
    "ocr_ms": 0.0,
    "local_ms": 0.0,
    "api_ms": 0.0,
    "total_ms": 0.0,
    "tokens_in": 0,
    "tokens_out": 0,
    "api_cost_usd": 0.0,
    "vram_mb": null
  },
  "errors": []
}
```

Estados permitidos: `success`, `partial`, `needs_human_review` e `failed`. `record` pode ser nulo apenas nos dois últimos. `selected_tier` é `rules`, `local_base`, `local_qlora` ou `api_fallback`.

## 7. Validação, consistência e roteamento

### 7.1 Gates duros

O braço D escala se ocorrer qualquer condição:

- resposta vazia ou não parseável como um único objeto JSON;
- falha no JSON Schema;
- `merchant`, `date` ou `total` sem evidência lexical no texto OCR após normalização;
- data inválida ou não normalizável para ISO 8601;
- `total` negativo, não finito ou incompatível com o total explícito no OCR;
- soma dos `items.amount` divergente do `total` além da tolerância configurada, quando a lista pretende cobrir todos os itens;
- modelo local sinaliza erro, timeout ou falta de memória.

### 7.2 Confiança heurística provisória

Sem prometer calibração, o validador calcula um score auditável em `[0,1]` a partir de critérios binários versionados: parse, schema, evidência de emissor, evidência de data, evidência de total e consistência aritmética quando aplicável. Pesos e limiar ficam na configuração e são gravados em cada execução.

O limiar inicial é apenas operacional e não será descrito como “calibrado”. A PoC deve reportar resultados para cada motivo individual e preservar os sinais necessários para uma calibração futura em validação humana. Logprobs do modelo podem ser registrados se o backend real os expuser, mas não são requisito nem podem ser substituídos por valores fabricados.

### 7.3 Resultado após fallback

O fallback é validado pelas mesmas regras. Se passar, D retorna `success` com `selected_tier=api_fallback`. Se falhar, retorna `needs_human_review`, preservando as duas respostas e os respectivos erros.

## 8. Configuração e segredos

`config.example.yaml` documentará apenas nomes e valores não sensíveis:

- engine/idioma OCR e timeout;
- modelo-base e caminho do adapter;
- host/modelo do Ollama quando esse backend for usado;
- backend QLoRA local e parâmetros de geração;
- papel do LLM de fallback, timeout e limite de tokens;
- tolerância monetária, pesos e limiar provisório do roteador;
- diretório de saída e política de retenção.

### 8.1 Perfis de infraestrutura

Os mesmos contratos e formatos de telemetria serão usados em três perfis explícitos; trocar perfil não pode alterar prompts, schema, conjunto de avaliação ou regras do roteador.

- **`research-local` — estação local de pesquisa:** RTX 5060 Ti 16 GB sob WSL2. Executa OCR, inferência B/C/D, avaliação e, quando couber em VRAM, treino QLoRA. É o perfil de referência para latência local e soberania no perímetro do pesquisador.
- **`elastic-cloud` — GPU elástica alugada:** instância efêmera com volume criptografado e GPU declarada no manifesto. Destina-se ao treino PEFT/QLoRA sobre dados permitidos e, opcionalmente, a uma medição separada de inferência. A instância é encerrada após baixar os artefatos autorizados.
- **`research-center` — centro de pesquisa/ambiente interno:** GPU compartilhada ou dedicada em infraestrutura institucional. Dados, checkpoints e logs permanecem sob as políticas internas; filas, cotas e heterogeneidade do hardware devem ser registradas.

Cada perfil declara `profile_id`, sistema operacional, CPU, RAM, GPU, VRAM, driver, CUDA, backend, região/local lógico, moeda, tarifa de GPU por hora e fonte/data da tarifa. Credenciais, identificadores de conta e endereços internos não entram no manifesto.

Segredos permanecem nas variáveis já usadas pelo projeto, em especial `OPENROUTER_API_KEY`; modelos e preços vêm de `LLM_CASCADE_MODEL`, `PRICE_CASCADE_IN` e `PRICE_CASCADE_OUT`. A PoC pode carregar o `.env` existente, sem copiá-lo. Logs registram somente se a variável obrigatória está presente, nunca seu valor. O arquivo de exemplo não contém chaves, tokens, endpoints privados nem caminhos pessoais obrigatórios.

Antes de processar documentos, um preflight real verifica imagem, engine OCR, GPU/CUDA, modelo base, adapter e, somente se D for solicitado, configuração do fallback. O preflight não realiza chamada faturável; a primeira chamada externa ocorre apenas por decisão de roteamento.

## 9. Treinamento elástico PEFT/QLoRA

O cenário suporta um job de treinamento separado da inferência. No perfil `elastic-cloud`, o pesquisador pode alugar temporariamente uma GPU, enviar somente dados públicos, sintéticos, anonimizados ou expressamente permitidos, executar QLoRA e baixar apenas:

- adapter PEFT (`adapter_model.safetensors` e `adapter_config.json`);
- configuração efetiva sanitizada e hashes dos dados;
- estado final necessário à auditoria, curvas de loss e métricas de treino;
- manifesto de hardware, software, duração, VRAM e custo.

O modelo-base é referenciado por slug e hash/revisão; seus pesos não precisam compor o artefato de retorno. Checkpoints intermediários, caches e cópias do dataset devem ser removidos da instância/volume conforme a política do provedor após a verificação do download. O relatório registra provedor, região, tipo de instância, retenção declarada e evidência operacional disponível, sem afirmar apagamento seguro além do que foi verificado.

Esse fluxo reduz o artefato que retorna ao ambiente local, mas **não elimina a exposição nem as obrigações legais, contratuais, éticas e de segurança sobre os dados enviados à cloud**. Anonimização deve ser validada para o risco do caso; pseudonimização não equivale a anonimização. Dados pessoais ou confidenciais só podem ser enviados com base legal, autorização e controles compatíveis. O perfil `research-center` é preferido quando as políticas proíbem cloud pública.

O job grava tempos de preparação, carga, treino, avaliação e exportação; `max_memory_allocated`/`max_memory_reserved` da GPU; amostras e tokens processados; passos, épocas, batch efetivo e loss. A implementação não automatiza contratação de provedor nem upload de credenciais: recebe paths e configuração já provisionados.

## 10. Logs e métricas

Cada execução cria `outputs/<run_id>/` com:

- `manifest.json`: configuração efetiva sanitizada, versões e hashes;
- `events.jsonl`: um evento por etapa, com relógio monotônico e duração;
- `results.jsonl`: envelopes completos por documento e braço;
- `summary.csv`: uma linha por documento/braço;
- `raw/`: respostas brutas locais e externas, com acesso restrito e retenção configurável.

Métricas mínimas de inferência: sucesso, SAS, regras de consistência, taxa e motivo de escalonamento, latência OCR/local/API/total, TTFT/TPOT quando disponível, tokens, custo observado/recalculável, VRAM e erro por estágio. Com gold humano, calcular também F1 por campo e acurácia exata por campo.

Métricas econômicas e de localização:

- `fallback_documents` e `fallback_bytes`: quantidade e bytes de texto OCR enviados à API;
- `local_only_documents` e `local_retention_rate`: documentos resolvidos sem envio externo e sua fração do total;
- `api_cost_usd_per_document` e `gpu_cost_usd_per_document`, sempre com denominador declarado;
- `gpu_hourly_rate`, `gpu_billable_hours` e `training_gpu_cost_usd` no perfil elástico;
- `training_wall_seconds`, tempos por fase e VRAM máxima observada/alocada/reservada;
- energia medida ou estimada, em kWh, com método e limitações.

Energia segue uma hierarquia de evidência. Preferir medição de potência por amostragem via NVML (`power.draw` em watts e timestamps monotônicos), integrando pela regra trapezoidal; quando indisponível, estimar `energia_kWh = potência_média_assumida_W × duração_h / 1000`. O manifesto registra `energy_method` (`nvml_sampled` ou `duration_estimate`), intervalo de amostragem, cobertura, potência média, componentes incluídos e fonte da potência assumida. A estimativa não representa consumo total do sistema se medir apenas GPU, não incorpora PUE do datacenter sem dado declarado e não sustenta comparação ambiental direta entre locais.

O custo por documento separa: API, GPU de inferência amortizada pelo tempo medido e parcela de treino amortizada por um volume explicitamente escolhido. Nenhum custo local deve ser registrado como zero equivalente a “sem custo”.

Dados de documento e respostas não vão para stdout por padrão. Logs operacionais usam `document_id` e mensagens sanitizadas; a opção explícita de depuração pode habilitar conteúdo localmente.

## 11. Estratégia de teste

### 11.1 Testes sem rede e sem modelos

Testes unitários cobrem apenas funções puras com fixtures estáticas reais e anonimizadas: parsing, schema, normalização, regras monetárias, score, decisão e serialização. Isso não constitui modo simulado de execução.

### 11.2 Testes de integração reais

- OCR real sobre ao menos um documento de fixture;
- modelo-base real na GPU, validando saída e telemetria;
- adapter QLoRA real, verificando que o artefato foi carregado;
- fallback real com uma chamada mínima deliberadamente provocada por saída local reprovada em documento de teste;
- execução end-to-end dos quatro braços sobre o mesmo documento.
- job QLoRA curto em GPU real, exportando somente adapter/configuração/métricas;
- coleta NVML real quando suportada e fallback explícito para estimativa quando não suportada.

Testes que exigem GPU/API são marcados e falham como “pré-condição ausente”, nunca passam por substituição simulada. A chamada externa deve exigir opt-in explícito para evitar gasto acidental em suítes comuns.

### 11.3 Avaliação da PoC

Usar um pequeno conjunto congelado e revisado por humano, separado de treino e calibração. Relatar resultados por documento e por tipo, não somente médias. Para uma conclusão acadêmica posterior, ampliar a amostra e separar por estabelecimento/template; a PoC não define tamanho de efeito nem poder estatístico.

## 12. Critérios de sucesso da PoC

A implementação é tecnicamente bem-sucedida quando:

1. os quatro braços executam com integrações reais sobre o mesmo conjunto congelado;
2. B e C comprovadamente usam GPU, e C comprova carregamento do adapter existente;
3. D aceita casos locais válidos e realiza fallback real nos casos reprovados, sem enviar a imagem;
4. toda saída é validada pelo schema e pelas regras, sem campo fabricado para satisfazer o contrato;
5. cada documento gera trilha reproduzível de decisão, latência, tokens e custo de API;
6. falhas de OCR, GPU, adapter e API são explícitas e não interrompem a coleta dos demais braços;
7. uma segunda execução com a mesma configuração e temperatura zero preserva a estrutura e as decisões, admitindo variação de latência.
8. os três perfis geram manifestos comparáveis e identificam inequivocamente hardware, local lógico e tarifa usada;
9. um treino QLoRA real exporta apenas adapter, configuração e métricas autorizadas, com hashes verificáveis;
10. tempo de treino, VRAM, energia/método, tarifa, custo por documento, volume externo e retenção local aparecem no resumo sem confundir medição com estimativa.

Esses critérios demonstram viabilidade operacional do cenário. Metas de F1, equivalência, economia ou superioridade só podem ser avaliadas depois, com amostra e gold adequados.

## 13. Limites de validade acadêmica

- O adapter existente foi treinado em um corpus OCR extremamente pequeno e misturado com SEO; sua presença prova execução, não generalização.
- O mesmo OCR alimenta todos os braços: o estudo compara estruturação, não qualidade de reconhecimento visual entre engines.
- R recebe apenas texto OCR; B/C recebem texto e imagem por exigência do adapter visual. Comparações devem separar o ganho da modalidade visual do ganho do modelo.
- O fallback recebe texto potencialmente sensível. A cascata reduz, mas não elimina, exposição externa; documentos escalados devem ter base legal e política de retenção apropriadas.
- Regras e schema medem validade estrutural e consistência, não verdade semântica completa.
- O limiar inicial é heurístico. Taxa de escalonamento e qualidade não sustentam alegação de roteamento “calibrado”.
- Um conjunto pequeno ou conveniente demonstra funcionamento, não equivalência estatística, vantagem econômica nem validade externa.
- Modelos, preços e serviços podem mudar. Manifestos devem congelar slugs, versões, hashes, hardware e tabela de preços usada no relatório.
- Resultados valem apenas para imagens únicas de recibos, notas/faturas e comprovantes semelhantes ao conjunto avaliado.
- Comparações entre perfis misturam hardware, virtualização, fila, região e política de cobrança; não atribuir diferenças exclusivamente à arquitetura.
- Tarifa por hora e custo por documento dependem de arredondamento, ociosidade e volume de amortização declarados.
- NVML cobre a GPU, não necessariamente CPU, RAM, armazenamento, rede ou refrigeração; estimativas por duração têm incerteza maior e devem ser rotuladas.
- Treinar em cloud transfere dados para outro controlador/operador e não prova conformidade por si só; remoção posterior não desfaz a exposição ocorrida.
- Dados sintéticos ou anonimizados podem conter memorizações, reidentificação ou vieses; sua classificação precisa de justificativa documentada.

## 14. Fora de escopo

- SEO e fine-tuning completo dos pesos do modelo-base;
- alteração do adapter, schema ou pipeline existentes;
- PDFs, documentos multipágina, contratos e manuscritos;
- interface web, fila distribuída ou implantação em produção;
- anonimização automática antes do fallback;
- calibração estatística do roteador, TCO completo ou inferência causal;
- retries automáticos, múltiplos provedores e escolha dinâmica de LLM.
- provisionamento/contratação automática de cloud e garantias não verificáveis de eliminação remota.

## 15. Decisões fechadas para o plano de implementação

- cenário novo em `ocr-routing-poc/`;
- quatro braços R/B/C/D e uma execução por braço/documento;
- OCR congelado e compartilhado entre braços;
- B/C recebem imagem + texto OCR; fallback recebe apenas texto;
- uma chamada externa no máximo e somente após reprovação local;
- schema copiado e versionado dentro do cenário;
- resultados append-only por `run_id` e conteúdo sensível fora do stdout;
- três perfis versionados com o mesmo contrato de telemetria;
- treino cloud limitado a PEFT/QLoRA em dados permitidos e retorno de adapter/configuração/métricas;
- energia marcada como medida ou estimada, nunca intercambiável;
- nenhuma modificação no pipeline atual.
