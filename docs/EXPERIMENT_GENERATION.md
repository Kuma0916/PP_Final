# Generate new measurements and trace the recorded data

Plotting the committed measurements is covered by
[`FIGURE_METHODS.md`](FIGURE_METHODS.md). This document describes the step
before plotting: how tracks, timings, GA controls, repaired deliveries and
validation records are produced. The archived records remain evidence of the
original hardware; running these designs on new hardware creates a new dataset.

## Track data

`python3 scripts/fetch_tracks.py` downloads the three unmodified CSVs and the
upstream license from commit `a9995e2f5407f22eb7fb9dceac2b71a35276bb41` of
TUMFTM/global_racetrajectory_optimization. Every download is checked against
`data/tracks/manifest.json` before any local data are replaced. Use `--verify`
for offline hash checking. The optimizer itself is implemented in this repo.

## Prepare an isolated measurement directory

From the Git repository root, choose a new directory outside the repository:

```bash
python3 scripts/prepare_experiment.py --study smooth --output ../PP_Final_smooth_new
```

This exports the committed revision, removes the selected study's archived
records **only inside that newly created export**, installs the appropriate
measured source snapshot for historical studies, and writes
`measurement_plan.json`. It refuses existing output directories. It does not
run any timing experiments. Uncommitted edits are not included: commit intended
code changes before preparing a changed-method experiment.

The plan records the exported revision, preparation time, core-source hashes,
result path and ordered commands. The old runners' hard-coded `date` fields
identify their historical study design; they are not a fresh measurement date.
Their runtime metadata records hardware/compiler information and source/binary
hashes. Keep the plan with the new records.

Available studies:

| `--study` | Result directory | Core source revision |
| --- | --- | --- |
| `smooth` | `results/smooth_20261129/` | Current corrected C2 model, matching the measured source hashes |
| `extension` | `results/extension_20261129/` | Verified pre-correction snapshot already archived with this study |
| `gpu-focus` | `results/gpu_focus_20261129/` | Verified Nov. 29 sources recovered from the original complete archive |
| `final` | `results/final_20261128/` | Verified Nov. 28 sources recovered from the original complete archive |

Recovered sources are included under `reproducibility/source_snapshots/`,
with their file hashes and archive origin in `provenance.json`. Every source
listed in the original measurement metadata matched before inclusion. The
preparation script verifies those hashes before installing the snapshot.
Historical Makefiles are used for compiling their executables, not for building
the current paper. Original executable bytes are not included or promised;
compiler/toolchain differences can produce different binaries and timings.

The full matrices use GPU 0, and the second-card/cross-card studies use GPU 1.
Use a machine with both GPUs for the complete design. A single GPU suffices
for the primary corrected suite, but not the reported second-card replication.
The recorded machine had 24 CPU cores, a 32-GB RTX 5090 and a 16-GB RTX 5070 Ti,
GCC 13.3 and CUDA 13.1. The default target is `sm_120`; CUDA 12.8+ is required
for that target. Historical runners record the compiler using
`/usr/local/cuda/bin/nvcc`; adapt that metadata command explicitly if CUDA is
installed elsewhere. Changed matrix/device assignments must be documented as
a new experiment design.

## Corrected-model suite: current report

In the prepared `smooth` directory, activate the analysis environment and run
these commands in order, without overlapping timing suites on either GPU:

```bash
make cpu cuda repair experiments
python3 scripts/run_smooth_study.py
python3 scripts/replicate_smooth.py
python3 scripts/smooth_resolution.py
python3 scripts/smooth_resolution.py --controls-followup
python3 scripts/analyze_extension.py --smooth
python3 tests/verify_smooth.py
```

The primary runner generates 216 cases in a deterministic shuffled order:

* 90 full-GA cases: 3 tracks × K=16/32/64 × 10 seeds.
* 90 additional K=32 cases: 3 tracks × mutation/crossover/random modes × 10 seeds.
* 36 timing cases: 3 tracks × P=8,192/32,768 × OpenMP-24/resident CUDA × 3 seeds.

The first two groups use P=8,192, N=8,192, G=80; timing uses K=32, N=8,192,
G=40. Population evaluations include generation zero, so the budget is
`P*(G+1)`. `searches.csv` collects per-run output and case settings. Each
`search/<case>.json` contains its command and scalar results, with companion
`.history.csv`, `.controls.csv` and `.path.csv` records. Command paths are
relative to the exported workspace or point to its newly created result files.

`repair` scales each winner toward the centerline and scores it on the common
8,192-point search grid; these records populate `repaired.csv` and `repaired/`.
The independent CPU evaluator validates those deliveries with 64 paired sweeps.
The runner records all 216 search-grid validations in `delivery_validation.json`
and 432 unfiltered 16,384-/32,768-point checks in `resolution_validation.json`.
Those higher-grid checks deliberately retain infeasible outcomes.

`replicate_smooth.py` adds 18 independent GPU-1 cold searches (3 tracks ×
2 populations × 3 seeds), repaired/validated at 32,768 points and collected in
`gpu1_replication.csv`. `smooth_resolution.py` adds 27 native objective-grid
cases (3 tracks × N=2,048/4,096/8,192 × 3 seeds), all delivered at 32,768 points
in `objective_resolution.csv`. Its `--controls-followup` adds three Handling
K=64, G=320 cases in `controls_followup.csv` and checks the exact fitness-history
prefix against each matching 80-generation run.

