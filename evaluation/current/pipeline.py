"""Explicit data -> metrics/path reconstruction -> rendering -> table pipeline."""

import importlib
from evaluation.registry import FIGURES
from evaluation.common.context import ROOT, read_csv
from evaluation.common.plotting import FigureOutput, configure_style
from .data import load_records
from .statistics import (
    compute_metrics,
    dense_statistics,
    transfer_statistics,
    operator_statistics,
)
from .geometry_probe import build_probes
from .routes import build_routes
from .tables import write_outputs


def render_module(name):
    return importlib.import_module("evaluation.current.figures." + name).render


def run(*, smooth=True, numbers=None):
    configure_style()
    available = {1, 2, 3, 4, 5, 6, 7} if smooth else {2, 4, 5, 6, 7}
    chosen = available if numbers is None else set(numbers)
    if not chosen <= available:
        raise ValueError("Geometry/speedup figures 1 and 3 require the corrected model")
    output = FigureOutput(
        ROOT / "paper/figures"
        if smooth
        else ROOT / "results/extension_20261129/figures"
    )
    # Load only the dependencies of requested renderers. Full analysis retains
    # the shared delivery/summary pipeline; a timing-only figure needs one CSV.
    study = None
    metrics = None
    case = None
    values = {}
    if numbers is None:
        study = load_records(smooth)
        metrics = compute_metrics(study)
        case = build_routes(study)
        values = {
            3: metrics.dense,
            4: metrics.traffic,
            5: metrics.methods,
            6: case,
            7: case,
        }
    else:
        if chosen & {5, 6, 7}:
            study = load_records(smooth)
        if 3 in chosen:
            values[3] = dense_statistics(
                read_csv(ROOT / "results/smooth_20261129", "searches.csv")
            )
        if 4 in chosen:
            values[4] = transfer_statistics(
                read_csv(ROOT / "results/extension_20261129", "searches.csv")
            )
        if 5 in chosen:
            values[5] = operator_statistics(study)[0]
        if chosen & {6, 7}:
            case = build_routes(study)
            values[6] = values[7] = case
    if 1 in chosen:
        values[1] = build_probes(ROOT / "results/smooth_20261129")
    for spec in FIGURES:
        if spec.number not in chosen:
            continue
        render = render_module(spec.module)
        if spec.number == 2:
            render(output)
        else:
            render(values[spec.number], output)
        print(f"Figure {spec.number}: {output.directory/spec.stem}.pdf", flush=True)
    if numbers is None:
        write_outputs(study, metrics, case)
        print(f'Analysis: {study.directory/"analysis.json"}', flush=True)
