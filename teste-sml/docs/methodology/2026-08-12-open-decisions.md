# Decisões ainda exigidas do usuário/orientador

Nenhuma destas decisões é resolvida por código ou pelos protocolos desta pasta.

| Decisão | Por que bloqueia | Opções que precisam ser escolhidas |
|---|---|---|
| Modalidade do braço A/L | Sem entrada comparável, LLM-only não identifica diferença de modelo versus modalidade. | L textual como comparação primária; L multimodal; ou ambos como ablação. |
| Margem Δ de não inferioridade | Define “próximo” e tamanho amostral; não pode ser escolhida pós-teste. | Valor substantivamente aceitável na métrica primária, justificado pelo impacto operacional. |
| Orçamento e tamanho da amostra | Determina poder, número de templates, anotação e custo de API/revisão. | Poder/alfa, limite financeiro, prazo e mínimo de clusters. |
| Política LGPD/egress | Define quais documentos podem chegar à API/cloud e sob quais agentes/controles. | Base legal, controlador/operadores, provedor/região, retenção, minimização e allowlist. |
| Adapter legado | Corpus pequeno e misto não sustenta braço confirmatório. | Retrain OCR-específico; ou manter adapter legado apenas como viabilidade exploratória. |
| Limite de risco do roteador | Determina o limiar na calibração. | Máximo false-accept/risk aceitável e custo de revisão/escalonamento. |

**Decisão mínima para iniciar coleta oficial:** aprovar população de recibos, protocolo de dados/gold, política LGPD/egress, modalidade do braço L, Δ, parâmetros de poder/orçamento e tratamento do adapter legado. Até lá, somente inventário, piloto não confirmatório e validações locais leves são permitidos.
