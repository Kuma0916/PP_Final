"""Renderer for resident pipeline. See evaluation/registry.py."""

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from evaluation.common.plotting import plt, FigureOutput


def render(output: FigureOutput):
    from matplotlib.path import Path as ArrowPath

    fig, ax = plt.subplots(figsize=(3.35, 2.45))
    ax.axis("off")
    ax.set(xlim=(-0.01, 1.09), ylim=(-0.045, 1.01))

    def box(x, y, w, h, label, color="#edf4f8", size=7):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0,rounding_size=.012",
                lw=0.8,
                fc=color,
                ec="#167a9b",
                zorder=2,
            )
        )
        ax.text(
            x + w / 2,
            y + h / 2,
            label,
            ha="center",
            va="center",
            fontsize=size,
            zorder=4,
        )

    def arrow(points, **kw):
        path = ArrowPath(
            points, [ArrowPath.MOVETO] + [ArrowPath.LINETO] * (len(points) - 1)
        )
        ax.add_patch(
            FancyArrowPatch(
                path=path,
                arrowstyle="-|>",
                mutation_scale=7,
                lw=0.9,
                color="#444444",
                zorder=3,
                **kw
            )
        )

    box(0.02, 0.88, 0.96, 0.10, "CPU: load track + initialize population")
    ax.text(0.03, 0.805, "GPU resident", fontsize=7, weight="bold", va="center")
    arrow([(0.65, 0.88), (0.65, 0.78)])
    ax.text(0.68, 0.83, "upload once", fontsize=6.5, va="center")
    box(0.38, 0.67, 0.54, 0.11, "Current population P × K")
    box(0.38, 0.50, 0.54, 0.11, "Fitness: one path/thread")
    box(0.38, 0.33, 0.54, 0.11, "Tile min → global min")
    box(0.38, 0.12, 0.54, 0.14, "Select, cross, mutate, elite\nNext buffer; swap")
    for y1, y2 in [(0.67, 0.61), (0.50, 0.44), (0.33, 0.26)]:
        arrow([(0.65, y1), (0.65, y2)])
    box(0.015, 0.315, 0.25, 0.14, "CPU log\n1 best float", size=6.7)
    arrow([(0.38, 0.385), (0.265, 0.385)])
    box(0.015, 0.08, 0.25, 0.20, "CPU result\nbest index +\nK controls", size=6.3)
    arrow([(0.38, 0.35), (0.315, 0.35), (0.315, 0.18), (0.265, 0.18)], linestyle="--")
    ax.text(0.292, 0.26, "stop", rotation=90, ha="center", va="center", fontsize=6)
    arrow([(0.92, 0.19), (1.0, 0.19), (1.0, 0.725), (0.92, 0.725)])
    ax.text(
        1.045,
        0.455,
        "next generation",
        rotation=90,
        ha="center",
        va="center",
        fontsize=6.3,
    )
    ax.text(
        0.5,
        0.025,
        "One stream; barriers only in minimum reductions",
        ha="center",
        fontsize=6.5,
    )
    output.save(fig, "resident_pipeline")
