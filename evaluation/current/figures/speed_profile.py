"""Renderer for speed profile. See evaluation/registry.py."""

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
    fig, axes = plt.subplots(
        2, 1, figsize=(3.35, 2.35), sharex=True, layout="constrained"
    )
    axes[0].plot(
        station[:-1],
        c["speed"] * 3.6,
        "--",
        color="#b35b32",
        lw=0.8,
        label="Centerline",
    )
    axes[0].plot(station[:-1], g["speed"] * 3.6, color="#167a9b", lw=0.9, label="GA")
    axes[0].set_ylabel("Speed (km/h)")
    axes[0].legend(fontsize=6.5, ncol=2)
    axes[1].plot(station, gain, color="#167a9b", lw=0.9)
    axes[1].axhline(0, color="gray", lw=0.6)
    axes[1].set(xlabel="Reference-centerline station (m)", ylabel="Time saved (s)")
    axes[1].text(
        0.98,
        0.10,
        f"Total: {gain[-1]:+.2f} s",
        ha="right",
        transform=axes[1].transAxes,
        fontsize=7,
    )
    for ax in axes:
        ax.axvspan(station[start], station[end], alpha=0.10, color="#309268")
        ax.grid(alpha=0.2)
        ax.xaxis.set_major_locator(MaxNLocator(4))
    output.save(fig, "extension_speed_gain")
