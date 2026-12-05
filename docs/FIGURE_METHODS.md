# Where every figure and reported table comes from

Run `make figures-all` to generate the 30 retained figures. The complete,
machine-readable list of output paths and generators is
[`figure_catalog.json`](../reproducibility/figure_catalog.json). Run
`make reproduce-check` to verify their plotted data against the reviewed
reference in a fresh, isolated export. Setup is in
[`FIGURE_REPRODUCTION.md`](FIGURE_REPRODUCTION.md).

Every PDF writer also creates a neighboring `*.plot.json`. It contains the
actual line coordinates, error-bar segments, filled regions, bars, labels,
legend entries and diagram patches passed to Matplotlib. These generated
sidecars are ignored by Git; all underlying raw records are included. Per-figure renderers and data structures
are mapped in [`evaluation/README.md`](../evaluation/README.md).

## Common rules

Tracks are Berlin 2018, Handling, and Modena 2019. Their original CSVs, pinned
upstream revision, license and SHA-256 hashes are in `data/tracks/`.
Current common-repair summaries use all cases in their stated group, including
poor outcomes. Seeds match CPU/GPU pairs; comparisons do not pair unrelated runs.
The historical final-study quality plot explicitly filters on sampled boundary
feasibility and retains the feasible/total counts in its summary.

Current figures use `evaluation/current/pipeline.py`, invoked by
`python3 -m evaluation.run`. Each has a separate module under
`evaluation/current/figures/`; the old analysis script is a compatibility CLI. Ten-seed studies
use `[17,42,91,123,2026,7,314,2718,99,1001]`; the three-seed timing/grid subsets
use `[17,42,91]`. The bootstrap uses 10,000 resamples, NumPy RNG seed
`29112026`, and the 2.5/97.5 percentile bounds of resampled medians. The small
three-seed timing intervals should not be interpreted as broad hardware
generalization. `ga_wall_ms` is host wall time through final controls, including
initialization for cold runs and excluding CSV export. Kernel-only time is
not substituted for complete-search time.

Current lap-quality studies use a fixed-5-m C2 reference (`--smooth-track`).
Old C1-reference lap-quality records remain separate; the old traffic study
is used only as controlled systems evidence.

## Current report: seven figures

### Figure 1 — `geometry_resolution`

Inputs: `results/extension_20261129/analysis.json`, its named Handling control
file under `repaired/`, and `data/tracks/handling_track.csv`. The selected
archived run is `operators_handling_track_p8192_n4096_k32_ga_s17`.
The CPU executable re-evaluates the **same controls**, without running a new GA,
under legacy C1, raw-knot C2 (`--reference-spacing 0`), and fixed-5-m C2 models.
For each model it also evaluates the corresponding zero-offset centerline.
Sample counts are 1,024, 4,096, 8,192, 16,384 and 32,768, with 64 paired speed
sweeps. The ordinate is `100 * (1 - control_lap / centerline_lap)`.
The generated probe values are written to
`results/smooth_20261129/geometry_probe.csv`.

Purpose: diagnose discretization/reference artifacts while holding the searched
controls fixed. It does not compare independently optimized solutions at each
grid. The geometry model affects both the control path and its baseline.

### Figure 2 — `resident_pipeline`

This is a schematic drawn by `plot_resident_pipeline()`, not measured timing.
The source is the implementation in `src/cuda_evaluator.cu`: initial population
upload, per-path evaluation, tile/global best reduction, scalar CPU logging,
selection/crossover/mutation/elitism, buffer swap and final best-control readback.
The right arrow closes the next-generation loop; the dashed arrow denotes final
readback. The plot audit checks its text and arrow/box paths as well.

### Figure 3 — `smooth_performance`

Input: `results/smooth_20261129/searches.csv`, filtered to
`group=dense-performance`, `samples=8192`, `generations=40`, `controls=32`.
For each track/population, match OpenMP-24 and resident CUDA by seed. Populations
are 8,192 and 32,768, with three paired seeds per point.
Calculate each seed's `omp.ga_wall_ms / cuda.ga_wall_ms`, then plot the median
ratio and the bootstrap interval. The same six results populate the complete-search speedup table.
The two panels fix P=8,192 and P=32,768 respectively. Each panel places
Berlin, Handling and Modena at separate categorical x positions, without
connecting different tracks. The panels share the same y-axis limits and
scale, so population-level speedup remains directly comparable. No measured
population or speedup is shifted to separate overlapping markers.

