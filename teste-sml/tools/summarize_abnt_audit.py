import json
from pathlib import Path
p=json.loads(Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/teste-sml/artifacts/docx-economy-v2/abnt-audit.json").read_text(encoding="utf-8"))
for k in ['body_words','table_words','tables','inline_shapes','drawings_xml','explicit_page_breaks','sections_count','references_count','citation_parentheticals_count','fields','update_fields_true']:
    print(k,p[k])
print('geometry',p['sections_geometry'])
print('styles',p['styles'])
print('fonts',p['fonts_chars'])
print('sizes',p['sizes_chars'])
print('line_spacings',p['line_spacings'])
print('indents',p['first_line_indents'])
print('headings')
for h in p['section_word_counts']: print(h)
