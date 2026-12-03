"""Hold archived controls fixed and re-evaluate three reference models."""

import csv, json
from evaluation.common.context import ROOT, command


def build_probes(directory):
    DATA = directory
    old = json.loads((ROOT / "results/extension_20261129/analysis.json").read_text())
    fixed = next(r for r in old["routes"] if r["track"] == "handling_track")
    control = (
        ROOT / "results/extension_20261129/repaired" / (fixed["name"] + ".controls.csv")
    )
    probes = []
    for label, flags in [
        ("Original C1", []),
        ("Raw-knot C2", ["--smooth-track", "--reference-spacing", "0"]),
        ("Fixed 5 m C2", ["--smooth-track"]),
    ]:
        for n in [1024, 4096, 8192, 16384, 32768]:
            for kind, path in [
                ("center", "centerline"),
                ("fixed-controls", str(control)),
            ]:
                v = command(
                    ["./build/racing_ga"]
                    + flags
                    + [
                        "--track",
                        "data/tracks/handling_track.csv",
                        "--validate-controls",
                        path,
                        "--samples",
                        str(n),
                        "--passes",
                        "64",
                    ]
                )
                probes.append(dict(model=label, kind=kind, **v))
    with (DATA / "geometry_probe.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(dict.fromkeys(k for r in probes for k in r))
        )
        w.writeheader()
        w.writerows(probes)
    return probes
