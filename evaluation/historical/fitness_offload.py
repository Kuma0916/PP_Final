#!/usr/bin/env python3
"""Generate final-study tables and standalone research figures from saved data."""

from pathlib import Path
import csv, json, statistics as st
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluation.common.plot_audit import save_pdf
from matplotlib.patches import FancyBboxPatch
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results/final_20261128"
REPORT = ROOT / "paper"
FIG = REPORT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
TRACKS = ["berlin_2018", "handling_track", "modena_2019"]
LABELS = ["Berlin", "Handling", "Modena"]
BACKENDS = ["cpu", "omp", "cuda", "cuda-soa"]
NAMES = ["Serial", "OpenMP-24", "CUDA-CM", "CUDA-SM"]
COLORS = ["#54565b", "#be7723", "#247b9c", "#9d3f72"]
MARKERS = ["o", "s", "^", "D"]
plt.rcParams.update(
    {
        "font.size": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
        "savefig.bbox": "tight",
    }
)


def read(name):
    return list(csv.DictReader((DATA / name).open()))


def median(rows, key):
    return st.median(float(r[key]) for r in rows)


bench = read("benchmarks.csv")
search = read("searches.csv")
validation = read("validation.csv")
centers = read("centerlines.csv")
repaired = read("repaired.csv")
assert (DATA / "COMPLETE").exists(), "study must finish before analysis"


def select(rows, **where):
    return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in where.items())]


def save(fig, name):
    save_pdf(fig, FIG / (name + ".pdf"))
    fig.savefig(FIG / (name + ".png"), dpi=170)
    plt.close(fig)


reference = []
for track in TRACKS:
    row = {"track": track}
    for b in BACKENDS:
        group = select(
            bench,
            track=track,
            group="evaluation",
            population=2048,
            samples=256,
            backend=b,
        )
        row[b] = median(group, "median_total_ms")
    row["speedup"] = row["cpu"] / row["cuda-soa"]
    reference.append(row)
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.1), layout="constrained", sharey=True)
for ax, track, title in zip(axes, TRACKS, LABELS):
    for b, name, color, marker in zip(BACKENDS, NAMES, COLORS, MARKERS):
        groups = [
            select(
                bench,
                group="evaluation",
                track=track,
                population=p,
                samples=256,
                backend=b,
            )
            for p in [64, 512, 2048, 8192]
        ]
        vals = [median(g, "median_total_ms") for g in groups]
        ax.plot(
            [64, 512, 2048, 8192], vals, label=name, color=color, marker=marker, ms=3
        )
        for p, g in zip([64, 512, 2048, 8192], groups):
            times = [float(r["median_total_ms"]) for r in g]
            ax.vlines(p, min(times), max(times), color=color, lw=0.7)
    ax.set(xscale="log", yscale="log", xlabel="Population", title=title)
    ax.grid(alpha=0.2)
axes[0].set_ylabel("Evaluation time (ms)")
axes[0].legend(fontsize=6)
save(fig, "throughput")

fig, axes = plt.subplots(1, 2, figsize=(7, 2.1), layout="constrained")
scaling = []
for track, title, color in zip(TRACKS, LABELS, COLORS):
    times = [
        median(
            select(bench, group="scaling", track=track, threads=t), "median_total_ms"
        )
        for t in [1, 2, 4, 8, 12, 24]
    ]
    speed = times[0] / np.array(times)
    axes[0].plot([1, 2, 4, 8, 12, 24], speed, "o-", label=title, color=color, ms=3)
    axes[1].plot(
        [1, 2, 4, 8, 12, 24],
        speed / np.array([1, 2, 4, 8, 12, 24]),
        "o-",
        color=color,
        ms=3,
    )
    scaling.append(
        {
            "track": track,
            "speedup24": float(speed[-1]),
            "efficiency24": float(speed[-1] / 24),
        }
    )
axes[0].plot([1, 24], [1, 24], "--", color="gray", lw=0.8, label="Ideal")
axes[0].set(xlabel="CPU threads", ylabel="Speedup over OpenMP-1")
axes[0].legend(fontsize=6)
axes[1].set(xlabel="CPU threads", ylabel="Parallel efficiency", ylim=(0, 1.15))
for ax in axes:
    ax.grid(alpha=0.2)
save(fig, "scaling")

