# Final report

This folder is the document Git repository root. The current final report
is `final.tex`; the original proposal and its own figures, references,
supporting data, and template are under [`proposal/`](proposal/README.md).
For the final report in Overleaf, choose **Main document: `final.tex`**.

Git tracks the report/proposal sources, required PDF figures and build settings.
Generated document PDFs, LaTeX intermediates, PNG previews, unused historical
fragments, and the proposal's supplementary data/template examples are ignored.
Those files can remain locally. When adding a new figure, update the figure
exceptions in `.gitignore` so its source asset is included in Overleaf.

Main document: `final.tex`; output: `final.pdf`. English ACM Sigconf, 9 pt,
an abstract under 100 words. The current report focuses on November 29
GPU-resident evolution and complete-search scaling. November 28 measurements
are a separate historical ablation/scaling study, not pooled with new timings.

```bash
cd ~/PP_Final
make report
# Original proposal:
make proposal
```

For Overleaf, upload the contents of this folder and select `final.tex` as the
main document with pdfLaTeX. Keep `gpu_methods.tex`, `gpu_results.tex`,
`application_results.tex`,
`extension_measurements.tex`, `figures/`,
`references.bib`, `acmart.cls`, and `ACM-Reference-Format.bst` together.

Each final-report figure has its own `figures/<name>.tex` file beside the PDF
asset. Edit that file to adjust the float placement (`[t]`), width, caption,
accessibility description or label. The section files retain an `\input` at
the figure's original location, so the figure's order in the discussion stays
easy to control. Graphics paths inside the fragments are relative to `paper/`.
For example, `figures/resident_pipeline.tex` controls the architecture figure.
The source packager follows these inputs and includes both the TeX fragments
and their PDF assets.

The member-contribution section is an explicitly marked checklist requiring
the authors' verification. No unverified responsibilities are presented as
historical facts. Replace that paragraph and list with actual contributions
before submitting to e-Campus.

Current corrected-model data are under `results/smooth_20261129/` in the
implementation workspace. `scripts/analyze_extension.py --smooth` regenerates
paper figures/table values, including the geometry diagnosis and final
32,768-point deliveries. `results/gpu_focus_20261129/` and
`results/extension_20261129/` retain original-reference systems evidence.
Their lap quality is not pooled with the corrected model. The archived
source snapshot reproduces the pre-correction geometry.
The current folder-layout source ZIP has suffix `_20261203.zip`.
The earlier expanded snapshot remains in `_20261129_v2.zip`, and the original
five-page snapshot in `_20261129.zip`. Those archives retain their historical
folder layouts. Earlier figures remain as archival assets and are not
included in the current paper.
No document has been submitted to e-Campus by this agent.
