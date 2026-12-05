"""Figure 3: separate track categories within each fixed population panel."""

import numpy as np
from evaluation.common.plotting import plt, FigureOutput
from evaluation.common.context import TRACKS, LABELS, select


def render(dense, output: FigureOutput):
    fig, axes = plt.subplots(1, 2, figsize=(3.35, 2.05), sharey=True, layout="constrained")
    for ax, population in zip(axes, [8192, 32768]):
        for x, track, color, marker in zip(
            range(3), TRACKS, ["#167a9b", "#309268", "#a57939"], ["o", "s", "^"]
        ):
            row = select(dense, track=track, population=population)[0]
            value = row["speedup"]
            low, high = row["ci95"]
            ax.errorbar(
                [x], [value], yerr=np.array([[value - low], [high - value]]),
                color=color, marker=marker, linestyle="none", ms=4,
                capsize=2, lw=1, label=track,
            )
        ax.set_title(f"P = {population:,}", fontsize=8)
        ax.set_xticks(range(3), LABELS, fontsize=6.5, rotation=30)
        ax.set(xlim=(-0.5, 2.5), ylim=(0.85, 5.2))
        ax.axhline(1, color="gray", lw=0.8)
        ax.grid(axis="y", alpha=0.2)
    axes[0].set_ylabel("GA speedup / OpenMP-24")
    fig.supxlabel("Track (N=8192, G=40)", fontsize=8)
    output.save(fig, "smooth_performance")
