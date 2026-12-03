#!/usr/bin/env python3
"""Predefined traffic, operator/encoding, and dense-performance experiments."""
from pathlib import Path
import csv,hashlib,itertools,json,os,random,subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/extension_20261129';OUT.mkdir(parents=True,exist_ok=True)
TRACKS=['berlin_2018','handling_track','modena_2019']
SEEDS=[17,42,91,123,2026,7,314,2718,99,1001]
ENV=dict(os.environ,CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='24',OMP_PROC_BIND='close',OMP_PLACES='cores')
def run(cmd,check=True):
    p=subprocess.run(cmd,cwd=ROOT,env=ENV,text=True,capture_output=True)
    if check and p.returncode:raise RuntimeError(' '.join(cmd)+'\n'+p.stdout+p.stderr)
    return p
def fields(s):return dict(x.split('=',1) for x in s.strip().split() if '=' in x)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(name,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
bins=['racing_experiments_cuda','racing_ga_cuda','racing_ga','repair']
meta={'date':'2026-11-29','design':'controlled traffic intervention; shared-host operator suppression and control-count ablation; cold dense full-search replication',
      'binaries':{b:digest(ROOT/'build'/b) for b in bins},
      'sources':{str(p.relative_to(ROOT)):digest(p) for d in ['src','include'] for p in (ROOT/d).rglob('*') if p.is_file()},
      'runner_sha256':digest(Path(__file__)),
      'gpu':run(['nvidia-smi','--query-gpu=index,name,uuid,driver_version','--format=csv']).stdout,
      'compiler':run(['/usr/local/cuda/bin/nvcc','--version']).stdout,
      'environment':{k:ENV[k] for k in ['CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OMP_PROC_BIND','OMP_PLACES']}}
mp=OUT/'metadata.json'
if mp.exists():
    old=json.loads(mp.read_text())
    for key in ['binaries','sources','runner_sha256']:
        if old[key]!=meta[key]:raise RuntimeError(f'{key} changed: preserve results and use a new directory')
else:mp.write_text(json.dumps(meta,indent=2))

# All conditions are specified before measuring, then randomized together.
cases=[]
for t,p,n,m,s in itertools.product(TRACKS,[8192,32768],[256,1024],['resident','readback','roundtrip'],SEEDS[:5]):
    cases.append(dict(group='traffic',track=t,population=p,samples=n,controls=32,mode=m,seed=s))
for t,k,s in itertools.product(TRACKS,[16,32,64],SEEDS):
    cases.append(dict(group='operators',track=t,population=8192,samples=4096,controls=k,mode='ga',seed=s))
for t,m,s in itertools.product(TRACKS,['mutation','crossover','random'],SEEDS):
    cases.append(dict(group='operators',track=t,population=8192,samples=4096,controls=32,mode=m,seed=s))
for t,p,b,s in itertools.product(TRACKS,[8192,32768],['omp','cuda-resident'],SEEDS[:3]):
    cases.append(dict(group='dense-performance',track=t,population=p,samples=4096,controls=32,mode=b,seed=s))
assert len(cases)==396
random.Random(2911202602).shuffle(cases)
rows=[];repaired=[];validation=[]
for i,c in enumerate(cases):
    name=f'{c["group"]}_{c["track"]}_p{c["population"]}_n{c["samples"]}_k{c["controls"]}_{c["mode"]}_s{c["seed"]}'
    prefix=OUT/'search'/name;cache=prefix.with_suffix('.json')
    if cache.exists():r=json.loads(cache.read_text())
    else:
        args=['--track',f'data/tracks/{c["track"]}.csv','--population',str(c['population']),
              '--samples',str(c['samples']),'--controls',str(c['controls']),'--generations','80',
              '--seed',str(c['seed']),'--output-prefix',str(prefix)]
        if c['group']=='dense-performance':
            cmd=['./build/racing_ga_cuda','--backend',c['mode'],'--adaptive','--shared-evolution']+args
        else:cmd=['./build/racing_experiments_cuda','--study',c['group'],'--mode',c['mode']]+args
        p=run(cmd);r=fields(p.stdout);r.update(c,name=name,command=cmd)
        cache.write_text(json.dumps(r,indent=2))
    rows.append(r)
    rc=prefix.with_suffix('.repair.json')
    if rc.exists():v=json.loads(rc.read_text())
    else:
        v=fields(run(['./build/repair',f'data/tracks/{c["track"]}.csv',str(prefix)+'.controls.csv',str(OUT/'repaired'/name)]).stdout)
        v.update(c,name=name,search_ms=r.get('ga_wall_ms',r.get('loop_ms')),evaluated=r['evaluated'])
        rc.write_text(json.dumps(v,indent=2))
    repaired.append(v)
    vc=prefix.with_suffix('.validation.json')
    if vc.exists():valid=json.loads(vc.read_text())
    else:
        valid=fields(run(['./build/racing_ga','--track',f'data/tracks/{c["track"]}.csv',
           '--controls',str(c['controls']),'--validate-controls',str(OUT/'repaired'/(name+'.controls.csv')),
           '--samples','4096','--passes','64']).stdout)
        valid.update(c,name=name)
        assert abs(float(valid['lap_seconds'])-float(v['lap_seconds']))<1e-4
        vc.write_text(json.dumps(valid,indent=2))
    validation.append(valid)
    table('searches.csv',rows);table('repaired.csv',repaired)
    if i%12==0:print('EXTENSION',i+1,'/',len(cases),flush=True)

# The traffic intervention must preserve the entire optimization trajectory.
for t,p,n,s in itertools.product(TRACKS,[8192,32768],[256,1024],SEEDS[:5]):
    group=[r for r in rows if r['group']=='traffic' and (r['track'],r['population'],r['samples'],r['seed'])==(t,p,n,s)]
    assert len(group)==3
    assert len({digest(OUT/'search'/(r['name']+'.controls.csv')) for r in group})==1
    histories=[list(csv.DictReader((OUT/'search'/(r['name']+'.history.csv')).open())) for r in group]
    assert len({tuple(h['best_fitness'] for h in history) for history in histories})==1

high=[]
for r in rows:
    if r['group']=='traffic':continue
    cmd=['./build/racing_ga','--track',f'data/tracks/{r["track"]}.csv','--controls',str(r['controls']),
         '--validate-controls',str(OUT/'repaired'/(r['name']+'.controls.csv')),'--samples','16384','--passes','64']
    p=run(cmd,check=False);v=fields(p.stdout);v.update(name=r['name'],returncode=p.returncode)
    assert 'lap_seconds' in v and p.returncode in [0,1]
    high.append(v)
centers=[]
for t,n in itertools.product(TRACKS,[4096,16384]):
    v=fields(run(['./build/racing_ga','--track',f'data/tracks/{t}.csv','--validate-controls','centerline',
                 '--samples',str(n),'--passes','64']).stdout);v.update(track=t);centers.append(v)
table('centerlines.csv',centers)
(OUT/'delivery_validation.json').write_text(json.dumps(validation,indent=2))
(OUT/'resolution_validation.json').write_text(json.dumps(high,indent=2))
(OUT/'COMPLETE').write_text('396 searches, 396 dense validations, 216 higher-resolution checks; 60 exact traffic triplets\n')
print('EXTENSION_COMPLETE',flush=True)
