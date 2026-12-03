"""Compatibility import; shared implementation lives in evaluation/common/."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.common.plot_audit import *
