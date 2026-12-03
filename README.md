# GPU-Accelerated Genetic Algorithms for Racing Line Optimization

This is the C++17/OpenMP/CUDA implementation workspace for the racing-line GA.
The final report sources are under `paper/`, and the original proposal is
archived under `paper/proposal/`. Both are included in this GitHub repository.
On the original server, `paper/` also retains its independent Overleaf Git
repository; that local Git metadata is not uploaded to GitHub.

## Clone and run

```bash
git clone https://github.com/Kuma0916/PP_Final.git
cd PP_Final
python3 scripts/fetch_tracks.py --verify
make cpu repair
make test
```

Linux, GCC/G++ with C++17/OpenMP, Make, and Python 3 are required. GPU builds
also need CUDA 12.8+ and a suitable NVIDIA GPU; the default CUDA target is
`sm_120` for the measured RTX 5090 / 5070 Ti. Override `NVCCFLAGS` when
building for another GPU architecture. See `docs/REPRODUCE_GPU.md` for the
current study and matched CPU/GPU commands.

On Ubuntu 24.04, install the basic build and Python environment tools first:

```bash
sudo apt update
sudo apt install build-essential python3-venv
```

## Dataset and recorded experiments

The three original track CSVs are included in `data/tracks/` (about 130 KB
total): Berlin 2018, Handling, and Modena 2019. A normal clone needs no extra
dataset download. The upstream LGPL-3.0 license is retained in
`data/tracks/LICENSE`; source URLs, pinned commit and SHA-256 hashes are in
`data/tracks/manifest.json`. See `data/tracks/README.md` for column definitions
and model details. Only track data are imported from TUM's repository.

To restore the data from the pinned upstream commit or verify the local copy:

```bash
python3 scripts/fetch_tracks.py
python3 scripts/fetch_tracks.py --verify
```

The downloader checks every file against the committed hashes before replacing
local data. The recorded experiment matrices, per-run results, controls and
validation evidence are also included under `results/`. CPU/GPU executables,
local compiler environments, generated document PDFs, preview images and
release ZIPs are generated locally and excluded from Git.

Paper and presentation sources are included. `make report slides` rebuilds
both PDFs after the TeX dependencies below are installed; generated PDFs stay
ignored. The presentation's native algorithm diagrams are under
`slides/diagrams/`.

