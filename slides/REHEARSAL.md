# Presentation rehearsal — December 17, 2026

The deck has 16 slides. Target 9 minutes 20 seconds, leaving 40 seconds of
buffer within the course's 10-minute limit; Q&A is a separate 3 minutes.
Upload slides by December 16, 23:59 Asia/Taipei. These are topic cues, not a
speech script. Practice explaining the figures in your own words.

| Slide | Seconds | Point to explain |
| --- | ---: | --- |
| 1 | 10 | Title and team |
| 2 | 25 | Why repeated candidate evaluation offers parallel work |
| 3 | 30 | Controls, fitness, constraints and matched workload |
| 4 | 25 | Changes: fitness-only prototype to full resident evolution; corrected model |
| 5 | 40 | GA generation: evaluate, select, cross/mutate, elite and swap |
| 6 | 60 | Parallel candidate rows versus ordered within-path speed samples |
| 7 | 50 | Tile/global best reduction, barriers, tail lanes and tie-breaking |
| 8 | 50 | Offspring ownership, double buffers and per-child random streams |
| 9 | 50 | Dependencies, copies, underfilled grids, memory and work imbalance |
| 10 | 30 | Hardware and strong baselines; what cold timing includes |
| 11 | 50 | GPU speedup and population/block scaling at identical work |
| 12 | 35 | Transfer intervention: identical search, additional communication |
| 13 | 40 | Actual reconstructed centerline/GA path; sampled delivery checks |
| 14 | 20 | Compare the application literature, parallel-GA taxonomy and baselines |
| 15 | 15 | Confirmed actual member contributions |
| 16 | 30 | Main parallel-design lessons and limits |

Slides 5–9 receive 4 minutes 10 seconds: explain the algorithm and the actual
parallel design, rather than merely naming CUDA/OpenMP. Background/model
correction is brief; detailed geometry and extra ablations remain in the paper.

## Q&A topics

- Why one candidate per thread? Explain independent paths and ordered cyclic
  acceleration/braking dependencies. Within-path parallelism would need another
  synchronized solver; larger populations increase independent blocks.
- Why two reduction kernels? Block barriers cannot synchronize different blocks.
  The first kernel publishes tile winners; the next launch consumes them.
  Invalid tail lanes still reach barriers, and equal values use lowest index.
- How does breeding avoid races? Parent/fitness buffers are read-only; each
  child owns a disjoint output row. Child 0 copies the elite, then buffers swap.
- Why does RNG indexing matter? Give every (seed, generation, child) its own
  stream. Scheduling does not select the stream. Floating-point arithmetic can
  still alter later tournaments, so long-run bit identity is not assumed.
- Is OpenMP deliberately weak? It parallelizes fitness and breeding with the
  same operators. Its global minimum remains a serial scan, explicitly stated.
- What about load balance? Adaptive sweeps produce variable thread work and
  potential warp imbalance. The current suite measures speedup/workload scaling;
  do not invent per-SM balance or occupancy measurements.
- What stays synchronized? Kernel order and best reduction; the scalar readback
  synchronizes each generation. Residency removes bulk copies and host breeding,
  not every host/device synchronization.
- Is this a multi-GPU GA? No: GPU 1 repeats independent single-card runs.
- What counts as speedup? Cold full search includes setup, generations and final
  readback; export is excluded. Warm-loop and isolated phase times answer other
  questions and are kept separate.
- What is custom code? Model evaluation, work assignment, reduction, tournaments,
  crossover/mutation and device buffers. TUM provides attributed track CSVs.
- Can others reproduce the plots? `make figures-all`; `make reproduce-check`
  rebuilds and compares all retained plotted values in an isolated export.

Member-role text is shared with the paper in `paper/team_contributions.tex`.
Confirm actual completed roles there before enabling the confirmation flag and
running `make submission-check`.
