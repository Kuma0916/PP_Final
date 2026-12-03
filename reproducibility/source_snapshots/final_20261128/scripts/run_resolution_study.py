#!/usr/bin/env python3
"""Dense-objective sensitivity: same GA/random budgets, evaluate at 4096 samples."""
from pathlib import Path
import subprocess,os,csv,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/final_20261128';rows=[]
env=dict(os.environ,CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='24',OMP_PROC_BIND='close',OMP_PLACES='cores')
seeds=[17,42,91,123,2026,7,314,2718,99,1001]
for track in ['berlin_2018','handling_track','modena_2019']:
    for seed in seeds:
        for method in ['ga','random']:
            prefix=OUT/'resolution'/f'{track}_{seed}_{method}';cache=prefix.with_suffix('.json')
            if cache.exists():row=json.loads(cache.read_text())
            else:
                cmd=['./build/racing_ga_cuda','--adaptive','--backend','cuda-soa','--track',f'data/tracks/{track}.csv',
                     '--population','1024','--samples','4096','--generations','80','--seed',str(seed),'--output-prefix',str(prefix)]
                if method=='random':cmd+=['--random-search']
                p=subprocess.run(cmd,cwd=ROOT,env=env,text=True,capture_output=True,check=True)
                row=dict(x.split('=',1) for x in p.stdout.strip().split() if '=' in x)
                repaired=OUT/'resolution'/(prefix.name+'.repaired')
                cmd=['./build/repair',f'data/tracks/{track}.csv',str(prefix)+'.controls.csv',str(repaired)]
                if seed==42 and method=='ga':cmd+=['save-path']
                p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,check=True)
                row.update(dict(x.split('=',1) for x in p.stdout.strip().split() if '=' in x))
                row.update(track=track,seed=seed,method=method)
                cache.write_text(json.dumps(row))
            rows.append(row)
            with (OUT/'resolution.csv').open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        print('RESOLUTION',track,seed,flush=True)
print('RESOLUTION_STUDY_COMPLETE',len(rows),flush=True)