For figures/statistical analysis, use Python 3.12 and the recorded dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-analysis.txt
```

## Reproduce the figures

After activating the environment above, run from the project root:

```bash
make figures
make figure FIG=3   # redraw just Figure 3
```

This builds the CPU tools and regenerates all seven figures in the current
final report under `paper/figures/`, plus `paper/extension_measurements.tex`,
from the committed raw measurements and saved controls. It needs no GPU or
CUDA installation. The analysis also re-evaluates saved paths on the CPU;
it does not run new timed GA searches. On the original system, a clean clone
with all seven figure PDFs deleted regenerated pixel-identical plots and
identical table macros using the pinned dependencies. Other font/rendering
environments may change appearance while retaining the same measured data.

See [`evaluation/README.md`](evaluation/README.md) for the package tree, data
structures and per-figure code map. `python3 -m evaluation.run --list` prints
the seven figure numbers, renderer paths and input dependencies.

To regenerate the retained proposal and historical-study figures as well:

```bash
make figures-all
```

Verify all retained figures and numeric summaries in an isolated committed
export, without changing the measurements in this checkout:

```bash
make reproduce-check
```

This rebuilds all 30 catalogued figures after deleting their exported PDFs,
checks their actual plot data/labels/error bars against a reviewed reference,
compares four table-macro files, four analysis summaries and the proposal
summary CSV, and runs data/provenance/feasibility audits. Results and logs are
written to the ignored `reproduction/` directory. No GPU is required.
The normal check never replaces its expected reference.

Recorded verification evidence is in
[`reproducibility/verification.json`](reproducibility/verification.json),
with isolated historical/current build smoke checks in
[`measurement_smoke.json`](reproducibility/measurement_smoke.json).

Each PDF also gets a `*.plot.json` containing its plotted series and diagram
geometry. See [figure-by-figure methods](docs/FIGURE_METHODS.md) for inputs,
formulas, seeds, intervals and representative-run selection. The
[experiment-generation guide](docs/EXPERIMENT_GENERATION.md) explains the raw
data and provides `prepare_experiment.py` to create isolated fresh-measurement
workspaces using the appropriate measured source snapshots.

Historical figures are kept separate from the corrected-model performance
claims. This command runs the current report analysis last to restore its
figures and table macros. See `docs/FIGURE_REPRODUCTION.md` for the figure
map, dependencies, verification, and instructions for fresh experiments.

With the TeX packages listed below installed, build the report:

```bash
make report
```

Fresh CPU/GPU timing experiments are a separate workflow requiring CUDA and
suitable hardware. Follow `docs/REPRODUCE_GPU.md`, archive existing result
directories before new measurements, and keep the new timings separate.
Different hardware, drivers, load and compiler versions change timing values;
the published speedups are measurements of the recorded machine.

## Final project (2026-11-29): start here

- Written report: `paper/final.pdf` (English ACM Sigconf, 9 pt).
- Presentation: `slides/presentation.pdf` (December 17, approximately 10 minutes).
- Current corrected-model evidence: `results/smooth_20261129/` — fixed-scale
  C2 reference geometry, 8,192-point search objectives, finer-grid validation,
  operator/control-count ablations and cold full-search comparisons.
- Initial systems evidence: `results/gpu_focus_20261129/` — GPU-resident evolution,
  690 complete searches, 180 batch configurations / 1,260 raw repeats, paired
  cold/warm comparisons, equal-time dense-objective quality, and second-GPU checks.
- Previous evidence: `results/final_20261128/` — 558 benchmark configurations,
  3,906 raw repetitions, 330 searches, dense validation/repair, and GPU profiling.
  Cross-GPU replication adds 144 configurations / 1,008 repeats on 5090 and 5070 Ti.
- Public data: three pinned TUM track CSVs under `data/tracks/`, with hashes/license.
- Reproduce and submit: `docs/REPRODUCE_GPU.md`, `docs/SUBMISSION_CHECKLIST.md`.
- Build: `make cpu cuda repair`, `make report slides`, `make release`.
- Course structure and page checks: `make documents-check`; final team
  attribution check: `make submission-check`. See `docs/COURSE_COMPLIANCE.md`.

The contribution checklist in the paper and last slide must be confirmed by
the authors before submission. No e-Campus upload has been made.
The October proposal/results below are retained as historical evidence.

The main new backend is `--backend cuda-resident`: fitness, minimum reduction,
selection, crossover, mutation, and elitism remain on the GPU. Population
buffers persist across generations. CPU/OpenMP comparisons use the same
per-child RNG/operators with `--shared-evolution`; OpenMP parallelizes both
fitness and breeding. `--warm-start` excludes setup and one unchanged-population
warm-up evaluation for every backend. Report cold and warm results separately.
`--backend cuda` retains the fitness-only offload for an implementation ablation.
Public-track import, adaptive speed propagation, and common dense repair are
shared by all versions. The earlier sample-major scratch ablation remains
available as `--backend cuda-soa`.

Use `--smooth-track` for the current public-track model. It fits a periodic
C2 reference at fixed 5 m knots, with a smooth positive offset scale; original
left/right width limits are preserved. Without this flag the program retains
the legacy Hermite reference for reproducing earlier measurements. Fine-grid
checks exposed that reference's curvature artifacts, so old lap-quality claims
are not pooled with corrected-model results. The original source revision is
preserved in `results/extension_20261129/source_snapshot/` and the v1 archives.

## LaTeX Workshop on this server

LaTeX Workshop uses its default `latexmk` / pdfLaTeX recipe. On this Ubuntu
server, install the system tools and ACM template dependencies with:

```bash
sudo apt update
sudo apt install latexmk texlive-latex-extra texlive-fonts-recommended texlive-fonts-extra texlive-science poppler-utils
```

In the Remote SSH VS Code window, open `paper/final.tex`, press
**Ctrl+Alt+B** to build, then **Ctrl+Alt+V** to view the PDF. Section and
figure fragments contain root-file comments pointing to `final.tex`.
To check the same toolchain from a terminal:

```bash
cd ~/PP_Final/paper
latexmk -pdf -synctex=1 -interaction=nonstopmode -halt-on-error final.tex
```

## Directory guide

```text
PP_Final/
  src/                  C++ GA, CPU/OpenMP evaluator, CUDA evaluator
  include/racing/       shared model data structures and backend interfaces
  tests/                analytical and randomized correctness tests
  scripts/              experiment runners, checks and compatibility CLIs
  evaluation/           data models, statistics and per-figure renderers
  data/tracks/          public track CSVs, pinned hashes and upstream license
  paper/                final report source, figures and references
    proposal/           original proposal, figures, references and supporting data
  slides/               presentation source/PDF and rehearsal prompts
  build/                CPU and CUDA executables generated by make
  results/              smooth_20261129 is current; earlier evidence retained
  docs/                 Chinese code guide and cleanup notes
  Makefile              build and test commands
  README.md             start here
