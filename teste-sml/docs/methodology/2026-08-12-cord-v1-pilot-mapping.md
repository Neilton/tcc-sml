# Mapping provisório CORD-v1 → piloto `total + items/menu`

**Status:** piloto exploratório/preliminar. Este mapping é gold automático derivado do CORD-v1, não gold humano e não valida o schema integral do TCC.

## Fonte e splits

- Fonte read-only: `data/raw/ocr/shaip/cord-v1`.
- Metadados locais declaram `naver-clova-ix/cord-v1`, homepage `https://github.com/clovaai/cord` e licença CC-BY-4.0.
- Splits oficiais preservados: train 800, validation 100 e test 100.
- Os hashes `1b33fb5d38247bba78c081bb89e85fab8a10e4f84531a63de8517478e7742110` e `2aaa5b74a200cfc6802f77d85204790ff4c74ae252eaf94e50acf6ca02306c22` aparecem duas vezes cada no train com ground truths divergentes. Todas as quatro linhas são inelegíveis; nenhum gold é escolhido arbitrariamente. Train elegível: 796.

## Regras de mapping

| Origem CORD | Campo provisório | Regra |
|---|---|---|
| `gt_parse.total.total_price` | `total.raw_value` e `total.normalized_value` | Preservar raw; normalizar somente Unicode e espaços para string EM. Ausência vira aplicabilidade false; não inferir por soma. |
| `gt_parse.menu` lista | `items` | Um item normalizado por elemento, mantendo ordem original. |
| `gt_parse.menu` objeto | `items` | Converter em lista unitária; não descartar o item. |
| `menu[].nm` | `items[].description` | Preservar string aparada; ausência vira `null`. |
| `menu[].cnt` ou `menu[].num` | `items[].quantity` | Usar `cnt`; na ausência, `num`; preservar string e não interpretar unidade. |
| `menu[].price` | `items[].amount` | Preservar raw e string normalizada; Decimal apenas quando o formato for inequivocamente parseável. |
| `unitprice`, `sub_*`, `discountprice`, `itemsubtotal`, `vatyn` e outros | fora do alvo provisório | Não entram na métrica do primeiro piloto; permanecem recuperáveis no `ground_truth` referenciado pelo `gold_ref`. |

`items_present` distingue chave ausente de lista vazia. O corpus observado tem 2.585 itens primários: 13 sem `nm`, 248 sem `cnt` (34 desses possuem `num`, restando 214 sem `cnt|num`) e 26 sem `price`. Há subitens em 157 documentos e `discountprice` em 42; ambos ficam fora do alvo. `total_price` está ausente em 26 registros elegíveis; eles não entram no denominador do total string EM e alimentam separadamente a taxa de invenção indevida.

Valores como `45,500`, `23.000` e `Rp 39.600` são numericamente ambíguos e não recebem Decimal. Formatos mistos inequivocamente interpretáveis, como `100,000.00` e `118.000,00`, podem alimentar métrica numérica secundária. A métrica primária preliminar de total é exact match de string após somente Unicode/espaços normalizados.

## IDs e proveniência

O ID é `cord-v1:{original_split}:{physical_ordinal}:{image_sha256}`. `source_image_id` preserva `ground_truth.meta.image_id` quando existe. `physical_ordinal` é zero-based dentro do split oficial, percorrendo shards lexicograficamente e, dentro deles, `row_group`/`row_offset`. O manifesto guarda locator exato, hashes completos de imagem, ground truth, Parquet e materializador, além de `duplicate_group_id`. O Parquet original nunca é regravado.

O matching de itens no primeiro piloto é **ordenado por posição**. Lista exata exige mesmo comprimento, mesma ordem e exact match dos campos aplicáveis. Não há matching ótimo por similaridade nesta fase.

## Uso de splits

Train e validation podem apoiar desenvolvimento. Test não pode escolher prompt, normalização, target ou regra. Uma amostra de test somente pode ser aberta depois de freeze do contrato/prompt do piloto; até lá, resultados usam validation.
