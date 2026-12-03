#!/usr/bin/env python3
"""Validate every GPU-follow-up delivery and preserve paired-protocol checks."""
from pathlib import Path
import csv,json,subprocess
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/gpu_focus_20261129'
assert (DATA/'COMPLETE').exists()
rows=list(csv.DictReader((DATA/'searches.csv').open()));repaired=list(csv.DictReader((DATA/'repaired.csv').open()))
assert len(rows)==690 and len(repaired)==690
assert all(r['shared_evolution']=='1' for r in rows)
for r in rows:
    if r['budget']=='0':assert int(r['evaluated'])==int(r['population'])*(int(r['requested_generations'])+1)
bench=list(csv.DictReader((DATA/'benchmarks.csv').open()));assert len(bench)==180
assert sum(len(list(csv.DictReader((ROOT/r['raw']).open()))) for r in bench)==1260
out=[]
for r in repaired:
    cmd=['./build/racing_ga','--track',f'data/tracks/{r["track"]}.csv','--validate-controls',
         str(DATA/'repaired'/(r['name']+'.controls.csv')),'--samples','4096','--passes','64']
    p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,check=True)
    v=dict(s.split('=',1) for s in p.stdout.strip().split() if '=' in s)
    assert abs(float(v['lap_seconds'])-float(r['lap_seconds']))<1e-4
    v.update(name=r['name']);out.append(v)
(DATA/'delivery_validation.json').write_text(json.dumps(out,indent=2))
print('GPU_FOCUS_CHECK_PASS searches=690 raw_repeats=1260 dense_paths=',len(out))
