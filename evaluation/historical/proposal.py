#!/usr/bin/env python3
import csv
from pathlib import Path
import statistics as st
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluation.common.plot_audit import save_pdf
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results/study_20261023_v2"
PAPER = ROOT / "paper/proposal"
FIG = PAPER / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update(
    {
        "font.size": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
        "savefig.bbox": "tight",
    }
)
rows = list(csv.DictReader((DATA / "evaluation.csv").open()))
summary = []
for samples in [128, 256, 1024]:
    for pop in [64, 512, 2048, 8192]:
        times = {
            b: [
                float(r["median_total_ms"])
                for r in rows
                if r["backend"] == b
                and int(r["samples"]) == samples
                and int(r["population"]) == pop
            ]
            for b in ["cpu", "omp", "cuda"]
        }
        assert all(len(v) == 3 for v in times.values())
        med = {b: st.median(v) for b, v in times.items()}
        summary.append(
            dict(
                samples=samples,
                population=pop,
                **med,
                cuda_speedup=med["cpu"] / med["cuda"],
                omp_speedup=med["cpu"] / med["omp"],
            )
        )
with (DATA / "summary.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=list(summary[0]))
    w.writeheader()
    w.writerows(summary)
fig, ax = plt.subplots(figsize=(3.35, 2.05), layout="constrained")
for b, label, color, marker in [
    ("cpu", "Serial CPU", "#444444", "o"),
    ("omp", "OpenMP (24)", "#C07B20", "s"),
    ("cuda", "CUDA", "#167D9A", "^"),
]:
    ss = [r for r in summary if r["samples"] == 256]
    ax.plot(
        [r["population"] for r in ss],
        [r[b] for r in ss],
        label=label,
        color=color,
        marker=marker,
        ms=4,
    )
    for r in ss:
        values = [
            float(x["median_total_ms"])
            for x in rows
            if x["backend"] == b
            and int(x["samples"]) == 256
            and int(x["population"]) == r["population"]
        ]
        ax.vlines(r["population"], min(values), max(values), color=color, lw=1)
ax.set(
    xscale="log", yscale="log", xlabel="Population size", ylabel="Batch evaluation (ms)"
)
ax.grid(alpha=0.2)
ax.legend(fontsize=7, loc="upper left")
save_pdf(fig, FIG / "evaluation.pdf")
plt.close(fig)

path = np.genfromtxt(DATA / "cuda_seed42.path.csv", delimiter=",", names=True)
fig, axes = plt.subplots(
    1,
    2,
    figsize=(6.9, 2.05),
    layout="constrained",
    gridspec_kw={"width_ratios": [1, 1.35]},
)
ax = axes[0]
for name, style, label in [
    ("left", "k-", "Boundary"),
    ("right", "k-", None),
    ("center", "--", "Centerline"),
    ("path", "-", "GA"),
]:
    x = np.r_[path[name + "_x"], path[name + "_x"][0]]
    y = np.r_[path[name + "_y"], path[name + "_y"][0]]
    ax.plot(x, y, style, lw=0.8 if name in ["left", "right"] else 1.2, label=label)
ax.set(aspect="equal", xlabel="x (m)", ylabel="y (m)")
ax.legend(fontsize=6, loc="upper right")
for seed in [17, 42, 91]:
    h = np.genfromtxt(DATA / f"cuda_seed{seed}.history.csv", delimiter=",", names=True)
    axes[1].plot(h["generation"], h["best_fitness"], label=f"Seed {seed}")
axes[1].axhline(18.2849, color="gray", ls="--", lw=0.8, label="Centerline")
axes[1].set(xlabel="Generation", ylabel="Best estimated lap time (s)")
axes[1].legend(fontsize=6)
axes[1].grid(alpha=0.2)
save_pdf(fig, FIG / "racing.pdf")
plt.close(fig)

distance = np.r_[
    0, np.cumsum(np.hypot(np.diff(path["path_x"]), np.diff(path["path_y"])))
]
fig, ax = plt.subplots(figsize=(6.5, 2.5), layout="constrained")
ax.plot(distance, path["speed"], color="#167D9A")
ax.set(
    xlabel="Distance along optimized path (m)",
    ylabel="Estimated speed (m/s)",
    title="CUDA GA, seed 42: simplified-model speed profile",
)
ax.grid(alpha=0.2)
save_pdf(fig, DATA / "speed_profile.pdf")
plt.close(fig)

fig, ax = plt.subplots(figsize=(3.35, 1.6))
ax.set(xlim=(0, 10), ylim=(0, 5))
ax.axis("off")
boxes = [
    (0.2, 3.15, 3.8, 1.45, "CPU evolution\nselection, crossover\nmutation, elitism"),
    (
        5.1,
        3.15,
        4.6,
        1.45,
        "Transfers each generation\npopulation to GPU\nfitness back to CPU",
    ),
    (
        5.1,
        0.45,
        4.6,
        1.55,
        "GPU candidate evaluation\npath, curvature\nspeed sweeps, lap time",
    ),
    (0.2, 0.45, 3.8, 1.55, "GPU persistent data\ntrack and scratch\nallocated once"),
]
for x, y, w, h, label in boxes:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.06",
            facecolor="#EFF5F8",
            edgecolor="#23647B",
            lw=0.8,
        )
    )
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=6.2)
for start, end in [
    ((4.1, 3.9), (5, 3.9)),
    ((7.4, 3.2), (7.4, 2.15)),
    ((4.2, 0.95), (5, 0.95)),
]:
    ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->", lw=0.9))
ax.annotate(
    "",
    xy=(4.1, 3.55),
    xytext=(5.0, 1.65),
    arrowprops=dict(arrowstyle="->", lw=0.9, connectionstyle="arc3,rad=-.1"),
)
save_pdf(fig, FIG / "architecture.pdf")
plt.close(fig)

ga = list(csv.DictReader((DATA / "ga.csv").open()))
ref = next(r for r in summary if r["population"] == 2048 and r["samples"] == 256)
ga_times = {
    b: st.median(float(r["ga_wall_ms"]) for r in ga if r["backend"] == b)
    for b in ["cpu", "omp", "cuda"]
}
tex = (
    r"\newcommand{\SerialBatch}{"
    + f"{ref['cpu']:.2f}"
    + "}\n"
    + r"\newcommand{\OmpBatch}{"
    + f"{ref['omp']:.2f}"
    + "}\n"
    + r"\newcommand{\CudaBatch}{"
    + f"{ref['cuda']:.2f}"
    + "}\n"
    + r"\newcommand{\CudaSpeedup}{"
    + f"{ref['cuda_speedup']:.1f}"
    + "}\n"
    + r"\newcommand{\SerialGA}{"
    + f"{ga_times['cpu']:.0f}"
    + "}\n"
    + r"\newcommand{\OmpGA}{"
    + f"{ga_times['omp']:.0f}"
    + "}\n"
    + r"\newcommand{\CudaGA}{"
    + f"{ga_times['cuda']:.0f}"
    + "}\n"
)
(PAPER / "measurements.tex").write_text(tex)
print(tex)
print("GA best:", [(r["backend"], r["seed"], r["best_fitness"]) for r in ga])
print("summary:", ref)
