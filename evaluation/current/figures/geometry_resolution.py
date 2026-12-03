"""Renderer for geometry resolution. See evaluation/registry.py."""

from evaluation.common.plotting import plt, FigureOutput


def render(probes, output: FigureOutput):
    fig, ax = plt.subplots(figsize=(3.35, 2.05), layout="constrained")
    for label, color in [
        ("Original C1", "#a57939"),
        ("Raw-knot C2", "#9064a5"),
        ("Fixed 5 m C2", "#167a9b"),
    ]:
        gains = []
        for n in [1024, 4096, 8192, 16384, 32768]:
            rows = [r for r in probes if r["model"] == label and int(r["samples"]) == n]
            center = float(
                next(r["lap_seconds"] for r in rows if r["kind"] == "center")
            )
            fixed = float(
                next(r["lap_seconds"] for r in rows if r["kind"] == "fixed-controls")
            )
            gains.append(100 * (1 - fixed / center))
        ax.plot(
            [1024, 4096, 8192, 16384, 32768],
            gains,
            "o-",
            ms=3,
            lw=1,
            color=color,
            label=label,
        )
    ax.set(
        xscale="log",
        xlabel="Evaluation samples (same archived controls)",
        ylabel="Lap improvement (%)",
    )
    ax.set_xticks([1024, 4096, 8192, 16384, 32768], ["1k", "4k", "8k", "16k", "32k"])
    ax.minorticks_off()
    ax.axhline(0, color="gray", lw=0.8)
    ax.grid(alpha=0.2)
    ax.legend(fontsize=6.5)
    output.save(fig, "geometry_resolution")
