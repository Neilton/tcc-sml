# Protocolo de splits agrupados e prevenção de leakage

## Splits e finalidade

| Split | Uso permitido | Uso proibido |
|---|---|---|
| `quarantine` | inventário e revisão | treino, tuning ou reporte |
| `train` | ajuste OCR-específico/QLoRA | escolher limiar ou reportar resultado final |
| `model_val` | escolher checkpoint, prompt e hiperparâmetros | calibrar roteador ou escolher margem após olhar desempenho |
| `router_calibration` | estimar risk–coverage e congelar limiar | retreinar modelo ou reportar como teste independente |
| `pilot` | testar operação, anotação, runner e estimar parâmetros para poder | decisão final sobre hipótese |
| `final_test` | uma avaliação confirmatória congelada | qualquer escolha de prompt, normalização, margem ou limiar |

## Unidade de agrupamento

O split é feito por grupo, nunca por imagem isolada. A chave mínima é `merchant_id + template_id + duplicate_group_id`. Todas as páginas/derivações do mesmo original e duplicatas exatas ou perceptuais ficam no mesmo split. Se `template_id` for desconhecido, o documento permanece em `quarantine` até revisão humana.

## Templates conhecidos e não vistos

O `final_test` deve conter dois estratos pré-fixados:

- `known`: template presente em treino, mas nenhum documento original/duplicata do teste apareceu antes;
- `unseen`: nenhum documento do mesmo `template_id` aparece em train/model_val/calibration.

Resultados são reportados no total e por estrato; “generalização a template novo” só se refere a `unseen`.

## Procedimento determinístico

1. Validar manifesto e bloquear registros não aprovados.
2. Calcular grupos e verificar colisões de hashes original/normalizado/duplicata.
3. Reservar `final_test` e `router_calibration` antes do ajuste de modelos.
4. Usar seed pública e algoritmo/versionamento registrados para alocar grupos, preservando proporções de dificuldade quando possível.
5. Gerar relatório de interseção: nenhum `merchant_id+template_id` proibido ou `duplicate_group_id` pode atravessar splits.
6. Congelar arquivo de atribuição com hash. Alterações exigem nova versão e justificativa, nunca edição silenciosa.

O tamanho e as proporções ainda dependem de orçamento, poder e disponibilidade de fornecedores/templates; não estão decididos por este protocolo.

