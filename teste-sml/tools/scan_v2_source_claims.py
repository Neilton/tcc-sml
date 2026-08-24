import re
from docx import Document

p = r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx"
d = Document(p)
parts = [(f"p:{i}", x.text) for i, x in enumerate(d.paragraphs)]
for ti, t in enumerate(d.tables):
    for ri, row in enumerate(t.rows):
        for ci, cell in enumerate(row.cells):
            parts.append((f"t:{ti}:{ri}:{ci}", cell.text))
patterns = ["10-30x", "10–30x", "200-500", "200–500", "paridade com GPT-4", "80-90%", "80–90%", "±2", "+/-2", "80% dos datasets", "threshold 0.7", "entropia", "TRACER", "91.4", "91,4", "1B–12B"]
for pat in patterns:
    hits = [(loc, text) for loc, text in parts if pat.casefold() in text.casefold()]
    print(pat, len(hits))
    for loc, text in hits:
        print(" ", loc, text[:500].encode("ascii", "backslashreplace").decode())
