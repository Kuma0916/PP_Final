"""Generate one report figure, the current set, or all retained study plots."""

import argparse
from pathlib import Path
import subprocess
import sys
from evaluation.registry import FIGURES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--figure",
        type=int,
        choices=range(1, 8),
        help="regenerate only this current-report figure",
    )
    modes.add_argument(
        "--all",
        action="store_true",
        help="all 30 retained figures, current report last",
    )
    modes.add_argument(
        "--legacy",
        action="store_true",
        help="the five legacy extension figures and tables",
    )
    modes.add_argument(
        "--list",
        action="store_true",
        help="show figure number, renderer and input dependency",
    )
    args = parser.parse_args()
    if args.list:
        for figure in FIGURES:
            print(
                f"{figure.number}: {figure.stem}\n   evaluation/current/figures/{figure.module}.py\n   {figure.inputs}"
            )
        return
    if args.all:
        root = Path(__file__).resolve().parents[1]
        for module in ["proposal", "fitness_offload", "gpu_residency"]:
            subprocess.run(
                [sys.executable, "-m", "evaluation.historical." + module],
                cwd=root,
                check=True,
            )
        subprocess.run(
            [sys.executable, "-m", "evaluation.run", "--legacy"], cwd=root, check=True
        )
    from evaluation.current.pipeline import run

    run(smooth=not args.legacy, numbers=[args.figure] if args.figure else None)


if __name__ == "__main__":
    main()
