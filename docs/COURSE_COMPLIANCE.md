# Course requirements and document map

Checked against [the course project page](https://nycu-sslab.github.io/PP-f26/project/)
on December 3, 2026, especially final-report Section 3 and presentation Section 4.1.
The report uses ACM Sigconf, 9-point body text; its build must remain within
4–8 pages and its abstract within 100 words. The talk targets 10 minutes with
3 minutes for questions. PDF is an accepted presentation format.

## Final report

| Required component | Source location |
| --- | --- |
| Title, participants, abstract | `paper/final.tex` |
| Introduction and motivation | `paper/sections/introduction.tex` |
| Proposed solution / application and GA workflow | `paper/sections/proposed_solution.tex` |
| Parallel implementation and design decisions | `paper/sections/parallelization.tex` |
| Experimental methodology | `paper/sections/methodology.tex` |
| Quantitative results and interpretation | `paper/sections/results_performance.tex`, `results_quality.tex` |
| Related-work comparisons | `paper/sections/related_work.tex` |
| Individual contributions | `paper/sections/member_contributions.tex`, shared role macros |
| Conclusions, limitations and future work | `paper/sections/conclusions.tex` |
| References | `paper/references.bib`, rendered from `final.tex` |

The parallelization section describes candidate/child decomposition, read/write
ownership, custom tile/global reduction, deterministic tie-breaking, per-child
RNG streams, ordered speed sweeps, double buffers, launch ordering, scalar
synchronization, scratch capacity and work variation. It contains design and
algorithm descriptions rather than implementation listings.

## Presentation Section 4.1

| Course component | Slides |
| --- | --- |
| Title and team | 1 |
| Motivation | 2 |
| Problem statement | 3 |
| Changes since proposal | 4 |
| Proposed algorithm | 5 |
| How parallelization is done and why | 6–8 |
| Parallel-programming challenges | 9 |
| Platform, metrics, baselines and evaluation | 10–13 |
| Related work and comparison | 14 |
| Actual contributions | 15 |
| Conclusion | 16 |

The deck focuses on independent candidate evaluation, global-best reduction,
parallel offspring creation and their dependencies. The evaluation connects
speedup/workload scaling and communication cost to those decisions. Current
per-SM load balance is not presented as a measured metric. Native algorithm
figures are in `slides/diagrams/`; data plots come from `evaluation/`.
Rehearsal timings/cues are in `slides/REHEARSAL.md`, not a script to read aloud.

## Build and check

```bash
# In addition to the TeX packages listed in README.md:
sudo apt install poppler-utils
make documents-check
```

The check recursively resolves TeX inputs, checks sections/order, participants,
class options, abstract length, actual PDF page counts, slide frame counts,
resolved citations/references and horizontal overflows. Results are written to
`reproduction/documents-check.json`. Visual review and rehearsal are still
required; a heading check cannot judge an explanation or speaking time.

## Actual member roles

The previous role allocation was a proposal, not verified historical work.
`paper/team_contributions.tex` is shared by both documents. The authors must
check/correct those roles and set the confirmation flag after confirming the
completed work. Until then both documents display the pending status and the
normal document check reports a draft. The stricter check rejects it:

```bash
make submission-check
```

This is an unresolved factual input, not a fabricated attribution. Once roles
are confirmed, the same source updates both outputs.

Slides are due the night before the team's December 17 presentation; final
report/code are due December 28. Git pushes and generated ZIPs do not submit
anything to e-Campus.
