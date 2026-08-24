from pathlib import Path
from docx import Document
from zipfile import ZipFile

path = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx")
doc = Document(str(path))
text = "\n".join(p.text for p in doc.paragraphs)
print("paragraphs", len(doc.paragraphs), "tables", len(doc.tables), "sections", len(doc.sections))
for needle in ["(a ser desenvolvido)", "Figura 5", "98%", "margem de equivalência em 2 pontos percentuais", "Tesseract"]:
    print(needle, text.count(needle))
    for idx, paragraph in enumerate(doc.paragraphs):
        if needle in paragraph.text:
            print("  ", idx, paragraph.text[:900].encode("ascii", "backslashreplace").decode("ascii"))
required = [
    "4.1 Escopo e congelamento do piloto",
    "4.5 Resultados preliminares observados",
    "4.7 Protocolo confirmatório futuro",
    "4.8 Implicações práticas e limites de transferência",
    "ausência de significância jamais será interpretada como equivalência",
    "ausência de transferência externa no piloto",
]
for needle in required:
    assert needle in text, needle
assert "(a ser desenvolvido)" not in text
assert path.stat().st_size > 100_000
assert len(doc.tables) == 20
for idx, table in enumerate(doc.tables):
    assert len(table.rows) >= 2, f"table {idx} has no data rows"
    width = len(table.rows[0].cells)
    assert width >= 2, f"table {idx} too narrow"
    for row in table.rows:
        assert len(row.cells) == width, f"table {idx} inconsistent columns"
        for cell in row.cells:
            assert cell.text.strip(), f"table {idx} has empty cell"
with ZipFile(path) as zf:
    names = set(zf.namelist())
    assert "word/document.xml" in names
    xml = zf.read("word/document.xml").decode("utf-8")
    assert "(a ser desenvolvido)" not in xml
    assert "Figura 5" not in xml
    assert "do_sample=false" in xml
    assert "não constitui benchmark" in xml
    assert "cópias pós-execução" in xml
    assert "revision=null" in xml
print("STRUCTURAL_QA_PASS", path.stat().st_size)
