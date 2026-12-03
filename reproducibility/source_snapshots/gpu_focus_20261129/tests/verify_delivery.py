#!/usr/bin/env python3
"""Verify data hashes, raw timing counts, and every delivered dense chromosome."""
from pathlib import Path
import csv,json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/final_20261128'
manifest=json.loads((ROOT/'data/tracks/manifest.json').read_text())
for r in manifest['files']:
    assert hashlib.sha256((ROOT/'data/tracks'/r['name']).read_bytes()).hexdigest()==r['sha256']
bench=list(csv.DictReader((DATA/'benchmarks.csv').open()));assert len(bench)==558
assert sum(len(list(csv.DictReader((ROOT/r['raw']).open()))) for r in bench)==3906
cross=list(csv.DictReader((DATA/'cross_gpu/summary.csv').open()));assert len(cross)==144
cross_raw=list((DATA/'cross_gpu').glob('*.timings.csv'))
assert len(cross_raw)==144
assert sum(len(list(csv.DictReader(p.open()))) for p in cross_raw)==1008
rows=[]
for csvname,folder in [('repaired.csv','repaired'),('resolution.csv','resolution')]:
    for r in csv.DictReader((DATA/csvname).open()):
        if folder=='repaired':name=f'{r["mode"]}_{r["track"]}_s{r["seed"]}_{r["backend"]}'
        else:name=f'{r["track"]}_{r["seed"]}_{r["method"]}.repaired'
        cmd=['./build/racing_ga','--track',f'data/tracks/{r["track"]}.csv','--validate-controls',
             str(DATA/folder/(name+'.controls.csv')),'--samples','4096','--passes','64']
        p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,check=True)
        v=dict(s.split('=',1) for s in p.stdout.strip().split() if '=' in s)
        assert abs(float(v['lap_seconds'])-float(r['lap_seconds']))<1e-4
        v.update(source=csvname,name=name);rows.append(v)
(DATA/'delivery_validation.json').write_text(json.dumps(rows,indent=2))
print('DELIVERY_CHECK_PASS tracks_hashes=4 primary_repeats=3906 cross_GPU_repeats=1008 dense_paths=',len(rows))
