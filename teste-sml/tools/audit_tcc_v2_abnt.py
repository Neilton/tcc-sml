from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import json, re
from docx import Document
from docx.oxml.ns import qn

P = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - primeira-revisao-v2-economia-inferencia-2026-08-16.docx")
d = Document(str(P))
paras = [p for p in d.paragraphs if p.text.strip()]
words = lambda s: len(re.findall(r"\b[\wÀ-ÿ]+\b", s))
headings = []
for i,p in enumerate(d.paragraphs):
    t=p.text.strip()
    if re.match(r"^(\d+(?:\.\d+)*)\s+",t) or p.style.name.startswith("Heading") or t in {"RESUMO","ABSTRACT","REFERÊNCIAS","SUMÁRIO"}:
        headings.append((i,t,p.style.name))
sections=[]
for pos,(i,t,st) in enumerate(headings):
    nxt=headings[pos+1][0] if pos+1<len(headings) else len(d.paragraphs)
    sections.append({"heading":t,"style":st,"words":sum(words(x.text) for x in d.paragraphs[i+1:nxt])})
refs=[]
ref_idx=next((i for i,p in enumerate(d.paragraphs) if p.text.strip()=="REFERÊNCIAS"),None)
if ref_idx is not None: refs=[p.text.strip() for p in d.paragraphs[ref_idx+1:] if p.text.strip()]
citations=[]
for p in d.paragraphs[:ref_idx or len(d.paragraphs)]:
    citations += re.findall(r"\(([A-ZÁÉÍÓÚÇ][^()]{1,80}?\d{4}[a-z]?)\)",p.text)
styles=Counter(p.style.name for p in d.paragraphs)
fonts=Counter(); sizes=Counter(); aligns=Counter(); spacings=Counter(); indents=Counter()
for p in d.paragraphs:
    aligns[str(p.alignment)] += 1
    pf=p.paragraph_format
    spacings[str(pf.line_spacing)] += 1
    indents[str(pf.first_line_indent)] += 1
    for r in p.runs:
        if r.text:
            fonts[r.font.name or "inherited"] += len(r.text)
            sizes[str(r.font.size.pt if r.font.size else "inherited")] += len(r.text)
with ZipFile(P) as z:
    xml=z.read("word/document.xml").decode("utf-8")
    settings=z.read("word/settings.xml").decode("utf-8")
    fields=re.findall(r'<w:instrText[^>]*>(.*?)</w:instrText>',xml)
    page_breaks=xml.count('w:type="page"')
    drawings=xml.count("<w:drawing")
report={
 "file":str(P),"bytes":P.stat().st_size,"paragraphs":len(d.paragraphs),"nonempty":len(paras),
 "body_words":sum(words(p.text) for p in d.paragraphs),"table_words":sum(words(c.text) for t in d.tables for row in t.rows for c in row.cells),
 "tables":len(d.tables),"inline_shapes":len(d.inline_shapes),"drawings_xml":drawings,"explicit_page_breaks":page_breaks,
 "sections_count":len(d.sections),"sections_geometry":[{"w_in":round(s.page_width.inches,2),"h_in":round(s.page_height.inches,2),"left":round(s.left_margin.inches,2),"right":round(s.right_margin.inches,2),"top":round(s.top_margin.inches,2),"bottom":round(s.bottom_margin.inches,2),"header":round(s.header_distance.inches,2),"footer":round(s.footer_distance.inches,2)} for s in d.sections],
 "styles":styles,"fonts_chars":fonts,"sizes_chars":sizes,"alignments":aligns,"line_spacings":spacings,"first_line_indents":indents,
 "headings":headings,"section_word_counts":sections,"references_count":len(refs),"references":refs,
 "citation_parentheticals_count":len(citations),"fields":fields,"update_fields_true":'w:updateFields w:val="true"' in settings,
}
out=Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/teste-sml/artifacts/docx-economy-v2/abnt-audit.json")
out.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=lambda x:dict(x)),encoding="utf-8")
print("AUDIT_WRITTEN",out)
