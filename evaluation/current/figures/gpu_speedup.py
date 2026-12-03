"""Renderer for gpu speedup. See evaluation/registry.py."""

import numpy as np
from evaluation.common.plotting import plt, FigureOutput
from evaluation.common.context import TRACKS, LABELS, select


def render(dense, output: FigureOutput):
    fig, ax = plt.subplots(figsize=(3.35, 2.05), layout="constrained")
    # Population is categorical here. Dodge tracks so nearly equal measured
    # speedups and their intervals remain visible without changing their values.
    styles = zip(
        TRACKS,
        LABELS,
        [-0.10, 0, 0.10],
        ["#167a9b", "#309268", "#a57939"],
        ["o", "s", "^"],
        ["-", "--", ":"],
    )
    for t, label, offset, color, marker, linestyle in styles:
        g = [select(dense, track=t, population=p)[0] for p in [8192, 32768]]
        v = np.array([r["speedup"] for r in g])
        lo = np.array([r["ci95"][0] for r in g])
        hi = np.array([r["ci95"][1] for r in g])
        ax.errorbar(
            np.arange(2) + offset,
            v,
            yerr=np.vstack([v - lo, hi - v]),
            color=color,
            marker=marker,
            linestyle=linestyle,
            ms=4,
            capsize=2,
            lw=1,
            label=label,
        )
    ax.set(
        ylabel="GA speedup / OpenMP-24",
        xlabel="Population (N=8192, G=40)",
        xlim=(-0.23, 1.23),
        ylim=(0.85, 5.2),
    )
    ax.set_xticks([0, 1], ["8,192", "32,768"])
    ax.axhline(1, color="gray", lw=0.8)
    ax.legend(fontsize=7, loc="upper left")
    ax.grid(alpha=0.2)
    output.save(fig, "smooth_performance")
