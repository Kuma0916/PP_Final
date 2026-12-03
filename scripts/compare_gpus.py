#!/usr/bin/env python3
"""Replicate selected batch cases independently on each available GPU."""
from pathlib import Path
import os,subprocess,itertools,csv,json,random
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/final_20261128/cross_gpu';OUT.mkdir(exist_ok=True)
cases=list(itertools.product([0,1],['berlin_2018','handling_track','modena_2019'],
                             [2048,8192],[256,1024],['cuda','cuda-soa'],[17,42,91]))
random.Random(20261128).shuffle(cases);rows=[]
for i,(gpu,t,p,n,b,seed) in enumerate(cases):
    prefix=OUT/f'gpu{gpu}_{t}_p{p}_n{n}_{b}_s{seed}'
    cmd=['./build/racing_ga_cuda','--benchmark','--adaptive','--track',f'data/tracks/{t}.csv',
         '--population',str(p),'--samples',str(n),'--backend',b,'--seed',str(seed),
         '--repetitions','7','--output-prefix',str(prefix)]
    result=subprocess.run(cmd,cwd=ROOT,env=dict(os.environ,CUDA_VISIBLE_DEVICES=str(gpu)),text=True,capture_output=True,check=True)
    row=dict(x.split('=',1) for x in result.stdout.strip().split() if '=' in x)
    row.update(gpu=gpu,track=t,seed=seed);rows.append(row)
    with (OUT/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    if i%24==0:print('CROSS_GPU',i+1,'/',len(cases),flush=True)
(OUT/'metadata.json').write_text(json.dumps({'design':'independent single-GPU replication, not a multi-GPU optimizer','configurations':len(rows)},indent=2))
print('CROSS_GPU_COMPLETE',len(rows),flush=True)
