"""Pure paired statistics, separated by the data required for each figure."""

import numpy as np
from evaluation.common.context import TRACKS, select, median, interval
from .models import StudyMetrics


def transfer_statistics(traffic_rows):
    """Figure 4: legacy traffic CSV -> matched intervention ratios and intervals."""
    traffic = []
    for p in [8192, 32768]:
        for n in [256, 1024]:
            for mode in ["readback", "roundtrip"]:
                groups = []
                baseline = []
                target = []
                for track in TRACKS:
                    a = select(
                        traffic_rows,
                        group="traffic",
                        population=p,
                        samples=n,
                        mode="resident",
                        track=track,
                    )
                    b = select(
                        traffic_rows,
                        group="traffic",
                        population=p,
                        samples=n,
                        mode=mode,
                        track=track,
                    )
                    ref = {r["seed"]: float(r["loop_ms"]) for r in a}
                    groups.append(
                        np.array([float(r["loop_ms"]) / ref[r["seed"]] for r in b])
                    )
                    baseline += a
                    target += b
                assert all(len(a) == 5 for a in groups)
                rng = np.random.default_rng(29112026)
                boot = np.exp(
                    np.mean(
                        [
                            np.log(np.median(rng.choice(a, (10000, 5)), axis=1))
                            for a in groups
                        ],
                        axis=0,
                    )
                )
                ratio = float(np.exp(np.mean([np.log(np.median(a)) for a in groups])))
                traffic.append(
                    dict(
                        population=p,
                        samples=n,
                        mode=mode,
                        ratio=ratio,
                        ci95=np.percentile(boot, [2.5, 97.5]).tolist(),
                        resident_ms=median(baseline, "loop_ms"),
                        intervention_ms=median(target, "loop_ms"),
                        extra_copy_ms=median(target, "extra_copy_ms"),
                    )
                )
    return traffic


def operator_statistics(study):
    """Figure 5 / encoding table: common-grid deliveries and centerline scores."""
    SMOOTH = study.smooth
    DATA = study.directory
    SEARCH_N = study.search_samples
    repaired = study.delivered
    centers = study.centerlines
    high = study.checks_16k
    search_repaired = study.search_repairs
    methods = []
    differences = []
    encoding = []
    for t in TRACKS:
        center = float(
            select(centers, track=t, samples=32768 if SMOOTH else SEARCH_N)[0][
                "lap_seconds"
            ]
        )
        center_high = float(select(centers, track=t, samples=16384)[0]["lap_seconds"])
        ga = {
            r["seed"]: float(r["lap_seconds"])
            for r in select(
                repaired, group="operators", track=t, controls=32, mode="ga"
            )
        }
        for mode in ["ga", "mutation", "crossover", "random"]:
            g = select(repaired, group="operators", track=t, controls=32, mode=mode)
            gains = [100 * (1 - float(r["lap_seconds"]) / center) for r in g]
            methods.append(
                dict(
                    track=t,
                    mode=mode,
                    lap=median(g, "lap_seconds"),
                    gain=float(np.median(gains)),
                    ci95=interval(gains),
                    min_scale=min(float(r["scale"]) for r in g),
                )
            )
            if mode != "ga":
                delta = [float(r["lap_seconds"]) - ga[r["seed"]] for r in g]
                differences.append(
                    dict(
                        track=t,
                        mode=mode,
                        minus_ga_seconds=float(np.median(delta)),
                        ci95=interval(delta),
                    )
                )
        for k in [16, 32, 64]:
            g = select(repaired, group="operators", track=t, controls=k, mode="ga")
            gains = [100 * (1 - float(r["lap_seconds"]) / center) for r in g]
            highg = [
                100 * (1 - float(high[r["name"]]["lap_seconds"]) / center_high)
                for r in g
            ]
            original = {r["name"]: r for r in search_repaired}
            drift = [
                float(high[r["name"]]["lap_seconds"])
                - float(original[r["name"]]["lap_seconds"])
                for r in g
            ]
            encoding.append(
                dict(
                    track=t,
                    controls=k,
                    gain=float(np.median(gains)),
                    gain_ci95=interval(gains),
                    gain_16384=float(np.median(highg)),
                    median_grid_drift_seconds=float(np.median(drift)),
                    feasible_16384=sum(high[r["name"]]["returncode"] == 0 for r in g),
                    count=len(g),
                )
            )
    return methods, differences, encoding


def dense_statistics(rows):
    """Figure 3: pair OpenMP/GPU wall times by track, population and seed."""
    dense = []
    for t in TRACKS:
        for p in [8192, 32768]:
            a = select(
                rows, group="dense-performance", track=t, population=p, mode="omp"
            )
            b = select(
                rows,
                group="dense-performance",
                track=t,
                population=p,
                mode="cuda-resident",
            )
            ref = {r["seed"]: float(r["ga_wall_ms"]) for r in a}
            ratios = [ref[r["seed"]] / float(r["ga_wall_ms"]) for r in b]
            dense.append(
                dict(
                    track=t,
                    population=p,
                    omp_ms=median(a, "ga_wall_ms"),
                    gpu_ms=median(b, "ga_wall_ms"),
                    speedup=float(np.median(ratios)),
                    ci95=interval(ratios),
                )
            )
    return dense


def compute_metrics(study):
    methods, differences, encoding = operator_statistics(study)
    return StudyMetrics(
        transfer_statistics(study.traffic_searches),
        methods,
        differences,
        encoding,
        dense_statistics(study.searches),
    )
