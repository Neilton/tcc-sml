from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from docx import Document
import re,json

ROOT=Path(__file__).resolve().parents[1]; OUT=Path(r'C:/Users/work/Documents/Codex/2026-08-12/realtime-voice-chat/outputs')
v3=OUT/'TCC_Neilton_MBA_USP_2026-v3-ABNT-substantiva-2026-08-16.docx'
old=[(ROOT.parent/'material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - final.docx','33b1a340569874e5a51b5f4d21c0314e2a37bdc9c5ca94f913fb02c5787ee91d'),(ROOT.parent/'material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx','4dc531ef7f5bf71ea29ed36b9c94bed07c3441e76722dad2ed36deda4e5ea5a2'),(ROOT.parent/'material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - primeira-revisao-v2-economia-inferencia-2026-08-16.docx','2da34a9904dcd8ecfbe464cc569b7b78554708f0060403581baae2e2611cef88')]
H=lambda p:sha256(p.read_bytes()).hexdigest()
for p,h in old: assert H(p)==h,(p,H(p))
d=Document(v3); text='\n'.join(p.text for p in d.paragraphs); table_text='\n'.join(c.text for t in d.tables for r in t.rows for c in r.cells); alltext=text+'\n'+table_text
words=len(re.findall(r'\b[\wÀ-ÿ]+\b',alltext)); headings=[p.text for p in d.paragraphs if p.style.name.startswith('Heading')]
print('STRUCT_COUNTS',len(d.sections),len(d.tables),len(d.inline_shapes))
assert len(d.sections)>=2 and len(d.tables)>=21 and len(d.inline_shapes)==3
s=d.sections[-1]; assert round(s.left_margin.cm,1)==3 and round(s.right_margin.cm,1)==2 and round(s.top_margin.cm,1)==3 and round(s.bottom_margin.cm,1)==2
for style_name in ['Heading 1','Heading 2','Heading 3']:
    style=d.styles[style_name]; assert (style.paragraph_format.left_indent is None or round(style.paragraph_format.left_indent.cm,2)==0),style_name
    assert (style.paragraph_format.first_line_indent is None or round(style.paragraph_format.first_line_indent.cm,2)==0),style_name
assert all(any(h.startswith(str(i)) for h in headings) for i in range(1,9))
required=['validation:50','validation:87','validation:84','validation:15','validation:49','Status success + saída parseada/contrato aceito','3/4','6/8','8/8','7/8','9,93 s','10,67 s','5.020.981.760','9.153.019.904','official_file_missing','SUBSTITUIR PELO FORMULÁRIO INSTITUCIONAL OFICIAL','a(x)≥tau','router_calibration','no_external_transfer_rate','arXiv:2406.18665']
for x in required: assert x in alltext,x
for bad in ['(a ser desenvolvido)',':codex-file-citation','turn0search','tau=0,7','paridade com GPT-4']:
    assert bad.casefold() not in alltext.casefold(),bad
assert all('não' in line.casefold() for line in alltext.splitlines() if 'semantic entropy' in line.casefold())
assert 'produziram JSON estruturalmente válido' not in alltext
boilerplate=['deve ser analisado como decisão sociotécnica delimitada por','No cenário documental, a unidade relevante','Por isso, o método desta monografia separa','Essa formulação evita transportar']
boilerplate_hits=sum(alltext.casefold().count(phrase.casefold()) for phrase in boilerplate)
# Reject exact or near-duplicate substantive paragraphs (>=180 chars).
from difflib import SequenceMatcher
substantive=[re.sub(r'\s+',' ',p.text.strip()) for p in d.paragraphs if len(p.text.strip())>=180]
exact_duplicates=len(substantive)-len(set(substantive))
near_duplicate_pairs=0
for i,a in enumerate(substantive):
    for b in substantive[i+1:]:
        if SequenceMatcher(None,a,b).ratio()>=0.90:
            near_duplicate_pairs+=1
