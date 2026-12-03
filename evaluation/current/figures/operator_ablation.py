"""Renderer for operator ablation. See evaluation/registry.py."""

import numpy as np
from evaluation.common.plotting import plt, FigureOutput
from evaluation.common.context import TRACKS, LABELS, select


def render(methods, output: FigureOutput):
    fig, ax = plt.subplots(figsize=(3.35, 2.2))
    fig.subplots_adjust(left=0.17, right=0.99, bottom=0.18, top=0.76)
    for offset, mode, marker, color, label in [
        (-0.24, "ga", "o", "#167a9b", "Full GA"),
        (-0.08, "mutation", "s", "#309268", "Mutation only"),
        (0.08, "crossover", "^", "#a57939", "Crossover only"),
        (0.24, "random", "x", "#9064a5", "Random"),
    ]:
        a = [select(methods, track=t, mode=mode)[0] for t in TRACKS]
        v = np.array([r["gain"] for r in a])
        lo = np.array([r["ci95"][0] for r in a])
        hi = np.array([r["ci95"][1] for r in a])
        ax.errorbar(
            np.arange(3) + offset,
            v,
            yerr=np.vstack([v - lo, hi - v]),
            fmt=marker,
            color=color,
            capsize=2,
            ms=4,
            label=label,
            lw=0.8,
        )
    ax.axhline(0, color="gray", lw=0.7)
    ax.set_xticks(range(3), LABELS)
    ax.set_ylabel("Lap improvement (%)")
    fig.legend(
        *ax.get_legend_handles_labels(),
        fontsize=6.5,
        ncol=2,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.0)
    )
    ax.grid(axis="y", alpha=0.2)
    output.save(fig, "extension_operators")
