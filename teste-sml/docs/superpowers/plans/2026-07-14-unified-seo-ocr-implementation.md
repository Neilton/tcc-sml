# Plano de implementação Qwen3-VL SEO + OCR

Objetivo: treinar e avaliar um único Qwen3-VL-4B-Instruct com um adapter QLoRA multitarefa na RTX 5060 Ti 16 GB.

1. Substituir FastLanguageModel por FastVisionModel e eliminar o braço 9B.
2. Definir pares SEO artigo+brief para JSON otimizado e OCR imagem para transcrição+campos.
3. Balancear SEO/OCR em 1:1 e salvar um único adapter.
4. Validar ambiente, contratos e um smoke de dois passos antes do treino real.
5. Medir SEO, acurácia textual OCR, F1 por campo e SAS em teste congelado.
6. Atualizar README e protocolo sem antecipar resultados ainda não medidos.
