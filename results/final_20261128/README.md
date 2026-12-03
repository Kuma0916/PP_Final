# Final study — November 28, 2026

This is the authoritative final-study directory. Do not combine its timings
with the historical October proposal study, which used a different implementation
and NVIDIA driver. The report and presentation summarize this directory.

## Experiment groups

| Data | Configuration | Count |
|---|---|---:|
| `benchmarks.csv`, group `evaluation` | 3 tracks x 4 populations x 3 sample counts x 3 seeds x 4 backends | 432 |
| group `scaling` | 3 tracks x 3 seeds x 6 OpenMP thread counts | 54 |
| group `ablation` | 3 tracks x 3 seeds x 4 backends x fixed/adaptive sweeps | 72 |
| `cross_gpu/summary.csv` | 2 GPUs x 3 tracks x 2 populations x 2 resolutions x 2 layouts x 3 seeds | 144 |
| `searches.csv` | fixed-count and 0.5-second coarse searches plus random baseline | 270 |
| `resolution.csv` | dense-objective GA/random, 3 tracks x 10 seeds x 2 methods | 60 |

Primary benchmark configurations each contain seven raw repetitions after one
warm-up: 3,906 repeats under `timings/`. Cross-card replication adds 1,008 raw
repeats under `cross_gpu/`. Primary counts and supplemental counts are distinct.
The main throughput/scaling study uses RTX 5090; the 5070 Ti is an independently
selected replication device, not part of a multi-GPU algorithm.

## Files and interpretation

- `metadata.json`: original measured source hashes, hardware UUIDs, driver,
  compiler, thread binding, and pinned public-track manifest.
- `timings/`: each configuration's seven raw host/stage measurements plus a
  cached summary. Main CSV times are process-level medians; component columns
  are means within those processes.
- `search/`: complete incumbent histories, selected chromosomes/paths, and raw
  dense-validation records. Histories include elapsed time from cold startup.
- `validation.csv`: 512/2,048/4,096-point re-scoring; retains failures.
- `repaired/`, `repaired.csv`: common 4,096-point scaling toward the centerline,
  repairing 110 of 270 coarse winners. `delivered_ms` includes the repair cost.
- `resolution/`, `resolution.csv`: same evaluation count with fitness evaluated
  at 4,096 points, not the original 512-point surrogate. Includes dense repair.
- `centerlines.csv`: consistent baseline at all validation resolutions.
- `profiles/`: separate Nsight Compute CSV output and parsed occupancy/register
  summaries; profiling durations are not used as benchmark timings.
- `analysis.json`: derived medians, scaling, ablations, paired statistics,
  failure counts, resolution sensitivity, and cross-card summaries.
- `correctness.json`: process-test commands/results.
- `delivery_validation.json`: independent 4,096-point, 64-sweep validation for
  all 330 final chromosomes. All passed boundary and speed-constraint checks.

Important results:

- At P=8,192/N=256, CUDA-CM is about 2.5x faster than OpenMP-24 for a warmed
  evaluation call; it is not the best complete short-search backend.
- At P=1,024/N=512, fixed-budget cold GA plus repair takes about 1.40 s serial,
  0.10 s OpenMP, and 0.38 s CUDA. Do not substitute kernel speedup for this.
- Adaptive sweeps reduce measured batch time by 1.94–2.30x across ablation cells.
- Dense re-scoring exposes 110/270 raw margin failures, all retained and repaired.
- Coarse-GA dense quality can be worse than the centerline. Direct dense-objective
  GA improves centerline median times by 0.95%, 6.17%, and 0.92% on Berlin,
  Handling, and Modena. It costs more computation (about 2.04 s/search on SM).
- These are within-model sampled results, not real-car safety/optimality claims.

`docs/REPRODUCE_FINAL.md` explains fresh versus cached reproduction and package
contents. Each run's source/data provenance should be preserved when re-running.
