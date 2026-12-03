#!/usr/bin/env python3
"""Apply identical dense repair to every search result; preserve raw failures."""
from pathlib import Path
import subprocess,csv,json,hashlib
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/final_20261128'
assert (DATA/'COMPLETE').exists()
search=list(csv.DictReader((DATA/'searches.csv').open()));rows=[]
for r in search:
    name=Path(r['output_prefix']).name;output=DATA/'repaired'/name
    cmd=['./build/repair',f'data/tracks/{r["track"]}.csv',str(DATA/'search'/(name+'.controls.csv')),str(output)]
    if r['mode']=='fixed' and r['seed']=='42' and r['backend']=='cuda-soa':cmd+=['save-path']
    p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,check=True)
    row=dict(x.split('=',1) for x in p.stdout.strip().split() if '=' in x)
    row.update(track=r['track'],seed=r['seed'],backend=r['backend'],mode=r['mode'],
               search_ms=r['ga_wall_ms'],delivered_ms=float(r['ga_wall_ms'])+float(row['repair_ms']))
    rows.append(row)
with (DATA/'repaired.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(DATA/'postprocess_metadata.json').write_text(json.dumps({'method':'common dense radial scaling toward centerline; 4096 samples; 64 sweep pairs',
    'repair_source_sha256':hashlib.sha256((ROOT/'src/repair.cpp').read_bytes()).hexdigest()},indent=2))
print('REPAIR_COMPLETE',len(rows),'paths; scaled',sum(float(r['scale'])<1 for r in rows))
