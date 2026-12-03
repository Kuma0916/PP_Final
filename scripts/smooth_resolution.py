#!/usr/bin/env python3
"""Native-resident objective-grid tradeoff, uniformly delivered at 32k points."""
from pathlib import Path
import csv,itertools,json,os,subprocess,hashlib,random,sys
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/smooth_20261129'
assert (DATA/'COMPLETE').exists()
meta=json.loads((DATA/'metadata.json').read_text())
assert hashlib.sha256((ROOT/'build/racing_ga_cuda').read_bytes()).hexdigest()==meta['binaries']['racing_ga_cuda']
env=dict(os.environ,CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='24',OMP_PLACES='cores',OMP_PROC_BIND='close')
def run(cmd):
    p=subprocess.run(cmd,cwd=ROOT,env=env,text=True,capture_output=True,check=True)
    return dict(x.split('=',1) for x in p.stdout.split() if '=' in x)
followup='--controls-followup' in sys.argv
cases=([('handling_track',8192,s) for s in [17,42,91]] if followup else
       list(itertools.product(['berlin_2018','handling_track','modena_2019'],[2048,4096,8192],[17,42,91])))
random.Random(2026112904).shuffle(cases);rows=[]
for t,n,s in cases:
    prefix=DATA/('controls_followup' if followup else 'resolution')/f'{t}_n{n}_s{s}';cache=prefix.with_suffix('.json')
    if cache.exists():r=json.loads(cache.read_text())
    else:
        backend=(['./build/racing_experiments_cuda','--study','operators','--mode','ga','--controls','64'] if followup else
                 ['./build/racing_ga_cuda','--adaptive','--shared-evolution','--backend','cuda-resident'])
        r=run(backend+['--smooth-track','--track',f'data/tracks/{t}.csv','--population','8192','--samples',str(n),'--generations','320' if followup else '80',
            '--seed',str(s),'--output-prefix',str(prefix)])
        repair=run(['./build/repair',f'data/tracks/{t}.csv',str(prefix)+'.controls.csv',str(prefix)+'.repaired','--smooth-track','--samples','32768'])
        v=run(['./build/racing_ga','--smooth-track','--controls','64' if followup else '32','--track',f'data/tracks/{t}.csv',
            '--validate-controls',str(prefix)+'.repaired.controls.csv','--samples','32768','--passes','64'])
        r.update(repair);r.update(v,track=t,search_samples=n,seed=s,gpu=0);cache.write_text(json.dumps(r,indent=2))
    rows.append(r)
    if followup:
        original=DATA/'search'/f'operators_handling_track_p8192_k64_ga_s{s}_g80.history.csv'
        a=list(csv.DictReader(original.open()));b=list(csv.DictReader(prefix.with_suffix('.history.csv').open()))
        assert [x['best_fitness'] for x in a]==[x['best_fitness'] for x in b[:81]]
with (DATA/('controls_followup.csv' if followup else 'objective_resolution.csv')).open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
print('CONTROL_FOLLOWUP_PASS searches=3 matched_history_prefixes=3' if followup else 'NATIVE_RESIDENT_RESOLUTION_PASS searches=27 uniform_32768_grid_deliveries=27')
