# Racing Line Optimization — Project Proposal

This subfolder preserves the original proposal. The document Git repository
is its parent `paper/`; the current final report is [`../final.tex`](../final.tex).

[Read the three-page English ACM proposal](proposal.pdf).

This repository contains the **project proposal**, not the final project report.
The preliminary implementation compares serial C++, OpenMP, and a custom CUDA
fitness kernel for a genetic algorithm on one procedural track. Public-track
experiments and further CUDA optimizations are planned work.

## Open in Overleaf

1. For a standalone proposal project, upload this subfolder's contents.
2. Set **Main document** to `proposal.tex`.
3. Select **pdfLaTeX** and compile.
4. Verify the three authors' existing names and university email addresses.

`sigconf.tex` preserves the imported template and its existing author details;
`README.txt` contains the ACM template instructions. The
proposal uses `acmart.cls`, `ACM-Reference-Format.bst`, `references.bib`,
`measurements.tex`, and the three PDFs under `figures/`.

## Contents and evidence

- `proposal.tex`: motivation, model, architecture, research questions, actual
  preliminary results, planned experiments, related work, and timetable.
- `measurements.tex`: numbers generated from the corrected October 23 study.
- `figures/`: architecture, evaluation timing, and racing-line/convergence plots.
- `references.bib`: cited literature and software references.
- `data/`: supporting benchmark and full-GA timing tables.
- `PROPOSAL_BUILD.md`: local build and source-data provenance.

The reported study includes 108 configurations, seven timed repetitions after
warm-up per configuration, and nine complete GA searches. Geometry uses double
precision. Timing distinguishes batch evaluation from complete search including
initialization; the latter can favor OpenMP for small workloads.

The TUM repository is currently a reference only. Its public track data and
reference trajectories are planned inputs/baselines. The GA, CUDA fitness
kernel, OpenMP work distribution, and synchronization are implemented in the
project rather than supplied by a pre-parallelized optimization library.

Build instructions are in [PROPOSAL_BUILD.md](PROPOSAL_BUILD.md). For the final
report in the parent document repository, select `final.tex` as its main file.
