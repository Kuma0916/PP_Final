"""Reconstruct lower-median controls and the fixed local illustration window."""

import numpy as np
from evaluation.common.context import TRACKS, select, command
from .models import RouteComparison


def load_path(prefix):
    return np.genfromtxt(str(prefix) + ".path.csv", delimiter=",", names=True)


def geometry(path):
    xy = np.column_stack([path["path_x"], path["path_y"]])
    delta = np.roll(xy, -1, axis=0) - xy
    ds = np.linalg.norm(delta, axis=1)
    v = path["speed"]
    dt = 2 * ds / (v + np.roll(v, -1))
    a = xy - np.roll(xy, 1, axis=0)
    b = np.roll(xy, -1, axis=0) - xy
    curvature = (
        2
        * np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
        / np.maximum(
            np.linalg.norm(a, axis=1)
            * np.linalg.norm(b, axis=1)
            * np.linalg.norm(a + b, axis=1),
            1e-12,
        )
    )
    center = np.column_stack([path["center_x"], path["center_y"]])
    left = np.column_stack([path["left_x"], path["left_y"]]) - center
    right = np.column_stack([path["right_x"], path["right_y"]]) - center
    wl = np.linalg.norm(left, axis=1)
    wr = np.linalg.norm(right, axis=1)
    offset = np.sum((xy - center) * left / wl[:, None], axis=1)
    return dict(
        xy=xy,
        ds=ds,
        dt=dt,
        length=float(ds.sum()),
        lap=float(dt.sum()),
        curvature=curvature,
        offset=offset,
        min_clearance=float(np.minimum(wl - offset, wr + offset).min()),
    )


def build_routes(study):
    DATA = study.directory
    SMOOTH = study.smooth
    MODEL_FLAGS = study.model_flags
    search_repaired = study.search_repairs
    paths = DATA / "paths"
    paths.mkdir(exist_ok=True)
    routes = []
    loaded = {}
    for t in TRACKS:
        group = sorted(
            select(search_repaired, group="operators", track=t, controls=32, mode="ga"),
            key=lambda r: (float(r["lap_seconds"]), int(r["seed"])),
        )
        representative = group[4]
        prefix = paths / t
        center_result = command(
            ["./build/racing_ga"]
            + MODEL_FLAGS
            + [
                "--track",
                f"data/tracks/{t}.csv",
                "--validate-controls",
                "centerline",
                "--samples",
                "16384",
                "--passes",
                "64",
                "--output-prefix",
                str(prefix) + "_center",
            ]
        )
        result = command(
            ["./build/racing_ga"]
            + MODEL_FLAGS
            + [
                "--track",
                f"data/tracks/{t}.csv",
                "--validate-controls",
                str(
                    DATA
                    / ("delivered32768" if SMOOTH else "repaired")
                    / (representative["name"] + ".controls.csv")
                ),
                "--samples",
                "16384",
                "--passes",
                "64",
                "--output-prefix",
                str(prefix) + "_ga",
            ]
        )
        c = load_path(str(prefix) + "_center")
        g = load_path(str(prefix) + "_ga")
        gc = geometry(c)
        gg = geometry(g)
        assert abs(gc["lap"] - float(center_result["lap_seconds"])) < 1e-4
        assert abs(gg["lap"] - float(result["lap_seconds"])) < 1e-4
        routes.append(
            dict(
                track=t,
                seed=int(representative["seed"]),
                name=representative["name"],
                selection_rank=5,
                center_lap=gc["lap"],
                ga_lap=gg["lap"],
                gain_pct=100 * (1 - gg["lap"] / gc["lap"]),
                center_length=gc["length"],
                ga_length=gg["length"],
                length_change_pct=100 * (gg["length"] / gc["length"] - 1),
                mean_speed_change_pct=100
                * ((gg["length"] / gg["lap"]) / (gc["length"] / gc["lap"]) - 1),
                min_clearance=gg["min_clearance"],
                max_offset=float(np.max(np.abs(gg["offset"]))),
                center_curvature95=float(np.percentile(gc["curvature"], 95)),
                ga_curvature95=float(np.percentile(gg["curvature"], 95)),
                local_time_loss_fraction=float(np.mean(gg["dt"] > gc["dt"])),
            )
        )
        loaded[t] = (c, g, gc, gg)

    t = "handling_track"
    c, g, gc, gg = loaded[t]
    station = np.r_[0, np.cumsum(gc["ds"])]
    gain = np.r_[0, np.cumsum(gc["dt"] - gg["dt"])]
    w = max(1, int(round(80 / gc["length"] * len(c))))
    start = int(np.argmax(gain[w:] - gain[:-w]))
    end = start + w
    window = dict(
        track=t,
        start_m=float(station[start]),
        end_m=float(station[end]),
        time_gain_seconds=float(gain[end] - gain[start]),
    )
    return RouteComparison(routes, c, g, gc, gg, station, gain, start, end, window)
