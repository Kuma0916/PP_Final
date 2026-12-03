#!/usr/bin/env python3
"""Package proposal sources without git metadata or local tool installations."""
from pathlib import Path
import argparse
import zipfile

root=Path(__file__).resolve().parents[1]
paper=root/'paper/proposal'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir', type=Path, default=root/'dist',
                    help='archive output directory (default: PP_Final/dist)')
output=parser.parse_args().output_dir.resolve()
output.mkdir(parents=True, exist_ok=True)
sources=['proposal.tex','references.bib','measurements.tex','acmart.cls',
         'ACM-Reference-Format.bst','PROPOSAL_BUILD.md','README.md','README.txt',
         '.latexmkrc','.gitignore']
files=([paper/f for f in sources]+list((paper/'figures').glob('*.pdf'))+
       [p for p in (paper/'data').iterdir() if p.is_file()])
with zipfile.ZipFile(output/'proposal_source_20261023.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files: z.write(f,f.relative_to(paper))
with zipfile.ZipFile(output/'project_snapshot_20261023.zip','w',zipfile.ZIP_DEFLATED) as z:
    for folder in ['src','include','tests','scripts','docs','results/study_20261023_v2']:
        for f in (root/folder).rglob('*'):
            if f.is_file() and '__pycache__' not in f.parts:
                z.write(f,f.relative_to(root))
    for f in files+[paper/'proposal.pdf']:
        z.write(f,f.relative_to(root))
    for name in ['Makefile','README.md','.gitignore','results/README.md']:
        z.write(root/name,name)
for name in ['proposal_source_20261023.zip','project_snapshot_20261023.zip']:
    with zipfile.ZipFile(output/name) as z:
        assert z.testzip() is None
        print(output/name,len(z.namelist()),'files', (output/name).stat().st_size,'bytes')
