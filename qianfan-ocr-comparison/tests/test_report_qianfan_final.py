from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_paired_contingency_keeps_candidate_and_gemini_direction() -> None:
    spec = importlib.util.find_spec("report_qianfan_final")

    assert spec is not None, "relatório final pareado ainda não foi implementado"
    module = importlib.import_module("report_qianfan_final")

    result = module.paired_contingency(
        [True, True, False, False, True],
        [True, False, True, False, False],
    )

    assert result == {
        "both_correct": 1,
        "candidate_only_correct": 2,
        "gemini_only_correct": 1,
        "both_incorrect": 1,
    }


def test_exact_mcnemar_uses_only_discordant_pairs() -> None:
    spec = importlib.util.find_spec("report_qianfan_final")

    assert spec is not None, "relatório final pareado ainda não foi implementado"
    module = importlib.import_module("report_qianfan_final")

    assert module.exact_mcnemar_pvalue(1, 3) == 0.625
    assert module.exact_mcnemar_pvalue(0, 0) == 1.0