```

Read `src/main.cpp::run_ga` first, then `src/model.cpp::evaluate_candidate_cpu`,
then `src/cuda_evaluator.cu::evaluate_kernel`, its best-reduction and breeding
kernels, and `include/racing/evolution.hpp`. The latter shares evolution logic
and per-child random streams between host and device.

`.latex/` is a retained local compiler environment on the original server and
is excluded from Git. Document builds use the system `latexmk` / pdfLaTeX
toolchain documented above.

## Original proposal milestone (October)

The original milestone implemented:

- a deterministic procedural closed track with left/right boundaries;
- periodic Catmull--Rom interpolation of 32 lateral-offset control points;
- dense boundary checks over the entire sampled path;
- a curvature-limited speed model with forward acceleration and backward
  braking propagation;
- serial CPU and OpenMP (private scratch, static scheduling) evaluators;
- a CUDA batch evaluator that assigns one candidate path to each GPU thread;
- CPU/CUDA agreement checks, reproducible seeds, CSV output, and timing that
  separates host-to-device, kernel, and device-to-host costs.

Geometry and curvature use double precision; chromosomes and speed propagation
use single precision. This prevents curvature noise when sampling densely.

## Build and test

CPU build (works with GCC 13):

```bash
make cpu
make test
./build/racing_ga --backend cpu --population 2048 --generations 80 --seed 42
OMP_NUM_THREADS=24 OMP_PROC_BIND=close OMP_PLACES=cores ./build/racing_ga --backend omp
```

CUDA build requires CUDA 12.8 or newer because the RTX 5090 has compute
capability 12.0 (`sm_120`):

```bash
make cuda NVCC=/path/to/nvcc
make test-cuda NVCC=/path/to/nvcc
make test-resident test-smooth NVCC=/path/to/nvcc
./build/racing_ga_cuda --backend cuda-resident --smooth-track --adaptive --track data/tracks/handling_track.csv --population 8192 --samples 8192 --generations 80 --seed 42 --output-prefix results/demo/handling
```

Evaluation-only benchmarks use a fixed population and report a checksum:

```bash
./build/racing_ga --benchmark --backend cpu --population 8192 --samples 256
./build/racing_ga_cuda --benchmark --backend cuda --population 8192 --samples 256
```

GA runs write `*.history.csv`, `*.controls.csv`, and `*.path.csv` under
`results/` by default. Fitness is minimized; an infeasible path receives a
large boundary penalty.

## Current machine status (verified 2026-11-29)

- GPUs: NVIDIA GeForce RTX 5090 (32 GB) and RTX 5070 Ti (16 GB), compute capability 12.0.
- Driver: 595.99.02.
- CPU: AMD Ryzen Threadripper 9960X, 24 cores / 48 hardware threads.
- Host compiler: GCC/G++ 13.3.0.
- CUDA 13.1 (V13.1.115): `/usr/local/cuda/bin/nvcc`, native `sm_120` verified.

The driver-reported CUDA version is the maximum driver compatibility level;
it does not mean the CUDA compiler is installed.

## Historical proposal results

The authoritative preliminary study is `results/study_20261023_v2/`.
It contains 108 configurations (7 timed repetitions after warm-up), nine GA
runs, metadata/source hashes, and dense feasibility checks. Superseded studies
and exploratory outputs were removed from the active workspace during cleanup.

At population 2,048 and 256 samples, medians across three seeds were 111.26 ms
for serial CPU, 4.94 ms for 24-thread OpenMP, and 2.89 ms for CUDA, including
per-evaluation transfers and synchronization. CUDA evaluation speedup is 38.5x
over serial. For 60-generation, 1,024-population runs, median complete GA time
including initialization was 3,388 ms / 170 ms / 379 ms respectively. CUDA's
startup cost and population size matter; kernel speedup is not full GA speedup.

Correctness checks include an analytical circle, 73 random paths, loop-seam
speed constraints, propagation convergence, dense centerline stability, exact
OpenMP agreement, CPU/CUDA agreement through 4,096 samples, CPU address/undefined
behavior sanitizers, and CUDA Compute Sanitizer (zero errors).

Reproduce the study and figures:

```bash
make cpu cuda test test-cuda
python3 scripts/run_study.py
python3 scripts/analyze_study.py
```

Re-evaluate a saved chromosome at higher resolution:

```bash
./build/racing_ga --validate-controls results/study_20261023_v2/cuda_seed42.controls.csv --samples 4096
```

The English ACM proposal is `paper/proposal/proposal.tex`.
For the final report in the document repository, select `final.tex` as the
Overleaf main document. For a standalone proposal project, upload the contents
of `paper/proposal/` and select `proposal.tex`. The original template is retained.
See `PROPOSAL_BUILD.md` there for compilation instructions.
The original authors' names and university emails are restored in the proposal.

The canonical PDF is `paper/proposal/proposal.pdf`; no extra PDF
copy is kept at the project root. If archives are needed, run
`python3 scripts/package_submission.py`. This creates both ZIPs
under `dist/`, so generated packages do not clutter the project root.

## Scope and remaining extensions

The GPU-focused study adds custom device-resident evolution, a stronger shared
OpenMP baseline, ten paired seeds, population and search-length scaling,
explicit cold/warm timing, equal-time dense quality, and second-card replication.
The previous study supplies CPU thread scaling, layout/convergence ablations,
profiling, and resolution sensitivity. Warp-cooperative evaluation, transfer
overlap, and distributed multi-GPU evolution remain future extensions.

The current model uses independent lateral/longitudinal limits and sampled
boundary checks. It is an offline simplified model, not a real vehicle controller
or a continuous-curve feasibility proof.
