"""Plot tolerance stack-up analysis results."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from tolerance_analysis import AnalysisResult


def plot_stackup_result(result: AnalysisResult, output_path: str | Path) -> Path:
    """Create a tolerance range plot for worst-case and RSS results."""

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    worst_min = result.min_clearance_mm
    worst_max = result.max_clearance_mm
    rss_min = result.rss_min_mm
    rss_max = result.rss_max_mm
    nominal = result.assembly_nominal_mm
    margin = worst_min - result.required_min_clearance_mm

    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(10.5, 3.5))
    worst_y = 0.35
    rss_y = 0.95

    ax.hlines(worst_y, worst_min, worst_max, color="#2f75b5", linewidth=8)
    ax.hlines(rss_y, rss_min, rss_max, color="#70ad47", linewidth=8)
    ax.plot(nominal, worst_y, "o", color="#1f4e79", markersize=7)
    ax.plot(nominal, rss_y, "o", color="#385723", markersize=7)
    ax.vlines([worst_min, worst_max], worst_y - 0.08, worst_y + 0.08, color="#2f75b5", linewidth=1.6)
    ax.vlines([rss_min, rss_max], rss_y - 0.08, rss_y + 0.08, color="#70ad47", linewidth=1.6)

    ax.axvline(result.required_min_clearance_mm, color="#c00000", linestyle="--", linewidth=1.7)
    ax.text(
        result.required_min_clearance_mm + 0.002,
        1.22,
        (
            "Required minimum clearance / 要求最小间隙 "
            f"= {result.required_min_clearance_mm:.3f} mm"
        ),
        color="#c00000",
        ha="left",
        va="center",
        fontsize=9.5,
    )
    ax.axvline(nominal, color="#404040", linestyle=":", linewidth=1.5)
    ax.text(
        nominal + 0.002,
        1.38,
        f"Nominal clearance / 名义间隙 = {nominal:.3f} mm",
        color="#404040",
        ha="left",
        va="center",
        fontsize=9.5,
    )
    ax.text(
        worst_max + 0.003,
        worst_y,
        f"Worst-case / 极值法: {worst_min:.3f} ~ {worst_max:.3f} mm",
        va="center",
        fontsize=9.5,
    )
    ax.text(
        rss_max + 0.003,
        rss_y,
        f"RSS / RSS统计法: {rss_min:.3f} ~ {rss_max:.3f} mm",
        va="center",
        fontsize=9.5,
    )
    ax.text(
        result.required_min_clearance_mm + 0.003,
        0.05,
        f"PASS / 通过: min margin / 最小裕量 = {margin:.3f} mm",
        color="#548235",
        fontweight="bold",
        ha="left",
        va="center",
        fontsize=9.5,
    )

    ax.set_title("Tolerance Stack-up Result\n公差叠加分析结果")
    ax.set_xlabel("Axial clearance range / 轴向间隙范围 (mm)")
    ax.set_ylabel("")
    ax.set_yticks(
        [worst_y, rss_y],
        ["Worst-case clearance / 极值法间隙", "RSS statistical range / RSS统计范围"],
    )
    ax.set_ylim(-0.15, 1.55)
    ax.set_xlim(result.required_min_clearance_mm - 0.015, worst_max + 0.085)
    ax.grid(axis="x", alpha=0.35)
    ax.grid(axis="y", alpha=0.15)
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)
    return output
