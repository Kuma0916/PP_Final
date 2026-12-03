#!/usr/bin/env python3
"""GPU-focused analysis and compact publication figures, with all cases retained."""

from pathlib import Path
import csv, json, statistics as st
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluation.common.plot_audit import save_pdf
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results/gpu_focus_20261129"
REPORT = ROOT / "paper"
FIG = REPORT / "figures"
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
TRACKS = ["berlin_2018", "handling_track", "modena_2019"]
LABELS = ["Berlin", "Handling", "Modena"]


def read(name):
    return list(csv.DictReader((DATA / name).open()))


def select(rows, **kw):
    return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in kw.items())]


def med(rows, key):
    return st.median(float(r[key]) for r in rows)


def save(fig, name):
    save_pdf(fig, FIG / (name + ".pdf"))
    fig.savefig(FIG / (name + ".png"), dpi=170)
    plt.close(fig)


def ci(values):
    a = np.array(values)
    rng = np.random.default_rng(20261129)
    boot = np.median(rng.choice(a, (10000, len(a))), axis=1)
    return [float(x) for x in np.percentile(boot, [2.5, 97.5])]


assert (DATA / "COMPLETE").exists()
rows = read("searches.csv")
repaired = read("repaired.csv")
bench = read("benchmarks.csv")
speedups = []
for track in TRACKS:
    for pop in [1024, 8192, 32768]:
        for warm in [0, 1]:
            reference = select(
                rows,
                group="population",
                track=track,
                population=pop,
                backend="omp",
                warm=warm,
            )
            for b in ["cuda", "cuda-resident"]:
                group = select(
                    rows,
                    group="population",
                    track=track,
                    population=pop,
                    backend=b,
                    warm=warm,
                )
                ref = {r["seed"]: float(r["ga_wall_ms"]) for r in reference}
                ratios = [ref[r["seed"]] / float(r["ga_wall_ms"]) for r in group]
                assert len(ratios) == 10
                speedups.append(
                    {
                        "track": track,
                        "population": pop,
                        "warm": warm,
                        "backend": b,
                        "median_ratio": float(np.median(ratios)),
                        "ci95": ci(ratios),
                        "omp_ms": med(reference, "ga_wall_ms"),
                        "gpu_ms": med(group, "ga_wall_ms"),
                        "gpu_setup_ms": med(group, "setup_ms"),
                    }
                )

fig, ax = plt.subplots(figsize=(3.35, 2.12), layout="constrained")
for b, color in [("cuda", "#a57939"), ("cuda-resident", "#167a9b")]:
    for w, style in [(0, "-"), (1, "--")]:
        vals = []
        lo = []
        hi = []
        for p in [1024, 8192, 32768]:
            g = select(speedups, population=p, backend=b, warm=w)
            v = [r["median_ratio"] for r in g]
            vals.append(float(np.exp(np.mean(np.log(v)))))
            lo.append(min(v))
            hi.append(max(v))
        name = ("Resident" if b == "cuda-resident" else "Fitness-only") + (
            " warm" if w else " cold"
        )
        ax.plot(
            [1024, 8192, 32768],
            vals,
            style,
            color=color,
            marker="o" if not w else "^",
            ms=3,
            label=name,
        )
        if b == "cuda-resident":
            ax.fill_between([1024, 8192, 32768], lo, hi, color=color, alpha=0.1)
ax.axhline(1, color="gray", lw=0.8)
ax.set(
    xscale="log", xlabel="Population (N=1024, G=80)", ylabel="GA speedup over OpenMP-24"
)
ax.set_xticks([1024, 8192, 32768], ["1,024", "8,192", "32,768"])
ax.minorticks_off()
ax.legend(fontsize=6, ncol=2)
ax.grid(alpha=0.2)
save(fig, "gpu_ga_speedup")

fig, ax = plt.subplots(figsize=(3.35, 1.95), layout="constrained")
for n, color in [(256, "#a57939"), (1024, "#167a9b")]:
    values = []
    for p in [1024, 8192, 32768, 65536]:
        ratios = []
        for t in TRACKS:
            a = med(
                select(bench, track=t, population=p, samples=n, backend="omp"),
                "median_total_ms",
            )
            b = med(
                select(bench, track=t, population=p, samples=n, backend="cuda"),
                "median_total_ms",
            )
            ratios.append(a / b)
        values.append(float(np.exp(np.mean(np.log(ratios)))))
    ax.plot([1024, 8192, 32768, 65536], values, "o-", color=color, ms=3, label=f"N={n}")
ax.axhline(1, color="gray", lw=0.8)
ax.set(xscale="log", xlabel="Population", ylabel="Batch speedup over OpenMP-24")
ax.legend(fontsize=7)
ax.grid(alpha=0.2)
ax.set_xticks([1024, 8192, 32768, 65536], ["1,024", "8,192", "32,768", "65,536"])
ax.minorticks_off()
save(fig, "gpu_batch_scaling")

