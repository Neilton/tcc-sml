from hashlib import sha256
from pathlib import Path
import re

p = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/teste-sml/docs/superpowers/plans/2026-08-12-tcc-confirmatory-experiment-completion-plan.md")
out = Path(r"C:/Users/work/Documents/Codex/2026-08-12/realtime-voice-chat/outputs/2026-08-12-tcc-confirmatory-experiment-completion-plan.md")
text = p.read_text(encoding="utf-8")
assert p.read_bytes() == out.read_bytes()
for forbidden in [r"\bTBD\b", r"\bTODO\b"]:
    assert not re.search(forbidden, text), forbidden
for forbidden in ["implement later", "fill in details", "Similar to Task", "git commit", "git add"]:
    assert not re.search(forbidden, text, re.I), forbidden
required = [
    "Estado de partida", "Gate 0", "dupla anotação", "router_calibration", "final_test",
    "in-distribution", "OOD/template novo", "R OCR+regras", "L LLM-only", "D C→validação",
    "random same-budget", "always-local", "always-LLM", "oracle", "false accept",
    "custo por documento correto", "p50/p95", "no_external_transfer_rate", "bootstrap pareado",
    "diretório exclusivo", "Análise de erros", "Cronograma", "Rota mínima", "Rota completa",
    "Viabilidade operacional", "Proximidade SLM/LLM", "Benefício do roteamento", "Limites de validade",
    "Não executar API paga", "external-run-authorization.md",
]
for item in required: assert item.casefold() in text.casefold(), item
assert len(re.findall(r"^- \[ \]", text, re.M)) >= 45
assert len(re.findall(r"^## ", text, re.M)) >= 15
print("PLAN_QA_PASS", "sha256", sha256(p.read_bytes()).hexdigest(), "bytes", p.stat().st_size,
      "checkboxes", len(re.findall(r"^- \[ \]", text, re.M)), "h2", len(re.findall(r"^## ", text, re.M)))
