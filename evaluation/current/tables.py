"""Assemble analysis summaries and the four current/legacy LaTeX table rows."""

import csv, json
import numpy as np
from evaluation.common.context import ROOT, TRACKS, LABELS, select, median


def write_outputs(study, metrics, case):
    DATA = study.directory
    SMOOTH = study.smooth
    rows = study.searches
    repaired = study.delivered
    centers = study.centerlines
    all_high = study.grid_checks
    high = study.checks_16k
    final_checks = study.final_checks
    traffic = metrics.traffic
    methods = metrics.methods
    differences = metrics.differences
    encoding = metrics.encoding
    dense = metrics.dense
    routes = case.routes
    window = case.window
    summary = dict(
        searches=len(rows),
        traffic=traffic,
        methods=methods,
        method_differences=differences,
        encoding=encoding,
        dense_performance=dense,
        routes=routes,
        illustration_window=window,
        higher_resolution_feasible=sum(r["returncode"] == 0 for r in high.values()),
        higher_resolution_count=len(high),
        grid32768_feasible=sum(
            r["returncode"] == 0 for r in all_high if int(r["samples"]) == 32768
        ),
        grid32768_count=sum(int(r["samples"]) == 32768 for r in all_high),
        model="fixed-5m-C2" if SMOOTH else "legacy-C1",
    )
    if SMOOTH:
        replication = list(csv.DictReader((DATA / "gpu1_replication.csv").open()))
        assert len(replication) == 18
        rep_summary = []
        for t in TRACKS:
            for p in [8192, 32768]:
                ref = {
                    r["seed"]: float(r["ga_wall_ms"])
                    for r in select(
                        rows,
                        group="dense-performance",
                        track=t,
                        population=p,
                        mode="omp",
                    )
                }
                g = select(replication, track=t, population=p)
                rep_summary.append(
                    dict(
                        track=t,
                        population=p,
                        gpu1_ms=median(g, "ga_wall_ms"),
                        speedup=float(
                            np.median(
                                [ref[r["seed"]] / float(r["ga_wall_ms"]) for r in g]
                            )
                        ),
                    )
                )
        resolution = list(csv.DictReader((DATA / "objective_resolution.csv").open()))
        assert len(resolution) == 27
        resolution_summary = []
        for t in TRACKS:
            center = float(select(centers, track=t, samples=32768)[0]["lap_seconds"])
            for n in [2048, 4096, 8192]:
                g = select(resolution, track=t, search_samples=n)
                resolution_summary.append(
                    dict(
                        track=t,
                        search_samples=n,
                        lap=median(g, "lap_seconds"),
                        gain=100 * (1 - median(g, "lap_seconds") / center),
                        cold_ms=median(g, "ga_wall_ms"),
                        min_scale=min(float(r["scale"]) for r in g),
                    )
                )
        summary.update(
            replication=rep_summary,
            objective_resolution=resolution_summary,
            final_delivery_count=len(final_checks),
            final_scaled=sum(float(r["scale"]) < 1 for r in repaired),
        )
        if (DATA / "controls_followup.csv").exists():
            follow = list(csv.DictReader((DATA / "controls_followup.csv").open()))
            center = float(
                select(centers, track="handling_track", samples=32768)[0]["lap_seconds"]
            )
            before = [
                r
                for r in select(
                    repaired,
                    group="operators",
                    track="handling_track",
                    controls=64,
                    mode="ga",
                )
                if r["seed"] in ["17", "42", "91"]
            ]
            summary["controls_followup"] = dict(
                seeds=3,
                history_prefixes_exact=True,
                generations=320,
                before_lap=median(before, "lap_seconds"),
                after_lap=median(follow, "lap_seconds"),
                before_gain=100 * (1 - median(before, "lap_seconds") / center),
                after_gain=100 * (1 - median(follow, "lap_seconds") / center),
            )
    (DATA / "analysis.json").write_text(json.dumps(summary, indent=2))
    tables = []
    if SMOOTH:
        for name, pop in [("SmoothSpeedupRange", 32768), ("SmoothSmallRange", 8192)]:
            a = [r["speedup"] for r in dense if r["population"] == pop]
            tables.append(
                "\\newcommand{\\" + name + "}{" + f"{min(a):.2f}--{max(a):.2f}" + "}\n"
            )

    def tex_rows(name, lines):
        tables.append("\\newcommand{\\" + name + "}{%\n" + "\n".join(lines) + "\n}\n")

    tex_rows(
        "DenseExtensionRows",
        [
            label
            + " & "
            + " & ".join(
                f"{r['speedup']:.2f} [{r['ci95'][0]:.2f}, {r['ci95'][1]:.2f}]"
                for r in [
                    select(dense, track=t, population=p)[0] for p in [8192, 32768]
                ]
            )
            + r"\\"
            for t, label in zip(TRACKS, LABELS)
        ],
    )
    tex_rows(
        "EncodingRows",
        [
            label
            + " & "
            + " & ".join(
                f"{select(encoding,track=t,controls=k)[0]['gain']:.2f}"
                for k in [16, 32, 64]
            )
            + r"\\"
            for t, label in zip(TRACKS, LABELS)
        ],
    )
    tex_rows(
        "RouteRows",
        [
            f"{label} & {r['center_lap']:.3f} & {r['ga_lap']:.3f} & {r['length_change_pct']:+.2f} & {r['min_clearance']:.2f}"
            + r"\\"
            for label, r in zip(LABELS, routes)
        ],
    )
    if SMOOTH:
        tex_rows(
            "ResolutionRows",
            [
                label
                + " & "
                + " & ".join(
                    f"{select(resolution_summary,track=t,search_samples=n)[0]['gain']:.2f}"
                    for n in [2048, 4096, 8192]
                )
                + r"\\"
                for t, label in zip(TRACKS, LABELS)
            ],
        )
    (
        ROOT / "paper/extension_measurements.tex"
        if SMOOTH
        else DATA / "legacy_measurements.tex"
    ).write_text(
        "% Generated by scripts/analyze_extension.py; do not edit values by hand.\n"
        + "".join(tables)
    )
    return summary
