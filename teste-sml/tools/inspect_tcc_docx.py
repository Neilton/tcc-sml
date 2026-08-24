from docx import Document

path = r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx"
doc = Document(path)
for index, paragraph in enumerate(doc.paragraphs[150:190], 150):
    safe = paragraph.text[:260].encode("ascii", "backslashreplace").decode("ascii")
    print(index, repr(safe), paragraph.style.name)
print("tables", len(doc.tables), "sections", len(doc.sections))
