from pathlib import Path
from hashlib import sha256
import re

base=Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/teste-sml")
diag=base/"docs/reviews/2026-08-12-tcc-v2-abnt-substantive-audit.md"
plan=base/"docs/superpowers/plans/2026-08-12-tcc-abnt-substantive-60-page-revision-plan.md"
for p in (diag,plan):
    t=p.read_text(encoding="utf-8")
    for bad in (r"\bTBD\b",r"\bTODO\b","implement later","fill in details","git commit","git add"):
        assert not re.search(bad,t,re.I if "\\b" not in bad else 0),(p,bad)
pt=plan.read_text(encoding="utf-8")
required=["NBR 14724:2024","NBR 6023:2025","NBR 10520:2023","NBR 6024:2012","Gate 0",
"Política de roteamento","a(x) >= tau","router_calibration","final_test","selective risk","fallback_rate",
"no_external_transfer_rate","TTFT","P50/P95","bootstrap pareado","Ablações pré-registradas","RouteLLM",
"Artificial Analysis","cost-per-task","TRACER/91,4","MMLU","Banking77","matriz de figuras",
"aproximadamente 60 páginas","apêndices e anexos","QA estrutural e visual","soffice",
"validation:87","validation:49","R/B/C/L/D","torch allocated","NVML separados"]
required += ["A v2 não está ABNT-completa", "cada citação no corpo aponta para exatamente uma referência completa",
"cada referência recebe ao menos uma citação no corpo", "Bibliografia complementar", "autor ou entidade responsável",
"fornecedor/demo", "origem primária", "margens, fonte, tamanho, espaçamento", "sumário/campos"]
for x in required: assert x.casefold() in pt.casefold(),x
assert len(re.findall(r"^- \[ \]",pt,re.M))>=45
assert len(re.findall(r"^## ",pt,re.M))>=12
dt=diag.read_text(encoding="utf-8")
for x in ["10.753 palavras","1.531 palavras","20 tabelas","48 entradas","31–41 páginas","incerteza","não foi localizado","Tabela 12","validation:87","validation:49"]:
    assert x.casefold() in dt.casefold(),x
print("ABNT_PLAN_QA_PASS", "plan_sha256",sha256(plan.read_bytes()).hexdigest(),"plan_bytes",plan.stat().st_size,"checkboxes",len(re.findall(r"^- \[ \]",pt,re.M)))
print("ABNT_DIAG_QA_PASS", "diag_sha256",sha256(diag.read_bytes()).hexdigest(),"diag_bytes",diag.stat().st_size)