length = []
fig, ax = plt.subplots(figsize=(3.35, 1.95), layout="constrained")
for b, color in [("cuda", "#a57939"), ("cuda-resident", "#167a9b")]:
    vals = []
    for g in [20, 80, 320]:
        group = "population" if g == 80 else "length"
        base = select(
            rows,
            group=group,
            track="berlin_2018",
            population=8192,
            backend="omp",
            warm=0,
            requested_generations=g,
        )
        gpu = select(
            rows,
            group=group,
            track="berlin_2018",
            population=8192,
            backend=b,
            warm=0,
            requested_generations=g,
        )
        a = {r["seed"]: float(r["ga_wall_ms"]) for r in base}
        ratios = [
            a[r["seed"]] / float(r["ga_wall_ms"])
            for r in gpu
            if r["seed"] in ["17", "42", "91"]
        ]
        v = float(np.median(ratios))
        vals.append(v)
        length.append(
            {"backend": b, "generations": g, "speedup": v, "ci95": ci(ratios)}
        )
    ax.plot(
        [20, 80, 320],
        vals,
        "o-",
        color=color,
        ms=3,
        label="Resident" if b == "cuda-resident" else "Fitness-only",
    )
ax.axhline(1, color="gray", lw=0.8)
ax.set(
    xscale="log",
    xlabel="Generations (Berlin, P=8192)",
    ylabel="Cold GA speedup over OMP-24",
)
ax.legend(fontsize=7)
ax.grid(alpha=0.2)
ax.set_xticks([20, 80, 320], ["20", "80", "320"])
ax.minorticks_off()
save(fig, "gpu_amortization")

quality = []
quality_pairs = []
oldcenters = list(
    csv.DictReader((ROOT / "results/final_20261128/centerlines.csv").open())
)
for t in TRACKS:
    center = float(select(oldcenters, track=t, samples=4096)[0]["lap_seconds"])
    for b in ["omp", "cuda-resident"]:
        g = select(repaired, group="budget", track=t, backend=b)
        quality.append(
            {
                "track": t,
                "backend": b,
                "median_lap": med(g, "lap_seconds"),
                "median_evaluations": med(g, "evaluated"),
                "gain_pct": 100 * (1 - med(g, "lap_seconds") / center),
                "median_search_ms": med(g, "search_ms"),
                "median_delivered_ms": med(g, "delivered_ms"),
                "median_repair_ms": med(g, "repair_ms"),
                "min_scale": min(float(r["scale"]) for r in g),
            }
        )
    for group, pops in [("population", [1024, 8192, 32768]), ("budget", [8192])]:
        for p in pops:
            a = {
                r["seed"]: r
                for r in select(
                    repaired, group=group, track=t, population=p, backend="omp", warm=0
                )
            }
            b = select(
                repaired,
                group=group,
                track=t,
                population=p,
                backend="cuda-resident",
                warm=0,
            )
            delta = [
                float(r["lap_seconds"]) - float(a[r["seed"]]["lap_seconds"]) for r in b
            ]
            ratios = [
                float(r["evaluated"]) / float(a[r["seed"]]["evaluated"]) for r in b
            ]
            quality_pairs.append(
                {
                    "group": group,
                    "track": t,
                    "population": p,
                    "gpu_minus_omp_lap_seconds": float(np.median(delta)),
                    "delta_ci95": ci(delta),
                    "evaluations_ratio": float(np.median(ratios)),
                    "evaluations_ratio_ci95": ci(ratios),
                }
            )
fig, ax = plt.subplots(figsize=(3.35, 1.9), layout="constrained")
track = "handling_track"
center = float(select(oldcenters, track=track, samples=4096)[0]["lap_seconds"])
grid = np.linspace(0, 2050, 120)
for b, color, label in [
    ("omp", "#a57939", "OpenMP-24"),
    ("cuda-resident", "#167a9b", "GPU resident"),
]:
    curves = []
    for r in select(rows, group="budget", track=track, backend=b):
        h = np.atleast_1d(
            np.genfromtxt(
                DATA / "search" / (Path(r["output_prefix"]).name + ".history.csv"),
                delimiter=",",
                names=True,
            )
        )
        idx = np.searchsorted(h["elapsed_ms"], grid, side="right") - 1
        curves.append(
            np.where(idx >= 0, h["best_fitness"][np.maximum(idx, 0)], center) / center
        )
    ax.plot(grid / 1000, np.median(curves, axis=0), label=label, color=color)
    ax.fill_between(
        grid / 1000, *np.percentile(curves, [25, 75], axis=0), color=color, alpha=0.12
    )