### Figure 4 — `extension_traffic`

Input: `results/extension_20261129/searches.csv`, `group=traffic`.
Each matched triplet has resident, population-download and population-round-trip
modes, with identical track, population, sample count and seed. The design has
3 tracks × 2 populations (8,192/32,768) × 2 sample counts (256/1,024) × 5 seeds
× 3 modes = 180 runs, with 80 generations.

Within each track, compute intervention/resident `loop_ms` ratios seed by seed,
then take the median. Aggregate the three track medians using a geometric mean
and plot `100 * (ratio - 1)`. Resample seeds within each track, take each median,
and recompute the geometric mean for bootstrap intervals. The audit checks
that all 60 matched triplets have identical complete fitness histories and
final controls. The intervention measures artificial communication cost;
its legacy-reference lap times are not pooled with corrected-model quality.

### Figure 5 — `extension_operators`

Inputs: corrected `searches.csv`, search-grid `repaired.csv`,
`delivered32768/*.json`, and `centerlines.csv`. Keep `group=operators`, K=32,
and full GA / mutation-only / crossover-only / random-search modes. Each has
P=8,192, N=8,192, G=80 and ten seeds per track; each evaluates
`8192 * 81 = 663552` candidates. Initial populations are paired across modes.

Every saved winner receives the same radial repair and validation on 32,768
samples. For each seed calculate `100 * (1 - delivered_lap / centerline_lap)`
using the corresponding 32,768-point centerline. Plot the median and bootstrap
interval. This is an equal-evaluation-budget search-quality comparison, not
a timing comparison. No unsuccessful search is removed before common repair.

### Figure 6 — `extension_racing_line`

Within each track's ten K=32 full-GA cases, sort the original **8,192-point**
repaired lap times, breaking ties by seed. Select the fifth (lower median)
case before examining the route or finer-grid score. Reuse that case's common
32,768-point-delivery controls; reconstruct its path and the centerline with
the CPU model at 16,384 samples and 64 paired sweeps. Generated coordinates
are under `results/smooth_20261129/paths/`.

The figure shows Handling's full lap and an 80-m window. The window is selected
deterministically by the largest increase in cumulative time saved over an
approximately 80-m centerline-station span. It illustrates a locally useful
section, rather than representing every corner. Track-edge curves, centerline
and GA route all come from the model; no TUM optimized trajectory is plotted.
Selection details and path measurements are stored in `analysis.json` under
`routes` and `illustration_window`.

### Figure 7 — `extension_speed_gain`

Uses the same Handling paths and highlighted window as Figure 6. The first
panel plots stored speeds multiplied by 3.6 (m/s to km/h). For every periodic
path segment, compute `dt_i = 2 * ds_i / (v_i + v_(i+1))`. The second panel is
the cumulative sum of `dt_centerline - dt_GA`, aligned by reference station.
Positive cumulative differences mean time saved. The x axis is cumulative
centerline chord distance at the evaluation grid, not elapsed time.
These are simplified-model predictions, not real vehicle lap measurements.

## Current report tables and other numeric claims

`paper/extension_measurements.tex` contains four generated table row macros
and two speedup-range macros. They are checked as exact text by the verifier.

| Macro | Raw records and calculation |
| --- | --- |
| `DenseExtensionRows` | The six paired median/CI timing ratios from Figure 3 |
| `EncodingRows` | K=16/32/64 full-GA operator cases; ten-seed median percentage improvement after common 32,768-point repair |
| `RouteRows` | The representative routes of Figure 6, re-evaluated at 16,384 points: center/GA lap, path-length change and minimum model-corridor clearance |
| `ResolutionRows` | `objective_resolution.csv`: N=2,048/4,096/8,192, three seeds, P=8,192, G=80; median lap improvement after uniform 32,768-point delivery |
| `SmoothSpeedupRange`, `SmoothSmallRange` | Minimum/maximum of the three track medians in Figure 3, separately for each population |

