# GPU-focused follow-up — November 29, 2026

The objective is to measure and improve full GA acceleration, not to assume
that a GPU must win every workload. All primary follow-up comparisons retain
the original small-population boundary as well as larger workloads.

Implementation change:

- `cuda`: GPU fitness, CPU breeding, complete chromosome/fitness transfer per generation.
- `cuda-resident`: GPU fitness, custom best-index reductions, tournaments,
  crossover, mutation, and elitism. Population buffers remain on device.
- `--shared-evolution`: the CPU and GPU use the same deterministic per-child
  xorshift streams and operator implementation, not different GA distributions.
  OpenMP parallelizes both evaluation and breeding in this comparison.
- `--warm-start`: setup and one initial evaluation are excluded from the
  measured loop for every backend; no generations are evolved in warm-up.
  Cold time remains separately available. CSV export is excluded from both.

Predefined experiments:

- 180 batch configurations, 1,260 raw measured repeats, including P=65,536.
- 540 primary GA searches: 3 public tracks x P={1,024,8,192,32,768} x
  3 backends x 10 seeds x cold/warm, N=1,024, 80 generations.
- 36 additional length searches: Berlin, P=8,192, G={20,320}, three seeds,
  three backends, cold/warm. G=80 comes from the primary matrix.
- 60 equal-time quality searches: OpenMP/resident GPU, three tracks, ten seeds,
  two-second cold budgets, P=8,192, N=4,096.
- 36 independent resident-GA searches on the RTX 5070 Ti.
- 18 serial reference searches at the smallest population.
- All 690 winners receive identical dense CPU repair and validation.

Timing ratios use paired seeds, matching P/N/G, and matching cold/warm scope.
The primary confidence intervals bootstrap ten process-level paired ratios.
The larger-population cases do more optimization work and are compared against
CPU doing that same work, not against a CPU run with a smaller budget.

Resident progress logs have `mean_fitness=nan`: the mean is not computed or
downloaded on this backend. This is intentional; `best_fitness`, elapsed time,
evaluation count, and final controls are retained. GPU event readback intervals
include best reduction plus scalar readback, not pure PCIe transfer latency.

The old report/source snapshot remains in `dist/*20261128.zip`. The current
report retains the original project title, focuses on full GPU acceleration,
and uses compact single-column figures. Detailed historical plots/data remain
available as supplemental evidence rather than filling report pages.

## Expanded version: geometry checks and search ablations

The initial 396-run extension in `results/extension_20261129/` adds controlled
population-transfer interventions, operator suppression, and control counts.
Its 16,384-point check exposed a modeling problem: raw C1 normals and width
scaling can create offset-path tangent jumps, while digitization noise affects
curvature. Those results remain as diagnostic evidence. Their original source
hashes are recoverable in that result folder's `source_snapshot/`.

The corrected public-track path uses `--smooth-track`: fixed 5 m reference
knots, periodic C2 quintic interpolation of center/offset scale, and unchanged
raw left/right widths. This geometry is independent of fitness-grid density.
`--reference-spacing 0` supplies raw-knot C2 solely for the geometry ablation.

`results/smooth_20261129/` records the corrected-model study. The standalone
`src/experiments.cpp` uses the production evaluator for controlled tests; it
does not replace `src/main.cpp`. Its quality comparisons deliberately use
common CUDA fitness/host OpenMP evolution to suppress operators fairly.
Native GPU-resident performance and grid-resolution comparisons use the
production executable. All model flags, budgets, repairs and finer-grid
checks are retained. Spatial illustrations use a predeclared median-ranked
run, with a full-lap map, corner zoom, speed profile and cumulative time gain.