ax.axvline(2, color="gray", ls="--", lw=0.8)
ax.set(xlabel="Cold search time (s)", ylabel="Fitness / centerline")
ax.legend(fontsize=7)
ax.grid(alpha=0.2)
save(fig, "gpu_quality_time")

fig, ax = plt.subplots(figsize=(3.35, 1.25))
ax.axis("off")
ax.set(xlim=(0, 10), ylim=(0, 3))
for y, label, left, right in [
    (2.1, "Hybrid", "CPU evolution", "GPU fitness"),
    (0.75, "Resident", "GPU fitness", "GPU best + breeding"),
]:
    ax.text(0, y, label, fontsize=6.5, va="center")
    for x, text in [(3, left), (8, right)]:
        ax.text(
            x,
            y,
            text,
            fontsize=6.5,
            ha="center",
            va="center",
            bbox=dict(boxstyle="round,pad=.4", fc="#edf4f8", ec="#167a9b"),
        )
    ax.annotate("", xy=(5.9, y), xytext=(4.55, y), arrowprops=dict(arrowstyle="<->"))
ax.text(
    5,
    0,
    "Resident: one initial upload; scalar progress per generation",
    ha="center",
    fontsize=6,
)
save(fig, "gpu_architecture")

replication = []
for t in TRACKS:
    for p in [8192, 32768]:
        for w in [0, 1]:
            a = [
                r
                for r in select(
                    rows,
                    group="population",
                    track=t,
                    population=p,
                    warm=w,
                    backend="cuda-resident",
                )
                if r["seed"] in ["17", "42", "91"]
            ]
            b = select(
                rows,
                group="gpu-replication",
                track=t,
                population=p,
                warm=w,
                backend="cuda-resident",
            )
            ref = {
                r["seed"]: float(r["ga_wall_ms"])
                for r in select(
                    rows,
                    group="population",
                    track=t,
                    population=p,
                    warm=w,
                    backend="omp",
                )
            }
            replication.append(
                {
                    "track": t,
                    "population": p,
                    "warm": w,
                    "paired_seeds": 3,
                    "gpu0_ms": med(a, "ga_wall_ms"),
                    "gpu1_ms": med(b, "ga_wall_ms"),
                    "gpu1_speedup_over_omp": float(
                        np.median([ref[r["seed"]] / float(r["ga_wall_ms"]) for r in b])
                    ),
                }
            )
residency_gain = []
for t in TRACKS:
    for p in [1024, 8192, 32768]:
        for w in [0, 1]:
            ref = {
                r["seed"]: float(r["ga_wall_ms"])
                for r in select(
                    rows,
                    group="population",
                    track=t,
                    population=p,
                    warm=w,
                    backend="cuda",
                )
            }
            target = select(
                rows,
                group="population",
                track=t,
                population=p,
                warm=w,
                backend="cuda-resident",
            )
            ratios = [ref[r["seed"]] / float(r["ga_wall_ms"]) for r in target]
            residency_gain.append(
                {
                    "track": t,
                    "population": p,
                    "warm": w,
                    "median_ratio": float(np.median(ratios)),
                    "ci95": ci(ratios),
                }
            )
serial = []
for t in TRACKS:
    for w in [0, 1]:
        ref = {
            r["seed"]: float(r["ga_wall_ms"])
            for r in select(rows, group="serial-reference", track=t, warm=w)
        }
        gpu = [
            r
            for r in select(
                rows,
                group="population",
                track=t,
                population=1024,
                warm=w,
                backend="cuda-resident",
            )
            if r["seed"] in ref
        ]
        serial.append(
            {
                "track": t,
                "warm": w,
                "resident_speedup_over_serial": float(
                    np.median([ref[r["seed"]] / float(r["ga_wall_ms"]) for r in gpu])
                ),
            }
        )
batch = []
for t in TRACKS:
    for p in [1024, 8192, 32768, 65536]:
        for n in [256, 1024]:
            a = med(
                select(bench, track=t, population=p, samples=n, backend="omp"),
                "median_total_ms",
            )
            b = med(
                select(bench, track=t, population=p, samples=n, backend="cuda"),
                "median_total_ms",
            )
            batch.append(
                {
                    "track": t,
                    "population": p,
                    "samples": n,
                    "omp_ms": a,
                    "gpu_ms": b,
                    "speedup": a / b,
                }
            )
summary = {
    "search_count": len(rows),
    "benchmark_count": len(bench),
    "speedups": speedups,
    "length": length,
    "quality": quality,
    "quality_pairs": quality_pairs,
    "replication": replication,
    "serial": serial,
    "batch": batch,
    "residency_gain": residency_gain,
}
(DATA / "analysis.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