fig, axes = plt.subplots(1, 2, figsize=(7, 2.15), layout="constrained")
ablation = []
for i, b in enumerate(BACKENDS):
    ratios = []
    for t in TRACKS:
        fixed = median(
            select(bench, group="ablation", track=t, backend=b, adaptive=0),
            "median_total_ms",
        )
        adaptive = median(
            select(bench, group="ablation", track=t, backend=b, adaptive=1),
            "median_total_ms",
        )
        ratios.append(fixed / adaptive)
        ablation.append(
            {
                "track": t,
                "backend": b,
                "fixed_ms": fixed,
                "adaptive_ms": adaptive,
                "speedup": fixed / adaptive,
            }
        )
    axes[0].bar(
        np.arange(3) + (i - 1.5) * 0.19,
        ratios,
        width=0.18,
        color=COLORS[i],
        label=NAMES[i],
    )
axes[0].set(xticks=range(3), xticklabels=LABELS, ylabel="Fixed-16 / adaptive time")
axes[0].legend(fontsize=6, ncol=2)
layout = []
for n, color in zip([128, 256, 1024], COLORS):
    ratios = []
    for p in [64, 512, 2048, 8192]:
        pairs = []
        for t in TRACKS:
            cm = median(
                select(
                    bench,
                    group="evaluation",
                    track=t,
                    population=p,
                    samples=n,
                    backend="cuda",
                ),
                "median_total_ms",
            )
            sm = median(
                select(
                    bench,
                    group="evaluation",
                    track=t,
                    population=p,
                    samples=n,
                    backend="cuda-soa",
                ),
                "median_total_ms",
            )
            pairs.append(cm / sm)
            layout.append(
                {"track": t, "samples": n, "population": p, "cm_over_sm": cm / sm}
            )
        ratios.append(float(np.exp(np.mean(np.log(pairs)))))
    axes[1].plot([64, 512, 2048, 8192], ratios, "o-", label=f"N={n}", color=color, ms=3)
axes[1].axhline(1, color="gray", ls="--", lw=0.8)
axes[1].set(xscale="log", xlabel="Population", ylabel="CUDA-CM / CUDA-SM time")
axes[1].legend(fontsize=6)
axes[1].grid(alpha=0.2)
save(fig, "ablation")

fig, axes = plt.subplots(1, 3, figsize=(7, 2.05), layout="constrained", sharey=True)
ga_times = []
for ax, t, title in zip(axes, TRACKS, LABELS):
    rows = []
    for b in BACKENDS:
        values = [
            float(r["delivered_ms"])
            for r in select(repaired, track=t, mode="fixed", backend=b)
        ]
        rows.append(values)
        ga_times.append(
            {
                "track": t,
                "backend": b,
                "median_ms": float(np.median(values)),
                "search_ms": median(
                    select(search, track=t, mode="fixed", backend=b), "ga_wall_ms"
                ),
                "eval_ms": median(
                    select(search, track=t, mode="fixed", backend=b),
                    "total_evaluation_ms",
                ),
            }
        )
    bp = ax.boxplot(
        rows,
        tick_labels=["CPU", "OMP", "CM", "SM"],
        patch_artist=True,
        showfliers=False,
    )
    for patch, color in zip(bp["boxes"], COLORS):
        patch.set_facecolor(color)
        patch.set_alpha(0.65)
    ax.set(yscale="log", title=title)
    ax.grid(axis="y", alpha=0.2)
axes[0].set_ylabel("Cold GA + dense repair (ms)")
save(fig, "search_time")

fig, axes = plt.subplots(1, 3, figsize=(7, 2.1), layout="constrained")
quality = []
for ax, t, title in zip(axes, TRACKS, LABELS):
    ref = float(select(centers, track=t, samples=4096)[0]["lap_seconds"])
    values = []
    for mode in ["fixed", "random"]:
        g = select(repaired, track=t, backend="cuda-soa", mode=mode)
        feasible = [
            float(r["lap_seconds"]) for r in g if float(r["boundary_excess_m"]) <= 1e-4
        ]
        values.append(feasible)
        quality.append(
            {
                "track": t,
                "mode": mode,
                "feasible": len(feasible),
                "total": len(g),
                "median_lap": float(np.median(feasible)) if feasible else None,
                "centerline": ref,
                "improvement_pct": (
                    100 * (1 - float(np.median(feasible)) / ref) if feasible else None
                ),
            }
        )
    ax.boxplot(values, tick_labels=["GA", "Random"], showfliers=True)
    ax.axhline(ref, ls="--", color="gray", lw=0.8, label="Centerline")
    ax.set(title=title, ylabel="Dense lap time (s)")
    ax.grid(axis="y", alpha=0.2)
save(fig, "quality")

