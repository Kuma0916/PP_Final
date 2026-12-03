# Reproduce the final project

For the current GPU-resident final version, read `REPRODUCE_GPU.md` first.
This document describes the retained November 28 study.

For new measurements, use `prepare_experiment.py --study final` as documented
in [`EXPERIMENT_GENERATION.md`](EXPERIMENT_GENERATION.md). It installs the
verified measured source snapshot in a new workspace. Running historical
commands directly against the current corrected-model sources does not
reconstruct that historical source revision.

Run commands from the project root. The retained November final study is
`results/final_20261128/`; October results are historical proposal evidence.

## Build and quick validation

Requirements: Linux, C++17/GCC with OpenMP, CUDA 12.8+ for `sm_120`, and an
appropriate NVIDIA GPU/driver. The measured system uses GCC 13.3 / CUDA 13.1.

```bash
make cpu cuda repair
make test test-cuda
python3 tests/final_checks.py
```

On another machine override `CXX`, `NVCC`, or `NVCCFLAGS` as appropriate.
Tests need the included `data/tracks/*.csv`, so keep the working directory at
the root. Python experiment scripts use the standard library; analysis requires
NumPy, Matplotlib, and SciPy. No PyTorch, GA package, or TUM solver is required.
Exact analysis versions are in `requirements-analysis.txt`.

## Run one dense-objective search

```bash
CUDA_VISIBLE_DEVICES=0 ./build/racing_ga_cuda --track data/tracks/handling_track.csv --backend cuda-soa --adaptive --population 1024 --samples 4096 --generations 80 --seed 42 --output-prefix results/demo/handling
./build/repair data/tracks/handling_track.csv results/demo/handling.controls.csv results/demo/handling.repaired save-path
```

`--backend cpu`, `omp`, `cuda`, or `cuda-soa` selects the evaluator. `cuda` is
candidate-major scratch; `cuda-soa` is sample-major scratch. CPU evolution is
common. For OpenMP, set `OMP_NUM_THREADS=24 OMP_PROC_BIND=close OMP_PLACES=cores`.
`--adaptive` stops unchanged speed sweeps; omitting it executes all 16 pairs.

## Reproduce all measurements

The public CSVs and their original license are already included. The optional
`python3 scripts/fetch_tracks.py` retrieves exactly the pinned upstream commit.
Verify hashes in `data/tracks/manifest.json` before interpreting results.

```bash
python3 scripts/run_final_study.py
python3 scripts/postprocess_final.py
python3 scripts/run_resolution_study.py
python3 scripts/analyze_final.py
python3 tests/verify_delivery.py
```

The runner is resumable: existing per-case JSONs are reused. To obtain new
measurements on a different machine or modified code, first move the existing
`results/final_20261128/` to a named archival directory outside that path.
Do not mix cached measurements from different source revisions or hardware.
Preserve the old results rather than silently overwriting them. Run metadata
records hashes and device information. The main suite is 558 configurations
with seven raw repeats each and 270 searches; the resolution study adds 60.

Optional profiling (requires GPU performance-counter permission):

```bash
python3 scripts/profile_final.py
```

Profiling runs are separate from benchmark timing. `docs/VALIDATION_FINAL.md`
contains the sanitizer commands and verified results.

With both GPU indices 0 and 1 available, `python3 scripts/compare_gpus.py`
repeats selected cases independently on each card (144 configurations, 1,008
raw timings). It is a single-GPU replication, not a distributed optimizer.
The archived cross-card results must be present before regenerating all final
figures/statistics with `analyze_final.py`.

## Documents and release

With system latexmk / pdfLaTeX (the slides and release targets also require
the presentation sources retained locally on the original server):

```bash
make report slides
make release
```

The current Makefile uses system `latexmk` / pdfLaTeX for document builds.
Run `make report slides` after installing the TeX packages listed in README.md.

The source ZIP includes raw repetitions, full search histories, dense validation,
repair, profiles, public-data provenance, and both documents. It excludes local
compiler environments, Git metadata, caches, and compiled executables.
