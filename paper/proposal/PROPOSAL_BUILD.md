# Proposal

For a standalone proposal project, upload this subfolder's contents and set
the Overleaf **Main document** to `proposal.tex`. The parent document project
uses `final.tex` for the final report. The original `sigconf.tex`
is preserved as imported, including the authors' existing names and email
addresses. Those details are also retained in `proposal.tex`.
Use the pdfLaTeX compiler in Overleaf.

Build locally with a standard TeX Live installation:

```sh
cd ~/PP/paper/proposal
latexmk -pdf proposal.tex
```

Or use the project-local Tectonic environment from this directory:

```sh
../../.latex/bin/tectonic --keep-logs proposal.tex
```

The paper uses the cloned `acmart.cls` and ACM bibliography style without changing
their typography. Verify the existing three author names and university emails
before submission. The course proposal instructions require participants but do
not explicitly require student IDs or email addresses in the document.
The document Git repository is rooted at the parent `paper/` folder and now
contains both the final report and this original proposal. Inspect its actual
configured remote with `git -C .. remote -v`.

Figures and `measurements.tex` were generated in the companion implementation
workspace (`/home/pxshao/PP`) by `scripts/analyze_study.py`, using
`results/study_20261023_v2/`. That implementation is separate from this proposal
folder. The local `data/` directory contains the benchmark and GA tables
supporting the numerical claims. The paper distinguishes measured prototype
results from planned final-project experiments.
