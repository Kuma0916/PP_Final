"""One registry connecting report figure numbers to renderer modules and data."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FigureSpec:
    number: int
    stem: str
    module: str
    inputs: str


FIGURES = (
    FigureSpec(
        1,
        "geometry_resolution",
        "geometry_resolution",
        "fixed archived controls + CPU geometry probes",
    ),
    FigureSpec(
        2,
        "resident_pipeline",
        "resident_pipeline",
        "GPU algorithm architecture; no measurements",
    ),
    FigureSpec(
        3,
        "smooth_performance",
        "gpu_speedup",
        "paired dense-performance searches.csv records",
    ),
    FigureSpec(
        4,
        "extension_traffic",
        "transfer_overhead",
        "legacy matched traffic-intervention records",
    ),
    FigureSpec(
        5,
        "extension_operators",
        "operator_ablation",
        "operator trials + common 32k deliveries",
    ),
    FigureSpec(
        6,
        "extension_racing_line",
        "racing_line",
        "lower-median saved controls + reconstructed paths",
    ),
    FigureSpec(
        7,
        "extension_speed_gain",
        "speed_profile",
        "same reconstructed paths as Figure 6",
    ),
)
