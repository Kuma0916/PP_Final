"""Read recorded runs; perform the shared 32k CPU delivery if uncached."""

import csv, json
from evaluation.common.context import ROOT, read_csv, command
from .models import StudyRecords


def load_records(smooth=True):
    SMOOTH = smooth
    DATA = ROOT / (
        "results/smooth_20261129" if SMOOTH else "results/extension_20261129"
    )
    FIG = ROOT / "paper/figures" if SMOOTH else DATA / "figures"
    SEARCH_N = 8192 if SMOOTH else 4096
    MODEL_FLAGS = ["--smooth-track"] if SMOOTH else []
    final_checks = []

    def read(name):
        return read_csv(DATA, name)

    assert (DATA / "COMPLETE").exists()
    rows = read("searches.csv")
    repaired = read("repaired.csv")
    centers = read("centerlines.csv")
    search_repaired = list(repaired)
    if SMOOTH:
        # Common final delivery grid for every method, independent of search grid.
        # Preserve the original 8k repairs and all unfiltered grid checks.
        delivered = []
        final_checks = []
        for r in search_repaired:
            target = DATA / "delivered32768" / r["name"]
            cache = target.with_suffix(".json")
            if cache.exists():
                saved = json.loads(cache.read_text())
                v = saved["repair"]
                checked = saved["validation"]
            else:
                v = command(
                    [
                        "./build/repair",
                        f'data/tracks/{r["track"]}.csv',
                        str(DATA / "search" / (r["name"] + ".controls.csv")),
                        str(target),
                        "--smooth-track",
                        "--samples",
                        "32768",
                    ]
                )
                checked = command(
                    [
                        "./build/racing_ga",
                        "--smooth-track",
                        "--track",
                        f'data/tracks/{r["track"]}.csv',
                        "--controls",
                        r["controls"],
                        "--validate-controls",
                        str(target) + ".controls.csv",
                        "--samples",
                        "32768",
                        "--passes",
                        "64",
                    ]
                )
                cache.write_text(
                    json.dumps(dict(repair=v, validation=checked), indent=2)
                )
            assert abs(float(v["lap_seconds"]) - float(checked["lap_seconds"])) < 1e-4
            row = dict(r)
            row.update(v, delivery_grid=32768)
            delivered.append(row)
            checked.update(name=r["name"])
            final_checks.append(checked)
        repaired = delivered
        with (DATA / "delivered32768.csv").open("w", newline="") as f:
            w = csv.DictWriter(
                f, fieldnames=list(dict.fromkeys(k for r in repaired for k in r))
            )
            w.writeheader()
            w.writerows(repaired)
        (DATA / "final_delivery_validation.json").write_text(
            json.dumps(final_checks, indent=2)
        )
    all_high = json.loads((DATA / "resolution_validation.json").read_text())
    high = {r["name"]: r for r in all_high if int(r["samples"]) == 16384}
    assert len(rows) == len(repaired) == (216 if SMOOTH else 396) and len(high) == 216
    traffic_rows = list(
        csv.DictReader((ROOT / "results/extension_20261129/searches.csv").open())
    )
    return StudyRecords(
        SMOOTH,
        DATA,
        FIG,
        SEARCH_N,
        MODEL_FLAGS,
        rows,
        search_repaired,
        repaired,
        centers,
        all_high,
        high,
        final_checks,
        traffic_rows,
    )
