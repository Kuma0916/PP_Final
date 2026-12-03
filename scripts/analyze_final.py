#!/usr/bin/env python3
"""Compatibility entry point; implementation: evaluation.historical.fitness_offload."""

from pathlib import Path
import runpy, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
runpy.run_module("evaluation.historical.fitness_offload", run_name="__main__")
