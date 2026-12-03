# GPU-resident validation — November 29, 2026

This records the initial five-page version. The expanded corrected-model
record is `VALIDATION_EXPANDED.md`; its quality results supersede the original
reference's application interpretation.

Executed separately from performance timing:

- `make test`: analytical circle, 73 procedural property cases, exact
  OpenMP agreement, seam constraints, convergence, and 102 public-track
  comparisons against 64 fixed sweep pairs: pass.
- `make test-cuda`: existing CUDA evaluator regression: pass, maximum
  relative error 1.36e-7 in this invocation.
- `make test-resident`: populations 31, 257, 1,025, 65,537, partial blocks,
  best at the last index, two-stage minimum selection, elitism, shared
  host/device breeding, finite bounded offspring: pass. Maximum absolute
  offspring difference 2.98e-7, tolerance 2e-6.
- Compute Sanitizer memcheck over the full resident edge-case executable:
  **0 errors**.
- Compute Sanitizer racecheck on resident Handling/512-sample self-test:
  **0 hazards, 0 errors, 0 warnings**. Fitness relative error 1.90e-7;
  offspring absolute error 1.19e-7.
- `tests/verify_gpu_focus.py`: **690 searches, 1,260 raw batch repetitions,
  690 independently valid delivered paths**. Fixed-budget evaluation counts
  equal P(G+1), shared evolution enabled, lap values match independent CPU
  validation at 4,096 samples / 64 sweep pairs within 1e-4 s.
- Document checks: **five-page ACM Sigconf report, 9 pt, 92-word abstract,
  four single-column figures**, and a 13-slide presentation. All report pages
  rendered and inspected. Final build logs contain no overfull boxes,
  missing characters, or undefined references. Plot text is drawn at native
  column size; search-length sensitivity is a compact table.
- The current C++/CUDA/header hashes and measured executable match the
  archived experiment metadata after the document/analysis changes.
- Packaged-source check: verified every archived SHA-256, extracted into a
  fresh directory, built CPU/CUDA/repair and resident edge-case tests, then
  ran a public-track resident search on GPU 1 and independently validated
  its repaired controls. All passed.
- Both compact editing archives independently compiled after extraction:
  five-page report and 13-slide presentation. They include only referenced
  figures, plus the required report class/bibliography files.

Raw test/sanitizer output is in `results/gpu_focus_20261129/`. The previous
`VALIDATION_FINAL.md` records the separate November 28 revision. The measured
source and CUDA executable hashes are retained in new-study metadata.

The GPU kernel does not promise bit-identical long-run trajectories: tiny
float/transcendental differences can alter tournament selection. The new
comparison matches operators, initial populations, evaluation budgets, timing
boundaries, and seeds; quality is also measured independently.
