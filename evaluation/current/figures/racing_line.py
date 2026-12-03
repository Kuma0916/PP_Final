"""Renderer for racing line. See evaluation/registry.py."""

import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator
from evaluation.common.plotting import plt, FigureOutput


def render(case, output: FigureOutput):
    c = case.centerline
    g = case.optimized
    gc = case.center_geometry
    gg = case.optimized_geometry
    station = case.station
    gain = case.gain
    start = case.start
    end = case.end
    fig, axes = plt.subplots(1, 2, figsize=(3.35, 2.2))
    fig.subplots_adjust(left=0.16, right=0.99, bottom=0.20, top=0.78, wspace=0.55)
    left = np.column_stack([c["left_x"], c["left_y"]])
    right = np.column_stack([c["right_x"], c["right_y"]])
    for ax in axes:
        for edge in [left, right]:
            ax.plot(*np.vstack([edge, edge[0]]).T, color="#aaaaaa", lw=0.6)
        ax.plot(
            *np.vstack([gc["xy"], gc["xy"][0]]).T,
            "--",
            color="#b35b32",
            lw=0.8,
            label="Centerline"
        )
        ax.plot(
            *np.vstack([gg["xy"], gg["xy"][0]]).T, color="#167a9b", lw=1, label="GA"
        )
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
        ax.tick_params(labelsize=6.5)
    axes[0].set_ylabel("y (m)")
    axes[0].set_title("(a) Full lap", fontsize=8)
    points = np.vstack([left[start:end], right[start:end]])
    lo = points.min(axis=0) - 2
    hi = points.max(axis=0) + 2
    axes[0].add_patch(Rectangle(lo, *(hi - lo), fill=False, color="#309268", lw=0.8))
    axes[1].set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]))
    axes[1].set_title("(b) 80 m section", fontsize=8)
    for ax in axes:
        ax.xaxis.set_major_locator(MaxNLocator(3))
        ax.yaxis.set_major_locator(MaxNLocator(4))
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper center",
        ncol=2,
        fontsize=7,
        bbox_to_anchor=(0.5, 1.01)
    )
    output.save(fig, "extension_racing_line")
