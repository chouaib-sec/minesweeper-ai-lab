"""Matplotlib chart generation for Minesweeper AI Lab benchmarks."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import matplotlib

matplotlib.use("Agg")  # Safe offscreen rendering alongside Pygame
import matplotlib.pyplot as plt
import numpy as np

from simulation.metrics import AlgorithmSummary


def generate_comparison_chart(
    summaries: List[AlgorithmSummary],
    output_path: Optional[Path] = None,
) -> Path:
    """Generate a 2x2 dark-themed comparison bar chart from actual benchmark summaries."""
    if not summaries:
        raise ValueError("Cannot generate chart from empty summaries.")

    if output_path is None:
        out_dir = Path(__file__).resolve().parent.parent / "results"
        out_dir.mkdir(parents=True, exist_ok=True)
        output_path = out_dir / "latest_comparison.png"

    names = [s.algorithm for s in summaries]
    x = np.arange(len(names))

    win_rates = [s.win_rate_pct for s in summaries]
    avg_times = [s.avg_time_ms for s in summaries]
    avg_states = [s.avg_states_explored for s in summaries]
    avg_deductions = [s.avg_deductions for s in summaries]
    avg_guesses = [s.avg_guesses for s in summaries]

    plt.style.use("dark_background")
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.2), dpi=110)
    fig.patch.set_facecolor("#12161F")

    palette = ["#38BDF8", "#818CF8", "#34D399", "#FBBF24", "#F472B6", "#FB7185", "#A78BFA"]
    colors = [palette[i % len(palette)] for i in range(len(names))]

    # 1. Win Rate (%)
    ax = axes[0, 0]
    ax.set_facecolor("#181D27")
    bars = ax.bar(x, win_rates, color=colors, width=0.58)
    ax.set_title("Win Rate (%)", fontsize=11, fontweight="bold", color="#E2E8F0")
    ax.set_ylim(0, 108)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=22, ha="right", fontsize=8)
    ax.grid(axis="y", alpha=0.2)
    for bar, val in zip(bars, win_rates):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 2,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#E2E8F0",
        )

    # 2. Average Execution Time (ms)
    ax = axes[0, 1]
    ax.set_facecolor("#181D27")
    bars = ax.bar(x, avg_times, color=colors, width=0.58)
    ax.set_title("Avg Execution Time (ms)", fontsize=11, fontweight="bold", color="#E2E8F0")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=22, ha="right", fontsize=8)
    ax.grid(axis="y", alpha=0.2)
    for bar, val in zip(bars, avg_times):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + max(avg_times) * 0.02 + 0.1,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#E2E8F0",
        )

    # 3. Average States Explored
    ax = axes[1, 0]
    ax.set_facecolor("#181D27")
    bars = ax.bar(x, avg_states, color=colors, width=0.58)
    ax.set_title("Avg States Explored per Game", fontsize=11, fontweight="bold", color="#E2E8F0")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=22, ha="right", fontsize=8)
    ax.grid(axis="y", alpha=0.2)
    for bar, val in zip(bars, avg_states):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + max(avg_states) * 0.02 + 0.1,
            f"{val:.0f}",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#E2E8F0",
        )

    # 4. Logical Deductions vs Guesses
    ax = axes[1, 1]
    ax.set_facecolor("#181D27")
    width = 0.36
    ax.bar(x - width / 2, avg_deductions, width, label="Certain Deductions", color="#34D399")
    ax.bar(x + width / 2, avg_guesses, width, label="Guesses", color="#F59E0B")
    ax.set_title("Avg Deductions vs. Guesses", fontsize=11, fontweight="bold", color="#E2E8F0")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=22, ha="right", fontsize=8)
    ax.legend(fontsize=8, facecolor="#12161F", edgecolor="#2D3748")
    ax.grid(axis="y", alpha=0.2)

    diff = summaries[0].difficulty
    games = summaries[0].games_played
    fig.suptitle(
        f"Minesweeper AI Lab — Benchmark Comparison ({diff}, {games} boards)",
        fontsize=13,
        fontweight="bold",
        color="#F8FAFC",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(output_path, facecolor=fig.get_facecolor())
    plt.close(fig)
    return output_path
