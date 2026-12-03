# Final validation — November 28, 2026

This is the previous revision's record. See `VALIDATION_GPU.md` for the
November 29 GPU-resident implementation and current report.

Executed checks:

- Existing analytical/property model test: pass (73 procedural candidates,
  circle analytical speed/lap, OpenMP equality, seam constraints, fixed sweeps).
- Public model test: pass, 102 candidates across three tracks and 256/1,024
  samples. Adaptive results and complete speed arrays exactly equal 64 fixed
  sweep pairs. Observed adaptive count: two to three pairs.
- `tests/final_checks.py`: 32 process checks pass, including CPU/CUDA/CM/SM,
  public-track resolutions, malformed input rejection, and model tests.
- CPU public-model test under AddressSanitizer/UndefinedBehaviorSanitizer: pass.
- CUDA Compute Sanitizer, Modena, SM layout, adaptive, 1,024 samples, 40 controls:
  zero errors, maximum relative CPU/GPU fitness error 0 in that configuration.
- `tests/verify_delivery.py`: four upstream hashes verified; all 3,906 raw timing
  repeats present; all 330 delivered chromosomes independently validate at
  4,096 samples / 64 sweep pairs, including speed constraints.
- Two-card replication: 144 configurations and 1,008 additional timing repeats
  on RTX 5090 and RTX 5070 Ti, each search/evaluation confined to one card.
- Packaged-source smoke check: extracted the final project ZIP to a fresh
  directory, compiled CPU/CUDA/repair from included sources, ran an adaptive
  SM-layout self-test on the second GPU (relative error 1.90e-7), and validated
  a repaired Handling chromosome at 4,096 points. All passed.
- Document validation: seven-page ACM report, 9 pt, 92-word abstract; 13-slide
  presentation. All pages rendered and inspected; final build logs contain no
  overfull boxes, unresolved citations, or missing-character warnings.
- Nsight Compute profiling completed successfully for both layouts at P=512
  and P=8,192; raw reports and summarized counters are shipped.

Reproduce ordinary checks:

```bash
make cpu cuda repair test test-cuda
/opt/conda/bin/python tests/final_checks.py
/opt/conda/bin/python tests/verify_delivery.py
```

Reproduce sanitizer checks separately from performance timing:

```bash
g++ -O1 -g -std=c++17 -fopenmp -fsanitize=address,undefined -fno-omit-frame-pointer -Iinclude tests/public_model_test.cpp src/model.cpp src/track.cpp -o build/public_model_test_san
./build/public_model_test_san
CUDA_VISIBLE_DEVICES=0 compute-sanitizer --tool memcheck --error-exitcode 99 ./build/racing_ga_cuda --self-test --backend cuda-soa --adaptive --track data/tracks/modena_2019.csv --samples 1024 --controls 40
```

Validation establishes sampled/model correctness for these tested cases, not
real-vehicle safety or exact continuous containment. Raw coarse winners include
110 dense-margin failures out of 270; these are retained, repaired uniformly,
and disclosed in the report.
