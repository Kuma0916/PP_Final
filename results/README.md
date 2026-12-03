# Preliminary experiments — 2026-10-23

Current corrected-model results are in `smooth_20261129/`: 264 searches,
operator/encoding/grid ablations, two-card replication, and common 32k delivery.
`gpu_focus_20261129/` retains the initial 690-search systems matrix;
`extension_20261129/` holds 396 follow-ups and the original-reference geometry
diagnosis/source snapshot. Different reference models' lap times are separate.
`final_20261128/` retains the previous fitness/layout/resolution study.
Everything below describes only the historical proposal-stage study.

Use `study_20261023_v2/` for the retained proposal numbers. Superseded studies and one-off
diagnostic outputs have been removed from the active workspace. Float-coordinate
curvature became unstable at high sampling densities; the v2 model uses double-precision
track geometry/interpolation/curvature and float speed propagation.

The v2 directory contains:

- `metadata.json`: machine, compiler, binding settings, source hashes.
- `evaluation.log`, `evaluation.csv`: 108 randomized configurations, each with
  one warm-up and seven measured repetitions; each CSV time is a run median.
- `summary.csv`: median across three seed-specific run medians.
- `ga.csv`: nine complete searches including initialization and evolution,
  excluding CSV export; each uses 1,024 candidates and generations 0 through 60
  (61 population evaluations).
- `validation.log`: each final chromosome re-scored at 256, 1,024, and 4,096
  samples; zero positive boundary violation, speed-constraint residual below
  0.005 in squared-speed units.
- `*.controls.csv`, `*.path.csv`, `*.history.csv`: chromosomes, paths/speeds,
  and convergence records.

All results use one procedural track. They establish feasibility and motivate
the proposal's planned study, not a final general performance conclusion.

At P=2,048, N=256: serial/OpenMP-24/CUDA medians = 111.2552/4.9404/2.8860 ms.
At P=8,192, N=256: 447.2991/19.7778/3.0454 ms.
For the small full GA: serial/OpenMP-24/CUDA median = 3388/170/379 ms.
CUDA is slower than OpenMP for small populations and short searches.

The centerline estimates 18.2849 s at 256 samples and 18.2934 s at 4,096.
The seed-42 best path estimates 17.8402 s at 256 samples and 17.8908 s at
4,096. Report the dense score when discussing final quality; discrete curvature
at spline knots still has a resolution effect. Re-evaluation establishes
sampled feasibility, not exact continuous containment or real-world lap time.

Validation on 2026-10-23:

- Circle: measured 12.6872 s; analytical 12.6875 s.
- 73 random candidates: OpenMP exact agreement, acceleration/braking including
  seam, and 16-versus-64 paired-sweep convergence passed.
- Dense centerline stability: passed at 256/1,024/4,096 samples.
- CPU/CUDA: maximum relative error below 3e-7 in tested configurations with
  20/32/40 controls and 128/256/1,024/4,096 samples (not all Cartesian pairs).
- CPU model AddressSanitizer/UndefinedBehaviorSanitizer: passed.
- CUDA Compute Sanitizer: zero errors in the 1,024-sample/40-control self-test.
