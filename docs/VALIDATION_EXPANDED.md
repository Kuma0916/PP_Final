# Expanded corrected-model validation

This is the historical validation record. The current course-aligned document
structure (eight-page report, 16-slide deck) is checked in
`COURSE_COMPLIANCE.md` and `reproducibility/documents_verification.json`.

Measured source/executable hashes are in `results/smooth_20261129/metadata.json`.
The original 396-run extension source is preserved under its `source_snapshot`;
its artifact audit uses that source revision instead of silently substituting
the new reference model.

Checks performed:

- Corrected main-study audit: 216 searches, 30 paired operator starts,
  exact evaluation budgets, all independent search-grid deliveries, and 432
  finer-grid evaluations accounted for.
- Final corrected delivery audit: **264/264 at 32,768 points**. Before the
  common final repair, six main-suite deliveries fail a finer margin check;
  the original checks remain archived. No outcome is removed.
- C2 reference/property test: 12 paths across three tracks; original width
  arrays bit-identical, positive scale, maximum 16k-to-32k lap change
  0.0197%, maximum tested reference shift 0.0594 m.
- That property test under AddressSanitizer/UndefinedBehaviorSanitizer: pass.
- CUDA memcheck, smooth Handling, 8,192 samples, 64 controls: zero errors;
  maximum CPU/GPU fitness relative error 3.11e-7, breeding error 1.19e-7.
- Existing analytical/public tests, CUDA self-test, and resident reduction
  edge tests (31/257/1,025/65,537): pass after the importer refactor.
- Extra K=64 follow-up: all three 320-generation histories have exact
  first-81-score prefixes matching their original runs.
- Full artifact: ZIP CRC and every archived SHA-256 verified; extracted to a
  clean directory, rebuilt CPU/CUDA/repair/experiment executables, passed the
  smooth-grid test, ran resident/experiment self-tests on GPU 1, independently
  validated the selected Handling delivery, and passed the portable 264-case
  artifact audit.
- Report and slides editing archives independently compile after extraction,
  producing seven pages and 13 slides with all referenced assets included.

Document requirements: ACM Sigconf, 9 pt, 90-word abstract; seven pages with
references beginning on page seven, giving more than six pages of body.
Figures remain single-column; all report pages and all 13 slides were rendered
and checked. Build logs contain no overfull boxes, undefined references or
missing-character warnings.

Commands:

```bash
make test test-cuda test-resident test-smooth
python3 tests/verify_extension.py
python3 tests/verify_smooth.py --measured-binaries
./build/smooth_model_test_san
CUDA_VISIBLE_DEVICES=1 compute-sanitizer --tool memcheck --error-exitcode 99 ./build/racing_ga_cuda --self-test --backend cuda-resident --smooth-track --adaptive --track data/tracks/handling_track.csv --samples 8192 --controls 64
```

The measured-binaries audit is for the actual local measurement executables.
For a new build, omit that option and run numeric tests; source hashes remain
checked. Different model revisions' lap times must not be pooled. These are
sampled within-model checks, not a real-vehicle or continuous-road guarantee.
