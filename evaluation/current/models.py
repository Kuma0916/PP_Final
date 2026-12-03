"""Explicit containers connecting raw study records, statistics, and plots.

CSV rows retain the recorded string fields; derived values are floats/arrays.
Field schemas and shapes are documented in evaluation/README.md.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import numpy as np


@dataclass
class StudyRecords:
    smooth: bool
    directory: Path
    figure_directory: Path
    search_samples: int
    model_flags: list[str]
    searches: list[dict]
    search_repairs: list[dict]
    delivered: list[dict]
    centerlines: list[dict]
    grid_checks: list[dict]
    checks_16k: dict[str, dict]
    final_checks: list[dict]
    traffic_searches: list[dict]


@dataclass
class StudyMetrics:
    traffic: list[dict]
    methods: list[dict]
    differences: list[dict]
    encoding: list[dict]
    dense: list[dict]


@dataclass
class RouteComparison:
    routes: list[dict]
    centerline: np.ndarray
    optimized: np.ndarray
    center_geometry: dict[str, Any]
    optimized_geometry: dict[str, Any]
    station: np.ndarray
    gain: np.ndarray
    start: int
    end: int
    window: dict
