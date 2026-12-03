#!/usr/bin/env python3
"""GPU-focused follow-up with matched fully-parallel OpenMP evolution."""
from pathlib import Path
import csv,json,os,itertools,subprocess,random,hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/gpu_focus_20261129';OUT.mkdir(parents=True,exist_ok=True)
TRACKS=['berlin_2018','handling_track','modena_2019'];SEEDS=[17,42,91,123,2026,7,314,2718,99,1001]
BASE=dict(os.environ,OMP_NUM_THREADS='24',OMP_PROC_BIND='close',OMP_PLACES='cores')
BIN='./build/racing_ga_cuda'
def run(cmd,gpu=0,ok=True):
    p=subprocess.run(cmd,cwd=ROOT,env=dict(BASE,CUDA_VISIBLE_DEVICES=str(gpu)),capture_output=True,text=True)
    if ok and p.returncode:raise RuntimeError(' '.join(cmd)+'\n'+p.stdout+p.stderr)
    return p
def fields(s):return dict(x.split('=',1) for x in s.strip().split() if '=' in x)
def table(name,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
meta={'date':'2026-11-29','design':'shared per-child RNG/operators; OpenMP parallel fitness and breeding; cold and one-evaluation warm scenarios',
      'gpu':run(['nvidia-smi','--query-gpu=index,name,uuid,driver_version','--format=csv']).stdout,
      'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for d in ['src','include','tests'] for p in (ROOT/d).rglob('*') if p.is_file()},
      'binary_sha256':hashlib.sha256((ROOT/'build/racing_ga_cuda').read_bytes()).hexdigest(),
      'environment':{k:BASE[k] for k in ['OMP_NUM_THREADS','OMP_PROC_BIND','OMP_PLACES']}}
mp=OUT/'metadata.json'
if mp.exists():
    old=json.loads(mp.read_text())
    if old['binary_sha256']!=meta['binary_sha256']:raise RuntimeError('Binary changed; use a new result directory')
else:mp.write_text(json.dumps(meta,indent=2))

cases=list(itertools.product(TRACKS,[1024,8192,32768,65536],[256,1024],['omp','cuda'],SEEDS[:3]))
cases += list(itertools.product(TRACKS,[1024,8192],[256,1024],['cpu'],SEEDS[:3]))
random.Random(20261129).shuffle(cases);rows=[]
for i,(track,pop,n,backend,seed) in enumerate(cases):
    prefix=OUT/'timings'/f'{track}_{pop}_{n}_{backend}_{seed}';cache=prefix.with_suffix('.json')
    if cache.exists():r=json.loads(cache.read_text())
    else:
        cmd=[BIN,'--benchmark','--adaptive','--backend',backend,'--track',f'data/tracks/{track}.csv',
             '--population',str(pop),'--samples',str(n),'--seed',str(seed),'--repetitions','7','--output-prefix',str(prefix)]
        r=fields(run(cmd).stdout);r.update(track=track,seed=seed,raw=str(prefix.relative_to(ROOT))+'.timings.csv')
        cache.write_text(json.dumps(r))
    rows.append(r);table('benchmarks.csv',rows)
    if i%18==0:print('GPU_FOCUS_BENCH',i+1,'/',len(cases),flush=True)

# (track,population,samples,generations,seed,backend,warm,gpu,group,budget)
cases=[(t,p,1024,80,s,b,w,0,'population',0) for t,p,s,b,w in
       itertools.product(TRACKS,[1024,8192,32768],SEEDS,['omp','cuda','cuda-resident'],[0,1])]
cases += [('berlin_2018',8192,1024,g,s,b,w,0,'length',0) for g,s,b,w in
          itertools.product([20,320],SEEDS[:3],['omp','cuda','cuda-resident'],[0,1])]
cases += [(t,8192,4096,100000,s,b,0,0,'budget',2) for t,s,b in
          itertools.product(TRACKS,SEEDS,['omp','cuda-resident'])]
cases += [(t,p,1024,80,s,'cuda-resident',w,1,'gpu-replication',0) for t,p,s,w in
          itertools.product(TRACKS,[8192,32768],SEEDS[:3],[0,1])]
cases += [(t,1024,1024,80,s,'cpu',w,0,'serial-reference',0) for t,s,w in
          itertools.product(TRACKS,SEEDS[:3],[0,1])]
random.Random(29112026).shuffle(cases);rows=[];repairs=[]
for i,(track,pop,n,g,seed,b,w,gpu,group,budget) in enumerate(cases):
    prefix=OUT/'search'/f'{group}_{track}_p{pop}_n{n}_g{g}_s{seed}_{b}_w{w}_gpu{gpu}'
    cache=prefix.with_suffix('.json')
    if cache.exists():r=json.loads(cache.read_text())
    else:
        cmd=[BIN,'--adaptive','--shared-evolution','--backend',b,'--track',f'data/tracks/{track}.csv',
             '--population',str(pop),'--samples',str(n),'--generations',str(g),'--seed',str(seed),'--output-prefix',str(prefix)]
        if w:cmd+=['--warm-start']
        if budget:cmd+=['--time-budget',str(budget)]
        r=fields(run(cmd,gpu).stdout);r.update(track=track,seed=seed,samples=n,group=group,gpu=gpu,requested_generations=g,budget=budget)
        cache.write_text(json.dumps(r))
    rows.append(r)
    rc=prefix.with_suffix('.repair.json')
    if rc.exists():v=json.loads(rc.read_text())
    else:
        target=OUT/'repaired'/prefix.name
        v=fields(run(['./build/repair',f'data/tracks/{track}.csv',str(prefix)+'.controls.csv',str(target)]).stdout)
        v.update(track=track,population=pop,samples=n,seed=seed,backend=b,warm=w,gpu=gpu,group=group,
                 requested_generations=g,search_ms=r['ga_wall_ms'],cold_ms=r['cold_wall_ms'],evaluated=r['evaluated'],
                 delivered_ms=float(r['ga_wall_ms'])+float(v['repair_ms']),name=prefix.name)
        rc.write_text(json.dumps(v))
    repairs.append(v);table('searches.csv',rows);table('repaired.csv',repairs)
    if i%12==0:print('GPU_FOCUS_GA',i+1,'/',len(cases),flush=True)
(OUT/'COMPLETE').write_text(f'{len(rows)} searches; {len(repairs)} repaired\n')
print('GPU_FOCUS_COMPLETE',flush=True)
