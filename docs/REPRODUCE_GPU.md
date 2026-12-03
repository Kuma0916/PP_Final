# Reproduce the expanded GPU final version

Run from `~/PP_Final`. Public-track results in the current paper use
`--smooth-track`: a periodic C2 reference at fixed 5 m knots, with a
smooth offset scale and unchanged raw asymmetric width limits. Omitting the
flag reproduces the original reference, retained for historical diagnostics.

## Build and verify

```bash
make cpu cuda repair experiments
make test test-cuda test-resident test-smooth
```

The measured system is GCC 13.3 / CUDA 13.1, Threadripper 9960X, RTX 5090 and
5070 Ti. Override CXX/NVCC/NVCCFLAGS for another machine. CUDA 12.8+ is needed
for the measured sm_120 target. No external GA, trajectory optimizer, or
parallel-algorithm library supplies the core. Analysis versions are pinned
in requirements-analysis.txt.

## One matched corrected-model comparison

```bash
export OMP_NUM_THREADS=24 OMP_PROC_BIND=close OMP_PLACES=cores
./build/racing_ga_cuda --backend omp --shared-evolution --smooth-track --adaptive --track data/tracks/handling_track.csv --population 32768 --samples 8192 --generations 40 --seed 42 --output-prefix results/demo/omp
CUDA_VISIBLE_DEVICES=0 ./build/racing_ga_cuda --backend cuda-resident --smooth-track --adaptive --track data/tracks/handling_track.csv --population 32768 --samples 8192 --generations 40 --seed 42 --output-prefix results/demo/resident
./build/repair data/tracks/handling_track.csv results/demo/resident.controls.csv results/demo/resident.repaired --smooth-track --samples 8192 save-path
./build/racing_ga --smooth-track --track data/tracks/handling_track.csv --validate-controls results/demo/resident.repaired.controls.csv --samples 32768 --passes 64
```

Cold ga_wall_ms includes setup through final controls, excluding CSV export.
Add --warm-start to every backend only for a separate initialized-loop
comparison. It excludes setup and one evaluation of the unchanged initial
population, without evolving the GA. Resident mode implies shared evolution;
CPU/OpenMP/fitness-only CUDA require --shared-evolution explicitly. Resident
history has mean_fitness=nan because it returns only the best scalar.

## Current full study

```bash
python3 scripts/run_smooth_study.py
python3 scripts/replicate_smooth.py
python3 scripts/smooth_resolution.py
python3 scripts/smooth_resolution.py --controls-followup
python3 scripts/analyze_extension.py --smooth
python3 tests/verify_smooth.py
make report slides
make release
```

The primary suite contains 216 searches: 180 matched-budget operator/encoding
runs at N=8192, G=80, P=8192, and 36 cold CPU/GPU comparisons at N=8192,
G=40, two populations, three tracks and three paired seeds. Every delivery
is repaired/validated at 8,192 points and rechecked at 16,384 and 32,768.
Second-card replication adds 18 searches. The objective-grid study adds 27
native-resident searches at N=2048/4096/8192 with uniform 32,768-point delivery.
An exploratory three-seed control follow-up adds three longer searches.
Timing suites execute separately; they are not distributed multi-GPU searches.

Runners resume cached cases only with identical source/executable hashes.
To measure changed code or another machine, preserve the existing result
directory outside its exact path first. Do not merge new timings into an
archived matrix. The audit checks source hashes and all budgets/records;
its optional --measured-binaries flag also checks the locally measured
executables. Fresh builds may have different binary hashes.

## Original-reference evidence

results/gpu_focus_20261129 retains the original 690-search systems matrix.
results/extension_20261129 retains 396 subsequent cases, including the
180-run pure-communication intervention and the higher-resolution failure
diagnosis. It has a verified source_snapshot for that measured revision.
The original five-page documents and source remain in dist/*20261129.zip;
the earlier expanded release uses dist/*20261129_v2.zip. The current document
layout release uses dist/*20261203.zip, with the final report under paper/
and the original proposal under paper/proposal/.

Old and corrected lap times belong to different reference models. Analyze
the former explicitly with scripts/analyze_extension.py --legacy; that mode
keeps figures/tables in the legacy result folder and preserves the current paper.
The corrected analysis imports only the stated archived traffic experiment
as systems evidence. It recomputes route illustrations using the corrected
model and a predefined median-ranked run.

Sanitizers/profiling run separately from timing. Validation records and
commands are in docs/VALIDATION_EXPANDED.md and the current result directory.

## Documents and archives

The existing Git ignore rule excludes `slides/` from GitHub. A normal clone
can build the report with `make report`; the slides/release targets below
require the presentation sources retained locally on the original server.

Use `make report slides` with system `latexmk` / pdfLaTeX installed, or
upload dist/report_source_20261203.zip to Overleaf and select final.tex
with pdfLaTeX. The editing ZIP recursively includes referenced TeX and
figures, the ACM class, bibliography, and style. The slides ZIP preserves
slides/ and paper/figures/ paths. The complete ZIP excludes executables,
compiler environments, credentials and Git metadata.

The contribution checklist still requires truthful confirmation by the team.
No e-Campus upload or new Git push is part of these reproduction commands.
