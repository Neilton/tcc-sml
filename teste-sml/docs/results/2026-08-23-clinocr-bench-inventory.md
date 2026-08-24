# ClinOCR-Bench — download e registro para validação externa

## Status

`downloaded_and_schema_audited` em 2026-08-23. O dataset foi baixado do
[repositório Hugging Face](https://huggingface.co/datasets/ClinOCR-Bench/ClinOCR-Bench)
e o repositório de código/metodologia foi preservado a partir do
[GitHub do projeto](https://github.com/ClinOCR-Bench/ClinOCR-Bench).

## Inventário verificado

| Propriedade | Valor |
|---|---:|
| Documentos | 384 |
| Treino | 56 |
| Teste externo | 328 |
| Subsets | 6 × 64 |
| Templates | 16 |
| Dados HF locais | 123.243.856 bytes |
| Licença declarada | MIT |
| Idioma | Inglês |
| Tarefa | imagem → texto |

Subsets presentes: `normal`, `handwriting`, `poor`, `rotated`, `tables` e
`mixed`. Cada registro contém `doc_id`, imagem embutida, `ground_truth`, o
subset, template e identificadores de homogeneidade/heterogeneidade. As
imagens foram abertas e validadas localmente; o teste externo contém 328
registros não usados no treino.

## Proveniência e artefatos

- Snapshot HF: `data/raw/clinocr_bench/huggingface/`;
  revisão `cb7c0c48a4f3d1c9054fb6548ccef84768983472`.
- Repositório GitHub: `data/raw/clinocr_bench/github/`;
  revisão `3b720a951bb7eec4a4f4fb34a636e7335a19981e`.
- Inventário e hashes dos 12 Parquets:
  `data/raw/clinocr_bench/INVENTORY.json`.
- Registro global: `data/raw/MANIFEST.json`.
- Loader e métricas para a futura rodada de OCR:
  `ocr-routing-poc/cord_pilot/src/cord_pilot/clinocr_validation.py`.

## Como será usado

O ClinOCR-Bench será uma validação externa de robustez de OCR, com métricas
de exact text match e word accuracy por condição visual. Ele não será
misturado ao SFT `total + items/menu` do CORD: o corpus é clínico, sintético,
em inglês e tem transcrição textual, enquanto o contrato principal é extração
estruturada de recibos. Misturá-los impediria atribuir qualquer ganho ao
CORD e poderia degradar o formato de saída.

O teste de integridade local já cobre a leitura dos 328 exemplos de teste:
`ocr-routing-poc/cord_pilot/tests/test_clinocr_validation.py`. A execução de
inferência do Qwen3-VL nesse corpus será uma rodada separada, com prompt de
transcrição congelado e relatório próprio; nenhum resultado de qualidade
clínica foi declarado ainda.

## Limitações

O conjunto é sintético e em inglês. Portanto, um resultado positivo mede
resistência visual/transcrição nesse benchmark, não generalização clínica
real, segurança médica, desempenho em português brasileiro ou paridade com o
LLM de nuvem no CORD. O manifesto também mantém os dois repositórios separados
para que a fonte dos Parquets e a fonte da metodologia permaneçam auditáveis.
