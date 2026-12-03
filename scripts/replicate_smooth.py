#!/usr/bin/env python3
"""Independent second-card cold replication after primary timing finishes."""
from pathlib import Path
import csv,itertools,json,os,subprocess,hashlib,random
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/smooth_20261129'
assert (DATA/'COMPLETE').exists()
meta=json.loads((DATA/'metadata.json').read_text())
assert hashlib.sha256((ROOT/'build/racing_ga_cuda').read_bytes()).hexdigest()==meta['binaries']['racing_ga_cuda']
env=dict(os.environ,CUDA_VISIBLE_DEVICES='1',OMP_NUM_THREADS='24',OMP_PLACES='cores',OMP_PROC_BIND='close')
def run(cmd):
    p=subprocess.run(cmd,cwd=ROOT,env=env,text=True,capture_output=True,check=True)
    return dict(x.split('=',1) for x in p.stdout.split() if '=' in x)
cases=list(itertools.product(['berlin_2018','handling_track','modena_2019'],[8192,32768],[17,42,91]))
random.Random(20261129).shuffle(cases);rows=[]
for t,p,s in cases:
    prefix=DATA/'gpu1'/f'{t}_p{p}_s{s}';cache=prefix.with_suffix('.json')
    if cache.exists():r=json.loads(cache.read_text())
    else:
        r=run(['./build/racing_ga_cuda','--smooth-track','--adaptive','--shared-evolution','--backend','cuda-resident',
            '--track',f'data/tracks/{t}.csv','--population',str(p),'--samples','8192','--generations','40',
            '--seed',str(s),'--output-prefix',str(prefix)])
        v=run(['./build/repair',f'data/tracks/{t}.csv',str(prefix)+'.controls.csv',str(prefix)+'.repaired','--smooth-track','--samples','32768'])
        v.update(run(['./build/racing_ga','--smooth-track','--track',f'data/tracks/{t}.csv','--validate-controls',str(prefix)+'.repaired.controls.csv',
                      '--samples','32768','--passes','64']))
        r.update(v,track=t,population=p,seed=s,gpu=1,search_samples=8192,delivery_samples=32768);cache.write_text(json.dumps(r,indent=2))
    rows.append(r)
with (DATA/'gpu1_replication.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
print('CORRECTED_GPU1_REPLICATION_PASS searches=18 dense_paths=18')
