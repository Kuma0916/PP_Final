#!/usr/bin/env python3
"""Final experiment suite; deterministic case order, raw repeats, resumable outputs."""
from pathlib import Path
import os,subprocess,csv,json,hashlib,random,itertools,time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/final_20261128';OUT.mkdir(parents=True,exist_ok=True)
TRACKS=['berlin_2018','handling_track','modena_2019']
BACKENDS=['cpu','omp','cuda','cuda-soa']
SEEDS=[17,42,91,123,2026,7,314,2718,99,1001]
ENV=dict(os.environ,CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='24',OMP_PROC_BIND='close',OMP_PLACES='cores')
BIN='./build/racing_ga_cuda'
def run(args,threads=24,check=True):
    p=subprocess.run(args,cwd=ROOT,env=dict(ENV,OMP_NUM_THREADS=str(threads)),capture_output=True,text=True)
    if check and p.returncode: raise RuntimeError(' '.join(args)+'\n'+p.stdout+p.stderr)
    return p
def fields(output):
    return dict(x.split('=',1) for x in output.strip().split() if '=' in x)
def save_table(name,rows):
    if not rows:return
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
metadata={'date':'2026-11-28','gpu_selection':'CUDA_VISIBLE_DEVICES=0','env':{k:ENV[k] for k in ['OMP_NUM_THREADS','OMP_PROC_BIND','OMP_PLACES']},
 'gpu':run(['nvidia-smi','--query-gpu=index,name,uuid,driver_version,memory.total','--format=csv']).stdout,
 'cpu':run(['lscpu']).stdout,'nvcc':run(['nvcc','--version']).stdout,
 'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ['src','include','tests'] for p in (ROOT/folder).rglob('*') if p.is_file()},
 'tracks_manifest':json.loads((ROOT/'data/tracks/manifest.json').read_text()),
 'method':'adaptive fixed point; max 16 paired sweeps; one benchmark warmup, seven raw repetitions; full GA cold setup included, CSV output excluded'}
metadata_path=OUT/'metadata.json'
if metadata_path.exists():
    previous=json.loads(metadata_path.read_text())
    core=['src/main.cpp','src/model.cpp','src/track.cpp','src/cuda_evaluator.cu',
          'include/racing/model.hpp','include/racing/cuda_evaluator.hpp']
    if any(previous['sources'].get(k)!=metadata['sources'].get(k) for k in core) or previous['gpu']!=metadata['gpu']:
        raise RuntimeError('Cached study differs from current core sources/device. Archive the result directory first.')
else:
    metadata_path.write_text(json.dumps(metadata,indent=2))

def bench(case):
    track,pop,n,seed,backend,threads,adaptive,group=case
    key=f'{group}_{track}_p{pop}_n{n}_s{seed}_{backend}_t{threads}_a{int(adaptive)}'
    prefix=OUT/'timings'/key
    cached=prefix.with_suffix('.json')
    if cached.exists():return json.loads(cached.read_text())
    cmd=[BIN,'--benchmark','--track',f'data/tracks/{track}.csv','--backend',backend,
         '--population',str(pop),'--samples',str(n),'--seed',str(seed),'--repetitions','7',
         '--output-prefix',str(prefix)]
    if adaptive:cmd+=['--adaptive']
    result=fields(run(cmd,threads).stdout)
    result.update(track=track,seed=seed,threads=threads,adaptive=int(adaptive),group=group,raw=str(prefix.relative_to(ROOT))+'.timings.csv')
    cached.write_text(json.dumps(result))
    return result
cases=[(t,p,n,s,b,24,True,'evaluation') for t,p,n,s,b in
       itertools.product(TRACKS,[64,512,2048,8192],[128,256,1024],SEEDS[:3],BACKENDS)]
cases += [(t,8192,512,s,'omp',threads,True,'scaling') for t,s,threads in
          itertools.product(TRACKS,SEEDS[:3],[1,2,4,8,12,24])]
cases += [(t,8192,256,s,b,24,a,'ablation') for t,s,b,a in
          itertools.product(TRACKS,SEEDS[:3],BACKENDS,[False,True])]
random.Random(20261128).shuffle(cases)
rows=[]
for i,c in enumerate(cases):
    rows.append(bench(c))
    if i%24==0:print(f'BENCH {i+1}/{len(cases)}',flush=True)
    save_table('benchmarks.csv',rows)

searches=[];validations=[]
cases=list(itertools.product(TRACKS,SEEDS,BACKENDS,['fixed','budget']))
cases += [(t,s,'cuda-soa','random') for t,s in itertools.product(TRACKS,SEEDS)]
random.Random(28112026).shuffle(cases)
for i,(track,seed,backend,mode) in enumerate(cases):
    key=f'{mode}_{track}_s{seed}_{backend}'
    prefix=OUT/'search'/key;cached=prefix.with_suffix('.json')
    if cached.exists():row=json.loads(cached.read_text())
    else:
        cmd=[BIN,'--track',f'data/tracks/{track}.csv','--backend',backend,'--adaptive',
             '--population','1024','--samples','512','--generations', '100000' if mode=='budget' else '80',
             '--seed',str(seed),'--output-prefix',str(prefix)]
        if mode=='budget':cmd+=['--time-budget','0.5']
        if mode=='random':cmd+=['--random-search']
        row=fields(run(cmd).stdout);row.update(track=track,seed=seed,mode=mode)
        cached.write_text(json.dumps(row))
    searches.append(row)
    # Dense checking is independent of the optimized CUDA fitness. Record failures
    # rather than silently dropping an infeasible result from quality statistics.
    vcache=prefix.with_suffix('.validation.json')
    if vcache.exists():vs=json.loads(vcache.read_text())
    else:
        vs=[]
        for n in [512,2048,4096]:
            cmd=['./build/racing_ga','--track',f'data/tracks/{track}.csv','--validate-controls',str(prefix)+'.controls.csv',
                 '--samples',str(n),'--passes','64']
            if n==4096 and backend=='cuda-soa' and mode=='fixed' and seed==42:
                cmd+=['--output-prefix',str(prefix)+'.dense']
            p=run(cmd,check=False);v=fields(p.stdout);v.update(track=track,seed=seed,backend=backend,mode=mode,feasible=int(p.returncode==0))
            if p.returncode not in [0,1] or 'lap_seconds' not in v:raise RuntimeError(p.stdout+p.stderr)
            vs.append(v)
        vcache.write_text(json.dumps(vs))
    validations+=vs
    save_table('searches.csv',searches);save_table('validation.csv',validations)
    if i%12==0:print(f'SEARCH {i+1}/{len(cases)}',flush=True)
centers=[]
for track in TRACKS:
    for n in [512,2048,4096]:
        p=run(['./build/racing_ga','--track',f'data/tracks/{track}.csv','--validate-controls','centerline','--samples',str(n),'--passes','64'])
        r=fields(p.stdout);r.update(track=track);centers.append(r)
save_table('centerlines.csv',centers)
(OUT/'COMPLETE').write_text(f'{len(rows)} benchmarks, {len(searches)} searches, {len(validations)} dense validations\n')
print('FINAL_STUDY_COMPLETE',flush=True)