fig, axes = plt.subplots(1, 3, figsize=(7, 2.25), layout="constrained")
for ax, t, title in zip(axes, TRACKS, LABELS):
    p = DATA / "resolution" / f"{t}_42_ga.repaired.path.csv"
    d = np.genfromtxt(p, delimiter=",", names=True)
    for prefix, color, ls, label in [
        ("left", "#555", "-", "Boundary"),
        ("right", "#555", "-", None),
        ("center", "#ba7827", "--", "Centerline"),
        ("path", "#247b9c", "-", "GA"),
    ]:
        x = np.r_[d[prefix + "_x"], d[prefix + "_x"][0]]
        y = np.r_[d[prefix + "_y"], d[prefix + "_y"][0]]
        ax.plot(
            x,
            y,
            color=color,
            ls=ls,
            lw=0.6 if prefix in ["left", "right"] else 1,
            label=label,
        )
    ax.set(aspect="equal", title=title, xlabel="x (m)", ylabel="y (m)")
axes[0].legend(fontsize=5)
save(fig, "tracks")

fig, axes = plt.subplots(1, 3, figsize=(7, 2.1), layout="constrained")
for ax, t, title in zip(axes, TRACKS, LABELS):
    ref = float(select(centers, track=t, samples=512)[0]["lap_seconds"])
    for b, name, color in zip(BACKENDS, NAMES, COLORS):
        histories = []
        grid = np.linspace(0, 650, 131)
        for row in select(search, mode="budget", track=t, backend=b):
            history = (
                DATA / "search" / (Path(row["output_prefix"]).name + ".history.csv")
            )
            h = np.genfromtxt(history, delimiter=",", names=True)
            h = np.atleast_1d(h)
            ix = np.searchsorted(h["elapsed_ms"], grid, side="right") - 1
            curve = np.where(ix >= 0, h["best_fitness"][np.maximum(ix, 0)], ref)
            histories.append(curve)
        med = np.median(histories, axis=0)
        ax.plot(grid, med, label=name, color=color)
    ax.set(
        title=title,
        xlabel="Cold search time (ms)",
        ylabel="Coarse fitness / centerline",
        ylim=(0.85, 1.01),
    )
    # Normalize plotted fitness only after collecting each track's scale.
    for line in ax.lines:
        line.set_ydata(line.get_ydata() / ref)
    ax.axvline(500, color="gray", ls="--", lw=0.8)
    ax.grid(alpha=0.2)
axes[0].legend(fontsize=6)
save(fig, "quality_time")

fig, ax = plt.subplots(figsize=(7, 1.45))
ax.axis("off")
ax.set(xlim=(0, 10), ylim=(0, 2))
for x, w, text in [
    (0, 2, "CPU GA\nselection / crossover\nmutation / elite"),
    (2.6, 1.5, "H2D\nchromosomes"),
    (4.7, 2.5, "CUDA fitness\nindependent candidates"),
    (7.8, 2.1, "D2H / synchronize\nfitness to CPU"),
]:
    ax.add_patch(
        FancyBboxPatch(
            (x, 0.6),
            w,
            1,
            boxstyle="round,pad=.03",
            facecolor="#edf4f8",
            edgecolor="#247b9c",
        )
    )
    ax.text(x + w / 2, 1.1, text, ha="center", va="center", fontsize=8)
    if x:
        ax.annotate(
            "",
            xy=(x - 0.08, 1.1),
            xytext=(x - 0.48, 1.1),
            arrowprops=dict(arrowstyle="->"),
        )
ax.annotate(
    "",
    xy=(0.2, 0.45),
    xytext=(9.7, 0.45),
    arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=-.035"),
)
ax.text(
    5,
    0.1,
    "Track and scratch allocations persist across generations; CPU evolution remains serial.",
    ha="center",
    fontsize=8,
)
save(fig, "architecture")

statistics = []
for t in TRACKS:
    ga = {
        r["seed"]: float(r["lap_seconds"])
        for r in select(repaired, track=t, backend="cuda-soa", mode="fixed")
    }
    rs = {
        r["seed"]: float(r["lap_seconds"])
        for r in select(repaired, track=t, backend="cuda-soa", mode="random")
    }
    pairs = sorted(ga.keys() & rs.keys())
    dif = np.array([rs[s] - ga[s] for s in pairs])
    pvalue = float(wilcoxon(dif, alternative="greater").pvalue) if np.any(dif) else 1.0
    rng = np.random.default_rng(20261128)
    bootstrap = np.median(rng.choice(dif, (10000, len(dif))), axis=1)
    statistics.append(
        {
            "track": t,
            "paired_n": len(pairs),
            "random_minus_ga_median": float(np.median(dif)),
            "ci95": [float(x) for x in np.percentile(bootstrap, [2.5, 97.5])],
            "p_raw": pvalue,
        }
    )
order = sorted(range(3), key=lambda i: statistics[i]["p_raw"])
running = 0
for rank, i in enumerate(order):
    running = max(running, (3 - rank) * statistics[i]["p_raw"])
    statistics[i]["p_holm"] = min(1.0, running)
