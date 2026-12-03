"""Renderer for transfer overhead. See evaluation/registry.py."""

import numpy as np
from evaluation.common.plotting import plt, FigureOutput
from evaluation.common.context import select


def render(traffic, output: FigureOutput):
    fig, ax = plt.subplots(figsize=(3.35, 2.05), layout="constrained")
    workloads = [(8192, 256), (8192, 1024), (32768, 256), (32768, 1024)]
    for offset, mode, color, label in [
        (-0.16, "readback", "#a57939", "Population download"),
        (0.16, "roundtrip", "#167a9b", "Population round trip"),
    ]:
        g = [
            select(traffic, population=p, samples=n, mode=mode)[0] for p, n in workloads
        ]
        v = np.array([100 * (r["ratio"] - 1) for r in g])
        lo = np.array([100 * (r["ci95"][0] - 1) for r in g])
        hi = np.array([100 * (r["ci95"][1] - 1) for r in g])
        ax.bar(np.arange(4) + offset, v, 0.28, color=color, label=label)
        ax.errorbar(
            np.arange(4) + offset,
            v,
            yerr=np.vstack([v - lo, hi - v]),
            fmt="none",
            ecolor="#333333",
            capsize=2,
            lw=0.8,
        )
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(range(4), [f"P={p//1024}k\nN={n}" for p, n in workloads], fontsize=7)
    ax.set_ylabel("Extra loop time (%)")
    ax.legend(fontsize=6.5)
    ax.grid(axis="y", alpha=0.2)
    output.save(fig, "extension_traffic")