`gpu1_replication.csv` supplies 18 independent second-card searches. It is
summarized in `analysis.json/replication`, not represented as a distributed
two-GPU optimizer. `controls_followup.csv` supplies three exploratory K=64,
320-generation Handling runs; `analysis.json/controls_followup` compares them
with matching 80-generation prefixes. This follow-up is explicitly outside
the equal-budget operator comparison. The automated audits check all 264
corrected-study deliveries and their budgets/feasibility records.

## Proposal and historical plots

These plots are retained for provenance and are regenerated by `make figures-all`.
They do not replace the current corrected-model results. All output paths are
in the catalog; names below are filename stems.

| Generator / study | Plot | How values are obtained |
| --- | --- | --- |
| `analyze_study.py` / October | `evaluation` | Seven-repetition run medians in `evaluation.csv`, summarized across three seeds for CPU/OpenMP/CUDA |
| same | `racing` | Seed-42 saved CUDA path versus procedural centerline; saved GA fitness histories |
| same | `architecture` | CPU-evolution / GPU-fitness schematic of the proposal implementation |
| same | `speed_profile` | Distance and stored speed from the seed-42 path, written under the study directory |
| `analyze_final.py` / Nov. 28 | `throughput` | `benchmarks.csv`: median evaluation times, per-seed range, fixed 256 samples |
| same | `scaling` | OpenMP thread-scaling groups, speedup over OpenMP-1 and speedup/thread parallel efficiency |
| same | `ablation` | Fixed-16/adaptive speed-sweep time ratios; candidate-/sample-major scratch-layout timing ratios |
| same | `search_time` | Matched complete-search time plus common dense repair from `searches.csv` / `repaired.csv` |
| same | `quality` | Repaired CUDA-SM GA/random lap distributions, sampled-feasible rows only; centerline reference and feasible/total counts retained |
| same | `tracks` | Saved seed-42 optimized paths and modeled track boundaries for all three tracks |
| same | `quality_time` | Saved fitness histories plotted against cumulative measured generation time |
| same | `architecture` | Historical fitness-offload data-flow schematic |
| same | `resolution` | Native dense-objective GA/random cases in `resolution.csv`, uniformly evaluated at 4,096 points |
| `analyze_gpu_focus.py` / Nov. 29 | `gpu_ga_speedup` | Matched per-seed full-GA OpenMP/GPU ratios; track median ratios aggregated by geometric mean; shaded track range |
| same | `gpu_batch_scaling` | Track-wise OpenMP/CUDA evaluation-time median ratios, geometric mean across tracks |
| same | `gpu_amortization` | Berlin cold complete-search ratios at 20/80/320 generations, seeds 17/42/91 |
| same | `gpu_quality_time` | Handling's equal-two-second-budget raw fitness histories divided by the 4,096-point centerline reference; median and 25/75 percentiles on a fixed time grid |
| same | `gpu_architecture` | Compact resident-GPU schematic used in the historical presentation |
| `analyze_extension.py --legacy` | `extension_traffic` | Same matched-triplet intervention described for current Figure 4 |
| same | `extension_operators` | Legacy-reference N=4,096 operator cases, repaired/evaluated on their stated grid |
| same | `extension_racing_line` | Lower-median legacy control paths, CPU reconstruction and deterministic local window |
| same | `extension_speed_gain` | Legacy reconstructed path speeds and cumulative segment-time differences |
| same | `resident_pipeline` | Resident architecture schematic written into the legacy result folder |

The remaining generated numeric outputs are the proposal's
`paper/proposal/measurements.tex`, historical final study's
`paper/measurements.tex`, and the legacy extension's
`results/extension_20261129/legacy_measurements.tex`. Their complete text is
also checked. Statistical summaries in each study's `analysis.json` are
derived by its analysis script; their fields and inputs are not hand-entered
paper measurements. See [`EXPERIMENT_GENERATION.md`](EXPERIMENT_GENERATION.md)
for how the original measurements, saved controls and validation files are
generated before plotting.
