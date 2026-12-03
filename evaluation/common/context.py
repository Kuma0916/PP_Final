"""Paths, recorded CSV access, deterministic statistics, and CPU model calls."""

from pathlib import Path
import csv, json, subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TRACKS = ["berlin_2018", "handling_track", "modena_2019"]
LABELS = ["Berlin", "Handling", "Modena"]


def read_csv(directory, name):
    return list(csv.DictReader((directory / name).open()))


def select(rows, **kw):
    return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in kw.items())]


def median(rows, key):
    return float(np.median([float(r[key]) for r in rows]))


def interval(a):
    a = np.array(a)
    rng = np.random.default_rng(29112026)
    return np.percentile(
        np.median(rng.choice(a, (10000, len(a))), axis=1), [2.5, 97.5]
    ).tolist()


def fields(s):
    return dict(x.split("=", 1) for x in s.strip().split() if "=" in x)


def command(cmd):
    p = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(" ".join(cmd) + "\n" + p.stdout + p.stderr)
    return fields(p.stdout)
