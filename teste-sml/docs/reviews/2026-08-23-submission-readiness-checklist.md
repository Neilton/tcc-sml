# Checklist de prontidão para submissão

Data da reavaliação: 23 de agosto de 2026

## Veredito

O núcleo experimental mínimo está concluído e responde à pergunta delimitada. O trabalho ainda não está pronto para submissão institucional porque faltam fechamento metodológico com o orientador, normalização acadêmica e inspeção do documento final renderizado.

## Núcleo experimental

- [x] pergunta e escopo mínimo S-L-H congelados;
- [x] contrato, schema e normalizador congelados;
- [x] amostra `final_test` congelada antes da avaliação de H;
- [x] S executado no mesmo teste, N=100;
- [x] Qianfan-OCR especializado executado no mesmo teste, N=100, sem substituir o Qwen;
- [x] L executado no mesmo teste, N=100;
- [x] `oracle` S/L calculado;
- [x] roteador calibrado em `validation`, separado de `test`;
- [x] threshold congelado antes da abertura do resultado final de H;
- [x] H avaliado por replay pareado das saídas reais de S e L;
- [x] qualidade, latência, custo e egress comparados;
- [x] bootstrap pareado com 10.000 reamostragens;
- [x] curvas risco×cobertura e qualidade×custo geradas;
- [x] atlas de erros final produzido;
- [x] resultados incorporados ao resumo, discussão e conclusão;
- [x] hashes e artefatos de execução preservados.

## Limites metodológicos que precisam permanecer explícitos

- [ ] margem formal de não inferioridade/equivalência, poder e tamanho amostral ratificados pelo orientador;
- [ ] decidir se o estudo será apresentado como confirmatório ou como avaliação empírica exploratória robusta;
- [ ] registrar que H foi avaliado por replay offline, não por 100 novas chamadas online;
- [ ] registrar que o teste final cobre CORD-v1 e não demonstra transferência para documentos brasileiros;
- [ ] registrar que a inclusão do Qianfan no `test` é extensão retrospectiva, embora checkpoint e configuração já estivessem fixados na validação;
- [ ] registrar que custo é preço direto de API observado, não TCO completo;
- [ ] registrar que energia não foi medida e que soberania depende da arquitetura inteira, não apenas do modelo local.
- [ ] substituir ou aposentar formalmente `scripts/check_thesis.py`, que ainda audita o protocolo legado multitarefa SEO/OCR e, corretamente para aquele protocolo, retorna `STATUS DA TESE: INCONCLUSIVA`; ele não é o gate do experimento S-L-H.

## Documento acadêmico e submissão

- [ ] auditoria completa de todas as citações e referências, incluindo correspondência citação↔referência;
- [ ] aplicação do template institucional e das normas exigidas pelo curso;
- [ ] declaração oficial de uso de IA, conforme regra institucional;
- [ ] atualizar sumário, listas de figuras/tabelas, paginação e elementos pré-textuais;
- [ ] gerar DOCX/PDF final;
- [ ] inspecionar visualmente o PDF página por página;
- [ ] revisão de português, consistência terminológica e siglas;
- [ ] aprovação final do orientador para pergunta, método, limites e conclusão.

## Decisão de escopo

Não são necessários para fechar a versão mínima: novo QLoRA/DoRA, outro modelo, múltiplos domínios, energia medida, TCO sofisticado ou novo roteador. Esses itens podem melhorar uma publicação futura, mas reabririam o experimento e não corrigem as pendências atuais de submissão.

## Alegação final defensável

No CORD-v1 e no contrato adotado, Qianfan-OCR especializado atingiu 42%, Qwen3-VL-4B DoRA 32% e Gemini 3.7 Flash 53%. Os contrastes locais contra Gemini permaneceram negativos: −11 p.p. para Qianfan e −21 p.p. para Qwen. O roteador H-Qwen escalou 100% do teste e não gerou economia. O estudo demonstra viabilidade local e ganho relevante de seleção arquitetural especializada, mas não sustenta paridade com a referência externa.
