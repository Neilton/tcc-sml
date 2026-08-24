# Protocolo de dataset, gold e anotação — OCR de recibos

**Status:** congelamento metodológico anterior à coleta oficial  
**População confirmatória:** recibos de página única em PNG, JPEG ou WEBP. Notas/faturas e comprovantes ficam exploratórios e não entram na análise primária.

## Princípios de admissão

Uma imagem bruta não é automaticamente uma amostra aprovada. Cada documento exige revisão humana e registro válido no manifesto. São obrigatórios: proveniência, licença/permissão compatível com a etapa, hashes do original e da imagem normalizada, tipo documental, fornecedor/estabelecimento, template, elegibilidade de egress e referência do gold. Documento sem decisão verificável permanece `quarantine` e não entra em treino, calibração ou teste.

Não admitir documento quando: origem ou permissão for desconhecida; houver PII sem política autorizada; o original estiver corrompido; o documento não for recibo para a análise primária; houver duplicata cujo grupo já pertença a outro split; ou a revisão humana não conseguir determinar um gold confiável.

## Campos do gold

| Campo | Regra de anotação | Ambiguidade |
|---|---|---|
| `doc_type` | `receipt` para a população primária. | Documento híbrido vai para adjudicação ou fica fora do confirmatório. |
| `merchant` | Nome comercial impresso associado ao vendedor. | Razão social e marca concorrentes: registrar valor principal e nota de adjudicação. |
| `date` | Data da transação em ISO `YYYY-MM-DD`. | Emissão, autorização e pagamento distintas: usar transação; se indeterminável, `null` e motivo. |
| `currency` | Código ISO 4217 evidenciado. | Inferência apenas pelo país não é gold; usar `null` se não houver evidência suficiente. |
| `total` | Total final efetivamente devido/pago, como string decimal canônica. | Modelar subtotal, desconto, imposto, frete e gorjeta separadamente quando presentes. |
| `subtotal`, `discount`, `tax`, `shipping`, `tip` | Valores explícitos; opcionais. | Não inferir componente ausente a partir da diferença. |
| `items` | Itens legíveis com descrição, quantidade e valor disponíveis. | Lista parcial deve carregar `items_complete=false`. |
| `address` | Endereço do estabelecimento se explícito. | Não completar via conhecimento externo. |
| `transcription_ref` | Referência ao texto OCR congelado, não uma reanotação livre. | Correções humanas pertencem a campo separado e não alteram a entrada do modelo. |
| `evidence_status` | `sufficient`, `insufficient` ou `ambiguous`. | `insufficient` não pode ser convertido em valor plausível por modelo. |

Valores monetários usam `Decimal`, ponto como separador canônico e regra de arredondamento half-even apenas na avaliação de operações; o gold preserva a precisão impressa. Datas inválidas ou ausentes permanecem `null`.

## Processo de anotação

1. Sanitizar a interface de anotação e restringir acesso; não copiar PII para comentários livres.
2. Dois anotadores trabalham de forma independente e cega à saída dos braços experimentais.
3. Ambos registram valor, aplicabilidade, suficiência de evidência e trecho/região que sustenta o valor.
4. Divergências são adjudicadas por terceiro qualificado ou pelo orientador designado, com código de motivo.
5. O gold final recebe versão, data, IDs pseudônimos dos anotadores e `gold_ref`; nunca sobrescrever versão anterior.
6. Alteração posterior ao congelamento do teste requer errata versionada, justificativa e análise de sensibilidade.

## Concordância e qualidade

- Reportar acordo exato por campo e percentual de documentos com concordância integral antes da adjudicação.
- Para categóricos, usar Cohen’s kappa quando suas premissas forem adequadas; para valores monetários/datas, reportar acordo exato normalizado e distribuição das diferenças.
- Concordância baixa bloqueia o campo como desfecho confirmatório até revisão do manual e novo piloto.
- Registrar tempo por documento, taxa de adjudicação e principais códigos de ambiguidade.

## PII, licença e retenção

O manifesto contém somente metadados necessários; imagens e gold com PII ficam em armazenamento controlado. A elegibilidade é separada para `train`, `local_eval` e `external_egress`. Pseudonimização não equivale a anonimização. Nenhum documento é enviado a cloud/API sem política LGPD/egress aprovada. Logs não reproduzem OCR bruto por padrão. Retenção, ACL, criptografia e eliminação dependem de decisão institucional ainda aberta.

## Freeze e auditoria

Antes da coleta oficial, congelar versão do manual, schema do manifesto, normalizador e lista de campos. Publicar somente estatísticas agregadas e artefatos sem PII. O teste final permanece inacessível a decisões de prompt, margem, normalização, modelo e limiar.