Finally the analysis applies the same 32,768-point delivery procedure to all
216 primary winners. It writes `delivered32768/`, `delivered32768.csv` and
`final_delivery_validation.json`; it also reconstructs representative paths,
geometry probes, figures and table macros. The final audit checks the budgets,
paired initial states, source hashes, sampled constraints and 264 total final
deliveries. Run the audit **after** all extra suites and analysis; the primary
runner alone does not create every file needed by that audit.

Figure 4 uses the separate legacy traffic study. A `smooth` export retains
those archived inputs, so by default its traffic plot still describes the
original hardware. To generate a wholly new-machine report, also run a new
`extension` workspace, copy that completed result directory (including its
`source_snapshot/`) into the smooth workspace after preserving the old copy,
and rerun analysis. Label the new hardware and keep its records separate.

## Legacy transfer/operator extension

```bash
python3 scripts/prepare_experiment.py --study extension --output ../PP_Final_extension_new
cd ../PP_Final_extension_new
make cpu cuda repair experiments
python3 scripts/run_extension.py
python3 tests/verify_extension.py
python3 scripts/analyze_extension.py --legacy
```

The snapshot preserves the historical C1 reference. The matrix has 396 runs:
180 transfer interventions, 180 operator/control-count cases and 36 dense
OpenMP/resident comparisons. All use 80 generations. Transfer conditions are
three modes, P=8,192/32,768, N=256/1,024, three tracks and five seeds. Operator
and dense groups use N=4,096. The runner verifies identical histories and
controls within all 60 transfer triplets, retains every 4,096-point delivery,
and records the 216 non-traffic deliveries' 16,384-point checks, including
failures. The audit checks the archived source revision as well as the case
counts and sampled feasibility. These old lap times support model diagnosis,
not corrected-model lap-quality claims.

## GPU-resident systems study

```bash
python3 scripts/prepare_experiment.py --study gpu-focus --output ../PP_Final_gpu_focus_new
cd ../PP_Final_gpu_focus_new
make cpu cuda repair
python3 scripts/run_gpu_focus.py
python3 tests/verify_gpu_focus.py
python3 scripts/analyze_gpu_focus.py
```

The runner produces 180 evaluation configurations, each with one warm-up and
seven timed repeats (1,260 raw timings), and 690 complete searches. Groups
include population scaling; 20/80/320-generation amortization; matched two-second
quality budgets; initialized-loop versus cold execution; fitness-only versus
resident offload; serial references; and independent GPU-1 replication.
Timing records, commands, search histories, repaired controls and 690 independent
CPU validation records remain under that study directory. The runner's complete
case products and deterministic shuffles specify the exact matrix; warm and
cold measurements remain separate. The model is the historical reference.

## November 28 fitness/layout study

```bash
python3 scripts/prepare_experiment.py --study final --output ../PP_Final_final_new
cd ../PP_Final_final_new
make cpu cuda repair
python3 scripts/run_final_study.py
python3 scripts/postprocess_final.py
python3 scripts/run_resolution_study.py
python3 scripts/compare_gpus.py
python3 tests/verify_delivery.py
python3 scripts/analyze_final.py
```

`run_final_study.py` creates 558 evaluation/thread/adaptive-sweep configurations,
each with seven timed repeats (3,906 raw timings), and 270 complete
fixed-generation, half-second-budget or random-search cases.
`postprocess_final.py` applies the common 4,096-point repair.
`run_resolution_study.py` adds 60 native N=4,096 GA/random cases.
`compare_gpus.py` adds 144 independent two-card evaluation configurations with
1,008 raw timings. These cross-card records must exist before the delivery
audit and complete analysis. The delivery audit re-evaluates all 330 repaired
controls. Timing-only initialization/warm-up and CSV-export rules are specified
by the recorded commands and runner, not inferred from a graph.

The optional `python3 scripts/profile_final.py` uses Nsight Compute, writes
raw profiler CSVs and `profiles/summary.json`, and may require performance-counter
permission. Profiling is separate from timing; no current report figure
requires live profiler access.

## October proposal study: explicit archival limit

The 108 recorded evaluation configurations, nine GA searches, saved paths,
histories and validation logs are included in `results/study_20261023_v2/`.
`analyze_study.py` reproducibly regenerates its four plots and table macros.
`run_study.py` documents and implements the procedural-track design: P=64/512/
2,048/8,192; N=128/256/1,024; CPU/OpenMP/CUDA; seeds 17/42/91; seven repetitions;
then P=1,024, N=256, G=60 searches for each backend/seed.

An exact copy matching the six October core-source hashes was not found in
the retained complete archives. The current source can run that design, but
we do **not** claim it recreates the exact original October executable or
performance. This limit does not prevent regenerating its figures from the
included original records or reproducing the later final-project designs
whose measured core snapshots are retained.

## Resume and audit rules

Per-case caches allow interrupted runs to resume. Runners that check source,
runner or executable hashes reject incompatible old caches. Always use a newly
prepared workspace for new code/hardware; never delete individual inconvenient
cases to improve a result. A `COMPLETE` marker means the runner completed its
matrix, not that every higher-grid path was feasible. Use the audits and keep
all failures, repair scales, paired seeds, metadata and raw repetitions.
No measurement plan or preparation-only check is evidence that the full GPU
timing matrix was rerun. Exact speedups are not hardware-independent constants.
