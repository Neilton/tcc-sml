from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from docx import Document

ROOT = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml")
ORIG = ROOT / "material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - final.docx"
REV1 = ROOT / "material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx"
V2 = ROOT / "material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - primeira-revisao-v2-economia-inferencia-2026-08-16.docx"
OUT = Path(r"C:/Users/work/Documents/Codex/2026-08-12/realtime-voice-chat/outputs/TCC_Neilton_MBA_USP_2026 - primeira-revisao-v2-economia-inferencia-2026-08-16.docx")

def digest(p): return sha256(p.read_bytes()).hexdigest()

assert digest(ORIG) == "33b1a340569874e5a51b5f4d21c0314e2a37bdc9c5ca94f913fb02c5787ee91d"
assert digest(REV1) == "4dc531ef7f5bf71ea29ed36b9c94bed07c3441e76722dad2ed36deda4e5ea5a2"
assert digest(V2) == digest(OUT)
d = Document(str(V2))
assert len(d.sections) == 3
assert len(d.tables) == 20
all_text = "\n".join(p.text for p in d.paragraphs)
all_text += "\n" + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
for required in [
    "Economia de inferência é usada neste TCC como enquadramento operacional",
    "documento → SLM/VLM local → validação de schema, regras e confiança",
    "imagem → Qwen3-VL 4B derivado 4-bit",
    "schema válido 5/5", "documento integral 2/5", "total 3/4 aplicável",
    "descrição 6/8", "quantidade B 6/8 e C 8/8", "amount 7/8",
    "alucinação de total em 1/1", "instrumentada/observada, não benchmark",
    "arXiv:2406.18665", "10.18653/v1/2025.emnlp-main.9", "2024.lrec-main.1299",
    "[Artigo revisado por pares]", "[Documentação/relatório de fornecedor]",
]: assert required in all_text, required
for forbidden in ["(a ser desenvolvido)", ":codex-file-citation", "turn0search", "TBD", "TODO"]:
    assert forbidden not in all_text, forbidden
for ti, table in enumerate(d.tables):
    width = len(table.rows[0].cells)
    assert len(table.rows) >= 2 and width >= 2
    for row in table.rows:
        assert len(row.cells) == width
        assert all(c.text.strip() for c in row.cells), f"empty cell table {ti}"

patterns = ["10-30x", "10–30x", "200-500", "200–500", "paridade com GPT-4", "80-90%", "80–90%", "±2", "+/-2", "80% dos datasets", "threshold 0.7", "entropia", "TRACER", "91.4", "91,4", "1B–12B"]
qualified = {
    "80–90%": ["Nenhum limiar de custo, faixa de 80–90% ou margem Δ é aceito como resultado", "A faixa de 80–90% pode ser estudada somente como meta confirmatória", "Meta exploratória 80–90%", "inclusive eventual faixa exploratória de 80–90%"],
    "entropia": ["não estabelece regra universal baseada em entropia"],
}
print("CLAIM_SCAN")
for pattern in patterns:
    hits = [line.strip() for line in all_text.splitlines() if pattern.casefold() in line.casefold()]
    if hits:
        allowed = qualified.get(pattern, [])
        for hit in hits:
            assert any(token in hit for token in allowed), f"unqualified {pattern}: {hit}"
        print(pattern, len(hits), "QUALIFIED")
    else:
        print(pattern, 0, "ABSENT")

with ZipFile(V2) as z:
    bad = z.testzip()
    assert bad is None, bad
    names = set(z.namelist())
    assert {"word/document.xml", "word/settings.xml", "word/styles.xml", "word/numbering.xml"} <= names
    settings = z.read("word/settings.xml").decode("utf-8")
    assert '<w:updateFields w:val="true"/>' in settings
print("QA_V2_PASS", "sha256", digest(V2), "bytes", V2.stat().st_size, "paragraphs", len(d.paragraphs), "tables", len(d.tables), "sections", len(d.sections))
print("PRESERVED", digest(ORIG), digest(REV1))