summary = {
    "reference": reference,
    "scaling": scaling,
    "ablation": ablation,
    "layout": layout,
    "ga_times": ga_times,
    "quality": quality,
    "statistics": statistics,
    "benchmark_count": len(bench),
    "search_count": len(search),
    "feasible_dense": sum(
        r["feasible"] == "1" for r in select(validation, samples=4096)
    ),
    "dense_count": len(select(validation, samples=4096)),
    "repaired_count": len(repaired),
    "scaled_count": sum(float(r["scale"]) < 1 for r in repaired),
    "min_scale": min(float(r["scale"]) for r in repaired),
    "repair_median_ms": median(repaired, "repair_ms"),
}
resolution = read("resolution.csv")
dense_quality = []
dense_statistics = []
fig, ax = plt.subplots(figsize=(7, 2.25), layout="constrained")
for i, method in enumerate(["ga", "random"]):
    values = []
    for t in TRACKS:
        group = select(resolution, track=t, method=method)
        center = float(select(centers, track=t, samples=4096)[0]["lap_seconds"])
        lap = median(group, "lap_seconds")
        gain = 100 * (1 - lap / center)
        values.append(gain)
        dense_quality.append(
            {
                "track": t,
                "method": method,
                "median_lap": lap,
                "centerline": center,
                "improvement_pct": gain,
                "median_search_ms": median(group, "ga_wall_ms"),
            }
        )
    ax.bar(
        np.arange(3) + (i - 0.5) * 0.25,
        values,
        width=0.24,
        label="Dense GA" if method == "ga" else "Dense random",
        color=COLORS[2 + i],
    )
ax.bar(
    np.arange(3) - 0.4,
    [r["improvement_pct"] for r in quality if r["mode"] == "fixed"],
    width=0.17,
    label="Coarse GA, dense re-score",
    color=COLORS[1],
)
ax.axhline(0, color="gray", lw=0.8)
ax.set(
    xticks=range(3), xticklabels=LABELS, ylabel="Improvement over dense centerline (%)"
)
ax.legend(fontsize=6, ncol=3)
ax.grid(axis="y", alpha=0.2)
save(fig, "resolution")
for t in TRACKS:
    ga = {
        r["seed"]: float(r["lap_seconds"])
        for r in select(resolution, track=t, method="ga")
    }
    rs = {
        r["seed"]: float(r["lap_seconds"])
        for r in select(resolution, track=t, method="random")
    }
    pairs = sorted(ga)
    dif = np.array([rs[s] - ga[s] for s in pairs])
    rng = np.random.default_rng(20261128)
    boot = np.median(rng.choice(dif, (10000, len(dif))), axis=1)
    dense_statistics.append(
        {
            "track": t,
            "paired_n": len(pairs),
            "random_minus_ga_median": float(np.median(dif)),
            "ci95": [float(v) for v in np.percentile(boot, [2.5, 97.5])],
            "p_raw": (
                float(wilcoxon(dif, alternative="greater").pvalue)
                if np.any(dif)
                else 1.0
            ),
        }
    )
running = 0
for rank, i in enumerate(sorted(range(3), key=lambda i: dense_statistics[i]["p_raw"])):
    running = max(running, (3 - rank) * dense_statistics[i]["p_raw"])
    dense_statistics[i]["p_holm"] = min(1.0, running)
summary.update(dense_quality=dense_quality, dense_statistics=dense_statistics)
cross = read("cross_gpu/summary.csv")
cross_summary = []
for gpu in [0, 1]:
    for n in [256, 1024]:
        for p in [2048, 8192]:
            for backend in ["cuda", "cuda-soa"]:
                cross_summary.append(
                    {
                        "gpu": gpu,
                        "samples": n,
                        "population": p,
                        "backend": backend,
                        "median_ms": median(
                            select(
                                cross, gpu=gpu, samples=n, population=p, backend=backend
                            ),
                            "median_total_ms",
                        ),
                    }
                )
summary.update(cross_gpu=cross_summary, cross_gpu_configs=len(cross))
(DATA / "analysis.json").write_text(json.dumps(summary, indent=2))
commands = ""
for i, r in enumerate(reference):
    for b, macro in zip(BACKENDS, ["CPU", "OMP", "CM", "SM"]):
        commands += f'\\newcommand{{\\T{macro}{["Berlin","Handling","Modena"][i]}}}{{{r[b]:.3f}}}\n'
(REPORT / "measurements.tex").write_text(commands)
print(
    json.dumps(
        {
            k: summary[k]
            for k in [
                "reference",
                "scaling",
                "ga_times",
                "quality",
                "statistics",
                "feasible_dense",
                "dense_count",
            ]
        },
        indent=2,
    )
)