assert boilerplate_hits==0,('boilerplate_hits',boilerplate_hits)
assert exact_duplicates==0,('exact_duplicate_paragraphs',exact_duplicates)
assert near_duplicate_pairs==0,('near_duplicate_pairs',near_duplicate_pairs)
with ZipFile(v3) as z:
    assert z.testzip() is None; names=set(z.namelist()); assert 'word/document.xml' in names and 'word/settings.xml' in names
    xml=z.read('word/document.xml').decode('utf-8'); settings=z.read('word/settings.xml').decode('utf-8'); assert len(re.findall(r'<w:drawing',xml))==3; assert 'updateFields' in settings
    assert re.search(r'TOC .*?\\o &quot;1-3&quot;',xml) and re.search(r'TOC .*?\\c &quot;Tabela&quot;',xml) and re.search(r'TOC .*?\\c &quot;Figura&quot;',xml)
    assert xml.count('SEQ Tabela')>=21 and xml.count('SEQ Figura')>=3 and xml.count('tblHeader')>=21
    footer_xml=''.join(z.read(n).decode('utf-8') for n in names if n.startswith('word/footer')); assert 'PAGE \\* ARABIC' in footer_xml
    header_xml=''.join(z.read(n).decode('utf-8') for n in names if n.startswith('word/header'))
    assert 'PAGE' not in header_xml, 'page-number fields must not appear in any header; body pagination belongs only in the body-section footer'
    for rel in re.findall(r'Target="(https?://[^"]+)"',z.read('word/_rels/document.xml.rels').decode('utf-8')): assert rel.startswith('http')
# Reference-source ledger: exact pairs between body tokens and unique reference identities.
ref_index=next(i for i,p in enumerate(d.paragraphs) if p.text=='REFERÊNCIAS'); refs=[p.text for p in d.paragraphs[ref_index+1:] if p.text and not p.style.name.startswith('Heading')]
refs=refs[:25]; assert len(refs)==25
assert refs==sorted(refs,key=str.casefold),'references must be alphabetical'
for ref in refs: assert not any(tag in ref for tag in ['[Revisado por pares]','[Fornecedor','[Preprint','[Regulatório','[Norma técnica]']),ref
body='\n'.join(p.text for p in d.paragraphs[:ref_index])
pairs=[('Hu et al., 2022','LoRA: Low-Rank'),('Dettmers et al., 2023','QLoRA: Efficient'),('Ong et al., 2025','RouteLLM:'),('Chen, Zaharia e Zou, 2024','FrugalGPT:'),('Pecher et al., 2025','Comparing Specialised Small'),('Lepagnol et al., 2024','Small Language Models Are Good Too'),('Geifman e El-Yaniv, 2017','Selective Classification'),('Park et al., 2019','CORD:'),('Qwen Team, 2025a','Qwen2.5-VL Technical'),('Qwen Team, 2025b','Qwen3-VL Technical'),('Google DeepMind (2025)','Gemma 3 Technical'),('Microsoft Research (2023)','Phi-2: The Surprising'),('Artificial Analysis, 2026','Intelligence Index v4.1'),('Brasil, 2018','Lei nº 13.709'),('United States, 2026','Clinical Decision Support'),('Associação Brasileira de Normas Técnicas (2024','NBR 14724:2024'),('2025, 2023','NBR 6023:2025'),('2025, 2023','NBR 10520:2023'),('e 2012)','NBR 6024:2012'),('Kim et al., 2022','OCR-Free Document'),('Mathew et al., 2021','DocVQA:'),('Guo et al., 2017','On Calibration'),('Henderson et al., 2020','Towards the Systematic Reporting'),('Poddar et al., 2025','Towards Sustainable NLP'),('Autoridade Nacional de Proteção de Dados, 2024','Resolução CD/ANPD')]
for cite,identity in pairs:
    assert cite.casefold() in body.casefold(),cite
    matches=[r for r in refs if identity.casefold() in r.casefold()]; assert len(matches)==1,(identity,len(matches))

print('V3_QA_PASS','sha256',H(v3),'bytes',v3.stat().st_size,'words',words,'paragraphs',len(d.paragraphs),'headings',len(headings),'tables',len(d.tables),'images',len(d.inline_shapes),'references',len(refs),'boilerplate_hits',boilerplate_hits,'exact_duplicates',exact_duplicates,'near_duplicates',near_duplicate_pairs)
print('PRESERVED',*[h for _,h in old])
