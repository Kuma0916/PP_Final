#!/usr/bin/env python3
"""Compatibility CLI; organized implementation is under evaluation/current/."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.current.pipeline import run

run(
    smooth="--legacy" not in sys.argv,
    numbers=[2, 3] if "--layout-only" in sys.argv else None,
)
