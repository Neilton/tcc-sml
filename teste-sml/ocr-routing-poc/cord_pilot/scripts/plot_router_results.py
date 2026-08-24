"""Static TCC figures from audited router artifacts.

Chart contract:
- quality comparison: categorical bar, N=100 final test, zero baseline;
- risk x coverage: ordered line over 101 calibration thresholds, N=100 validation;
- quality x API cost: ordered line over the same thresholds using recorded per-document L cost;
- single blue palette root, orange only for the frozen operating point, direct labels and markers.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt

BLUE = "#2563EB"
BLUE_LIGHT = "#BFDBFE"
ORANGE = "#D97706"
INK = "#1F2937"
GRID = "#E5E7EB"


def _style(axis) -> None:
    axis.set_facecolor("white")
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.spines["left"].set_color(INK)
    axis.spines["bottom"].set_color(INK)
    axis.tick_params(colors=INK)


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera figuras estáticas S-L-H para o TCC.")
    parser.add_argument("--final-comparison", type=Path, required=True)
    parser.add_argument("--threshold-sweep", type=Path, required=True)
    parser.add_argument("--calibration-dataset", type=Path, required=True)
    parser.add_argument("--oof-probabilities", type=Path, required=True)
    parser.add_argument("--router-metrics", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    comparison = json.loads(args.final_comparison.read_text(encoding="utf-8"))
    sweep = json.loads(args.threshold_sweep.read_text(encoding="utf-8"))
    dataset = [json.loads(line) for line in args.calibration_dataset.read_text(encoding="utf-8").splitlines()]
    oof = json.loads(args.oof_probabilities.read_text(encoding="utf-8"))
    metrics = json.loads(args.router_metrics.read_text(encoding="utf-8"))
    probabilities = {row["document_id"]: float(row["probability"]) for row in oof}
    selected = metrics["selected_router"]
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    labels = ["S local", "L externo", "H híbrido", "Oracle"]
    values = [comparison["quality"][key] for key in ("S", "L", "H", "oracle")]
    fig, axis = plt.subplots(figsize=(7.2, 4.6), constrained_layout=True)
    colors = [BLUE_LIGHT, BLUE, ORANGE, "#9CA3AF"]
    positions = list(range(len(labels)))
    bars = axis.bar(positions, values, color=colors, edgecolor=INK, linewidth=0.8)
    axis.set_xticks(positions, labels)
    axis.set_ylim(0, 1)
    axis.set_ylabel("Documentos integralmente corretos")
    fig.suptitle("Qualidade por política de execução", fontsize=16, color=INK)
    axis.set_title("CORD-v1, final_test, N=100", fontsize=10, loc="left", color=INK, pad=10)
    axis.bar_label(bars, labels=[f"{value:.0%}" for value in values], padding=3, color=INK)
    _style(axis)
    fig.savefig(output_dir / "final_quality_comparison.png", dpi=180, facecolor="white")
    plt.close(fig)

    coverage = [float(point["local_coverage"]) for point in sweep]
    risk = [float(point["selective_risk"]) for point in sweep]
    fig, axis = plt.subplots(figsize=(7.2, 4.6), constrained_layout=True)
    axis.plot(coverage, risk, color=BLUE, linewidth=1.8, marker="o", markersize=2.5)
    axis.scatter(
        [selected["local_coverage"]], [selected["selective_risk"]],
        color=ORANGE, edgecolor=INK, marker="D", s=70, zorder=3,
        label="Ponto congelado",
    )
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.set_xlabel("Cobertura local")
    axis.set_ylabel("Risco seletivo entre aceites locais")
    fig.suptitle("Risco seletivo por cobertura local", fontsize=16, color=INK)
    axis.set_title(
        "CORD-v1, calibração validation, N=100",
        fontsize=10, loc="left", color=INK, pad=10,
    )
    axis.legend(frameon=False)
    _style(axis)
    fig.savefig(output_dir / "calibration_risk_coverage.png", dpi=180, facecolor="white")
    plt.close(fig)

    costs = []
    for point in sweep:
        threshold = float(point["threshold"])
        costs.append(sum(
            float(row["external_cost_usd"])
            for row in dataset
            if probabilities[row["document_id"]] >= threshold
        ))
    qualities = [float(point["hybrid_quality"]) for point in sweep]
    fig, axis = plt.subplots(figsize=(7.2, 4.6), constrained_layout=True)
    axis.plot(costs, qualities, color=BLUE, linewidth=1.8, marker="o", markersize=2.5)
    axis.scatter(
        [selected["estimated_api_cost_usd_on_calibration"]],
        [selected["hybrid_quality"]],
        color=ORANGE, edgecolor=INK, marker="D", s=70, zorder=3,
        label="Ponto congelado",
    )
    axis.set_xlim(left=0)
    axis.set_ylim(0, 1)
    axis.set_xlabel("Custo de API observado (US$)")
    axis.set_ylabel("Qualidade integral híbrida")
    fig.suptitle("Qualidade por custo de API", fontsize=16, color=INK)
    axis.set_title(
        "CORD-v1, calibração validation, N=100",
        fontsize=10, loc="left", color=INK, pad=10,
    )
    axis.legend(frameon=False)
    _style(axis)
    fig.savefig(output_dir / "calibration_quality_cost.png", dpi=180, facecolor="white")
    plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
