# Schema Adherence Score

SAS mede a fracao de saidas que validam contra o JSON Schema da tarefa.

Uso experimental:

- SAS e um gate estrutural.
- Uma saida JSON invalida conta como falha.
- Uma saida que valida no schema ainda pode estar semanticamente errada.
- Para SEO, qualidade adicional e medida por `seo_score`.
- Para OCR, qualidade adicional e medida por F1 por campo.
- Constrained decoding deve ser avaliado com ablation ligado/desligado.

Esta nota define a regra operacional usada neste repositorio.
