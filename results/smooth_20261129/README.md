# Corrected-reference final study — 2026-11-29

This is the current paper's application model: `--smooth-track`, fixed 5 m
reference knots, periodic C2 quintic center/offset-scale interpolation, and
unchanged raw left/right width limits. The previous C1-reference model is
retained in the original result folders and source snapshot, not pooled here.

## Main findings

Cold complete GA, N=8,192, G=40, P=32,768, three paired seeds per track:

| Track | OpenMP-24 (s) | RTX 5090 (s) | Paired speedup |
|---|---:|---:|---:|
| Berlin | 15.921 | 3.278 | 4.86 |
| Handling | 15.928 | 3.286 | 4.84 |
| Modena | 15.533 | 3.287 | 4.72 |

The RTX 5070 Ti independently gives 2.16–2.23 times speedup at that workload.
The main quality matrix uses N=8,192, G=80, P=8,192, ten paired seeds.
At the uniform final 32,768-point delivery grid, full-GA median centerline
improvements are 1.53%, 5.22%, and 1.84%. Full GA beats random search, while
mutation-only improves the full-GA default on all three tested tracks.
Increasing controls is not uniformly beneficial: K=64 helps Berlin/Modena,
but performs worse on Handling at the same evaluation budget. A three-seed
320-generation extension improves K=64 Handling quality without closing the
gap to K=32 at 80 generations. That follow-up has a larger budget.

The representative Handling path saves distance rather than increasing mean
speed: 622.98 to 582.79 m, 1.28% lower mean speed, 5.23% lower modeled lap
time. It is selected by the fifth-of-ten search-grid rank, not as the best run.

## Cases and validation

- 180 operator/encoding searches: three tracks, ten seeds, full GA with
  K=16/32/64, plus mutation-only/crossover-only/random at K=32.
- 36 cold OpenMP/resident comparisons: two populations, three tracks,
  three paired seeds, G=40.
- 18 independent resident searches on GPU 1.
- 27 native-resident objective-grid checks: N=2048/4096/8192, three seeds.
- 3 exploratory K=64/G=320 extensions, with exact original history prefixes.
- Total corrected-model searches: **264**.

The main 216 deliveries first validate at their 8,192-point repair grid.
Before final delivery, 211/216 and 210/216 pass the 16,384/32,768-point checks;
six failures are margin excess of at most 1.33 mm. Every method then receives
uniform 32,768-point repair/validation, with all raw failures retained.
All **264 final deliveries pass** independent CPU checks at 32,768 points.
Ten original main-suite winners need some final scaling. Median final repair
cost is 14.25 ms, recorded separately from search time.

## Files

- `metadata.json`: model, source/executable hashes, environment and hardware.
- `searches.csv`, `search/`: all main raw results, commands, controls, histories,
  and cached repairs. Performance runs also retain sampled paths.
- `repaired.csv`, `repaired/`, `delivery_validation.json`: initial 8k deliveries.
- `resolution_validation.json`: all 432 unfiltered 16k/32k checks.
- `delivered32768.csv`, `delivered32768/`, `final_delivery_validation.json`:
  final common-grid deliveries, repair records and independent checks.
- `gpu1_replication.csv`, `gpu1/`: second-card search/repair records.
- `objective_resolution.csv`, `resolution/`: native-resident sampling tradeoff.
- `controls_followup.csv`, `controls_followup/`: explicitly larger-budget check.
- `paths/`: three selected centerline/GA examples at 16,384 points.
- `geometry_probe.csv`: fixed archived Handling controls, three reference
  constructions and five scoring grids, used to diagnose the original model.
- `analysis.json`: exact timing intervals, method differences, control counts,
  routes, finer-grid outcomes, replication and resolution summaries.
- `audit.txt`, `geometry_test.txt`, `cpu_sanitizer.txt`, `cuda_memcheck.txt`,
  `regression_tests.txt`: validation evidence, separate from performance timing.

Reproduce with `../../docs/REPRODUCE_GPU.md`. `scripts/analyze_extension.py
--smooth` regenerates current figures and tables; `--legacy` regenerates the
older reference's diagnostics. Model flags are essential when rescoring a
saved chromosome. No time here is a measured real-car lap.
