#!/usr/bin/env python3
"""Package source, pinned data, all measurements, report and presentation."""
from pathlib import Path
import hashlib,json,zipfile,re,csv
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'dist';OUT.mkdir(exist_ok=True)
for p in ['paper/final.pdf','slides/presentation.pdf','results/gpu_focus_20261129/analysis.json',
          'results/gpu_focus_20261129/delivery_validation.json',
          'results/extension_20261129/analysis.json','results/extension_20261129/delivery_validation.json',
          'results/smooth_20261129/analysis.json','results/smooth_20261129/delivery_validation.json']:
    assert (ROOT/p).is_file(),f'missing {p}'
files=[]
for directory in ['src','include','tests','scripts','evaluation','docs','data','paper','slides','reproducibility',
                  'results/smooth_20261129','results/extension_20261129','results/gpu_focus_20261129','results/final_20261128',
                  'results/study_20261023_v2']:
    for p in (ROOT/directory).rglob('*'):
        rel=p.relative_to(ROOT)
        if p.is_file() and not any(s in rel.parts for s in ['.git','__pycache__','.vscode','.idea']) and p.suffix not in ['.pyc','.png','.aux','.blg','.log','.out','.bbl','.fls','.fdb_latexmk','.nav','.snm','.toc','.vrb'] and not p.name.endswith(('.plot.json','.synctex.gz')):
            files.append(p)
# Keep measurement logs, which are evidence; exclude only TeX/compiler logs above.
for directory in ['results/smooth_20261129','results/extension_20261129','results/gpu_focus_20261129','results/final_20261128','results/study_20261023_v2']:
    files += list((ROOT/directory).glob('*.log'))
files += [ROOT/p for p in ['Makefile','README.md','.gitignore','results/README.md','requirements-analysis.txt']]
files=sorted(set(files))
manifest={'date':'2026-12-03','revision':'paper-layout','files':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
          'note':'No binary executables, credentials, Git metadata, or compiler environments are bundled. Team contributions require author confirmation.'}
(OUT/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
def pack(name,paths,base):
    with zipfile.ZipFile(OUT/name,'w',zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.relative_to(base))
    with zipfile.ZipFile(OUT/name) as z:assert z.testzip() is None
    print(name,len(paths),'files',(OUT/name).stat().st_size,'bytes')
with zipfile.ZipFile(OUT/'project_final_20261203.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.relative_to(ROOT))
    z.write(OUT/'MANIFEST.json','MANIFEST.json')
with zipfile.ZipFile(OUT/'project_final_20261203.zip') as z:assert z.testzip() is None
# Compact editing archives include only the figures actually used by this revision.
report_sources={ROOT/'paper'/p for p in ['final.tex','references.bib','acmart.cls','ACM-Reference-Format.bst','README.md','.latexmkrc','.gitignore']}
document_root=ROOT/'paper'
def document_file(name,parent,tex=False):
    path=Path(name)
    if tex and not path.suffix:path=path.with_suffix('.tex')
    # LaTeX paths are relative to the main document's working directory,
    # including graphics referenced inside figures/*.tex fragments.
    for base in [document_root,parent]:
        candidate=(base/path).resolve()
        if candidate.is_file():return candidate
    raise FileNotFoundError(f'missing document dependency: {name}')
pending=[ROOT/'paper/final.tex'];visited=set()
while pending:
    p=pending.pop()
    if p in visited:continue
    visited.add(p);source=p.read_text()
    for name in re.findall(r'\\(?:input|include)\{([^}]+)\}',source):
        child=document_file(name,p.parent,tex=True)
        report_sources.add(child);pending.append(child)
    report_sources.update(document_file(name,p.parent) for name in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',source))
pack('report_source_20261203.zip',sorted(report_sources),ROOT/'paper')
# Follow slide inputs too: native TikZ diagrams and shared paper macros.
slide_sources={ROOT/'slides/presentation.tex',ROOT/'slides/REHEARSAL.md'}
slide_root=ROOT/'slides'
pending=[ROOT/'slides/presentation.tex'];visited=set()
while pending:
    p=pending.pop()
    if p in visited:continue
    visited.add(p);source=p.read_text()
    for name in re.findall(r'\\(?:input|include)\{([^}]+)\}',source):
        path=Path(name)
        if not path.suffix:path=path.with_suffix('.tex')
        candidates=[(slide_root/path).resolve(),(p.parent/path).resolve()]
        child=next((path for path in candidates if path.is_file()),None)
        if child is None:raise FileNotFoundError(name)
        slide_sources.add(child);pending.append(child)
    slide_sources.update((slide_root/name).resolve() for name in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',source))
pack('slides_source_20261203.zip',sorted(slide_sources),ROOT)
print('project_final_20261203.zip',len(files)+1,'files',(OUT/'project_final_20261203.zip').stat().st_size,'bytes')
