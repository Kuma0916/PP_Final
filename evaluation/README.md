# Evaluation code and figure generation

Run commands from the project root, after installing `requirements-analysis.txt`.
The GA implementation remains under `src/` and `include/racing/`; this package
loads its recorded output, computes statistics, reconstructs saved paths on
the CPU, and renders the figures. It does not supply parallel GA primitives.

```bash
python3 -m evaluation.run --list        # number -> renderer -> input
make figures                          # seven current figures + tables
make figure FIG=3                     # only current Figure 3
python3 -m evaluation.run --figure 6    # only current Figure 6
make figures-all                      # all 30 retained study plots
make reproduce-check                  # isolated rebuild against old numeric reference
```

## Directory responsibilities

```text
evaluation/
  registry.py                   report figure numbers and renderer modules
  run.py                        one entry point; current / one figure / all studies
  common/
    context.py                  paths, CSV reading, paired statistics, CPU calls
    plotting.py                 common style; PDF + PNG + plot-data sidecar
    plot_audit.py               capture actual artist values for verification
  current/
    models.py                   StudyRecords, StudyMetrics, RouteComparison
    data.py                     records and common-grid delivery caches
    statistics.py               timing, traffic, operator and encoding comparisons
    geometry_probe.py           fixed controls, three reference models, five grids
    routes.py                   representative controls -> path/speed arrays
    tables.py                   summary JSON and LaTeX table macros
    pipeline.py                 connect data dependencies to requested renderers
    figures/
      geometry_resolution.py    Figure 1: reference/grid sensitivity
      resident_pipeline.py      Figure 2: device-state architecture schematic
      gpu_speedup.py            Figure 3: complete-GA GPU/OpenMP speedup
      transfer_overhead.py      Figure 4: same-search transfer intervention
      operator_ablation.py      Figure 5: GA operator comparison
      racing_line.py            Figure 6: centerline versus GA route
      speed_profile.py          Figure 7: speed and cumulative time saved
  historical/
    proposal.py                 four October proposal plots
    fitness_offload.py          nine November 28 plots
    gpu_residency.py            five initial GPU-resident study plots
```

The five legacy-extension plots reuse the current renderer/analysis modules
with the archived C1-model inputs (`--legacy`). `scripts/analyze_*.py` remain
thin compatibility entry points; edit the modules above to change analysis.
Measured source snapshots under `reproducibility/source_snapshots/` are
immutable historical code, separate from this organization.

## Data structures and flow

```mermaid
flowchart LR
  R[results: CSVs, saved controls, validation caches] --> D[data.load_records]
  D --> S[StudyRecords]
  S --> M[statistics.compute_metrics]
  M --> V[StudyMetrics]
  V --> P[Figures 3, 4, 5]
  S --> G[geometry_probe.build_probes]
  G --> F1[Figure 1]
  S --> B[routes.build_routes]
  B --> C[RouteComparison]
  C --> F67[Figures 6 and 7]
  V --> T[tables.write_outputs]
  C --> T
  A[Static device algorithm] --> F2[Figure 2]
```

| Container | Fields | Meaning |
| --- | --- | --- |
| `StudyRecords` | `searches`, `search_repairs`, `delivered`, `centerlines` | Recorded CSV rows; strings retain original precision; search-grid and common 32k deliveries stay distinct |
| same | `grid_checks`, `checks_16k`, `final_checks`, `traffic_searches` | Unfiltered grid checks, lookup by case name, final validation and archived matched transfer runs |
| `StudyMetrics` | `dense`, `traffic`, `methods`, `differences`, `encoding` | Derived per-track/population/mode ratios, medians and bootstrap intervals |
| `RouteComparison` | `centerline`, `optimized` | Structured NumPy path arrays with coordinates, boundary points and speed |
| same | `center_geometry`, `optimized_geometry` | `xy`: N×2; `ds`, `dt`, `curvature`, `offset`: length N; lap/length/clearance scalars |
| same | `station`, `gain`, `start`, `end`, `window` | N+1 reference distances/time differences and the deterministic 80-m illustration window |

Raw search CSV keys include `name`, `group`, `track`, `population`, `controls`,
`mode`, `seed`, `generations`, `evaluated`, and timing/fitness fields. Pairing
uses case settings plus seed; filenames are not a substitute for grouping.
Each renderer accepts only its specific metric list or route object and a
`FigureOutput`. It does not rerun timed GPU experiments or choose a different
favorable seed. Figure 2 needs no dataset; Figures 1/6/7 invoke CPU path
reconstruction. The other plots read recorded timings and validation caches.

## Outputs and formatting

Current PDFs, PNG previews and `*.plot.json` audit sidecars go under
`paper/figures/`. Each neighboring `.tex` contains only placement, size, caption
and label; it is included by `paper/sections/`. Numeric table macros remain in
`paper/extension_measurements.tex`. Summaries and reconstructed paths stay
under their corresponding `results/<study>/` directory.

The catalog at `reproducibility/figure_catalog.json` lists all 30 output paths
with their renderer and generator. The reorganization preserved the original
scientific reference; `catalog_migration.json` records matching before/after
scientific-content hashes. No curve or expected value was accepted merely
because the refactored code produced it.

The presentation also has two native TikZ diagrams in `slides/diagrams/`.
They are compiled by `make slides`; they are algorithm illustrations, not
additional timing measurements. Full figure formulas are documented in
[`FIGURE_METHODS.md`](../docs/FIGURE_METHODS.md); fresh measurement workspaces
and source versions are documented in
[`EXPERIMENT_GENERATION.md`](../docs/EXPERIMENT_GENERATION.md).
