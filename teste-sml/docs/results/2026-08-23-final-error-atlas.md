# Atlas de erros do teste final S-L-H

Data: 23 de agosto de 2026  
Base: CORD-v1, `test`, N=100  
Unidade primária: documento integralmente correto após normalização congelada

## Síntese pareada

| Situação | Documentos | Interpretação operacional |
|---|---:|---|
| S e L corretos | 28 | escalada desnecessária para qualidade, embora possa alterar latência |
| somente S correto | 4 | escalada regressiva: L remove um acerto que S já possuía |
| somente L correto | 25 | escalada útil: ganho efetivo de qualidade |
| S e L incorretos | 43 | o par atual não resolve; requer retry, verificador, outro modelo ou revisão humana |

O `oracle` S/L acerta 57 documentos: os 28 acertos comuns, os quatro exclusivos de S e os 25 exclusivos de L. Portanto, seu ganho máximo sobre `always-L` é de quatro documentos. A complementaridade existe, mas é limitada e assimétrica.

## Famílias de erro observadas

### 1. Erro semântico com saída estruturalmente válida

O principal limite de S não foi produzir JSON inválido: houve zero falhas técnicas. A saída podia obedecer ao schema e ainda errar o conteúdo. Isso explica por que validade do JSON, presença de `total` e estatísticas simples da resposta não separaram com segurança acerto de erro.

### 2. Descrições e valores monetários

As maiores diferenças agregadas entre S e L apareceram em `description` e `amount`:

| Campo | S | L | Diferença S-L |
|---|---:|---:|---:|
| `description` | 169/251 = 67,3% | 211/251 = 84,1% | -16,8 p.p. |
| `amount` | 201/246 = 81,7% | 228/246 = 92,7% | -11,0 p.p. |
| `total` | 77/95 = 81,1% | 82/95 = 86,3% | -5,2 p.p. |
| `qty` | 195/220 = 88,6% | 197/220 = 89,5% | -0,9 p.p. |

O padrão sugere que o gargalo local é predominantemente de leitura/alinhamento semântico de linhas e valores, e não de quantidade ou conformidade sintática.

### 3. Falha técnica de L

L produziu JSON inválido em dois documentos, ambos mantidos no denominador:

- `cord-v1:test:18:88c35...`: string não terminada;
- `cord-v1:test:70:ca069...`: string não terminada.

Esses casos mostram que o contrato de saída também precisa de validação e política de retry no braço externo. O normalizador não inventou nem completou valores ausentes.

### 4. Casos exclusivos de S

Os quatro acertos exclusivos de S foram:

- `cord-v1:test:0:8612...`;
- `cord-v1:test:12:b5f8...`;
- `cord-v1:test:68:e7f54...`;
- `cord-v1:test:86:90cfa...`.

Eles definem o pequeno espaço em que um roteador perfeito poderia superar `always-L`. Como H escalou todos os documentos, perdeu esses quatro acertos locais.

### 5. Casos exclusivos de L e erros conjuntos

L recuperou 25 documentos errados em S. Exemplos: `test:69:c9a3...`, `test:49:586d...`, `test:4:8f3...`, `test:99:250d...` e `test:30:528d...`. Outros 43 documentos permaneceram incorretos nos dois braços; exemplos: `test:88:cac2...`, `test:8:5871...`, `test:18:88c3...`, `test:78:5c3...` e `test:50:2fbc...`.

## Erro do roteador

O erro de H foi de cobertura, não de falso aceite: nenhum documento foi aceito localmente no teste. Todos os 100 scores ficaram acima do threshold congelado `0,2599818946831821` e foram escalados. Isso evita introduzir erros adicionais por aceitação local, mas elimina toda economia, retenção no perímetro e oportunidade de preservar os quatro acertos exclusivos de S.

Na calibração, a cobertura local out-of-fold era apenas 1%. A queda de 1% para 0% no teste indica que o sinal escolhido não generalizou nem mesmo sua cobertura mínima. Não se deve escolher outro threshold olhando o `final_test`; isso contaminaria o teste.

## Consequência para o próximo experimento

O próximo roteador deve atacar o erro semântico, não apenas a forma da saída. As hipóteses mais justificáveis são log-probabilidades por campo, auto-consistência entre múltiplas inferências, representação interna do SLM ou um verificador treinado para comparar imagem, texto extraído e JSON. Qualquer nova política precisa ser calibrada em dados separados e avaliada em um novo teste ainda não observado.
