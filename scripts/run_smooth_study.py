#!/usr/bin/env python3
"""Corrected-reference study; separate metadata and measurements from legacy."""
from pathlib import Path
import csv,hashlib,itertools,json,os,random,subprocess
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/smooth_20261129';OUT.mkdir(parents=True,exist_ok=True)
TRACKS=['berlin_2018','handling_track','modena_2019'];SEEDS=[17,42,91,123,2026,7,314,2718,99,1001]
ENV=dict(os.environ,CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='24',OMP_PLACES='cores',OMP_PROC_BIND='close')
def run(cmd,check=True):
    p=subprocess.run(cmd,cwd=ROOT,env=ENV,text=True,capture_output=True)
    if check and p.returncode:raise RuntimeError(' '.join(cmd)+'\n'+p.stdout+p.stderr)
    return p
def fields(s):return dict(x.split('=',1) for x in s.split() if '=' in x)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
meta={'date':'2026-11-29','model':'fixed 5m reference knots, C2 quintic center/scale; unsmoothed asymmetric widths',
      'samples':8192,'sources':{str(p.relative_to(ROOT)):digest(p) for d in ['src','include'] for p in (ROOT/d).rglob('*') if p.is_file()},
      'binaries':{b:digest(ROOT/'build'/b) for b in ['racing_ga','racing_ga_cuda','racing_experiments_cuda','repair']},
      'runner_sha256':digest(Path(__file__)),'environment':{k:ENV[k] for k in ['CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OMP_PLACES','OMP_PROC_BIND']},
      'gpu':run(['nvidia-smi','--query-gpu=index,name,uuid,driver_version','--format=csv']).stdout}
mp=OUT/'metadata.json'
if mp.exists():
    old=json.loads(mp.read_text())
    for key in ['sources','binaries','runner_sha256']:
        if old[key]!=meta[key]:raise RuntimeError(f'{key} changed; preserve study and start in a new directory')
else:mp.write_text(json.dumps(meta,indent=2))
cases=[]
for t,k,s in itertools.product(TRACKS,[16,32,64],SEEDS):
    cases.append(dict(group='operators',track=t,population=8192,controls=k,mode='ga',seed=s,generations=80))
for t,m,s in itertools.product(TRACKS,['mutation','crossover','random'],SEEDS):
    cases.append(dict(group='operators',track=t,population=8192,controls=32,mode=m,seed=s,generations=80))
for t,p,b,s in itertools.product(TRACKS,[8192,32768],['omp','cuda-resident'],SEEDS[:3]):
    cases.append(dict(group='dense-performance',track=t,population=p,controls=32,mode=b,seed=s,generations=40))
assert len(cases)==216;random.Random(2911202603).shuffle(cases)
rows=[];repairs=[];validations=[]
for i,c in enumerate(cases):
    name=f'{c["group"]}_{c["track"]}_p{c["population"]}_k{c["controls"]}_{c["mode"]}_s{c["seed"]}_g{c["generations"]}'
    prefix=OUT/'search'/name;cache=prefix.with_suffix('.json')
    if cache.exists():r=json.loads(cache.read_text())
    else:
        args=['--smooth-track','--track',f'data/tracks/{c["track"]}.csv','--population',str(c['population']),
              '--controls',str(c['controls']),'--samples','8192','--generations',str(c['generations']),
              '--seed',str(c['seed']),'--output-prefix',str(prefix)]
        cmd=(['./build/racing_experiments_cuda','--study','operators','--mode',c['mode']] if c['group']=='operators'
             else ['./build/racing_ga_cuda','--adaptive','--shared-evolution','--backend',c['mode']])+args
        r=fields(run(cmd).stdout);r.update(c,name=name,samples=8192,command=cmd);cache.write_text(json.dumps(r,indent=2))
    rows.append(r);rc=prefix.with_suffix('.repair.json')
    if rc.exists():v=json.loads(rc.read_text())
    else:
        v=fields(run(['./build/repair',f'data/tracks/{c["track"]}.csv',str(prefix)+'.controls.csv',str(OUT/'repaired'/name),
                     '--smooth-track','--samples','8192']).stdout)
        v.update(c,name=name,samples=8192,evaluated=r['evaluated']);rc.write_text(json.dumps(v,indent=2))
    repairs.append(v)
    val=fields(run(['./build/racing_ga','--smooth-track','--track',f'data/tracks/{c["track"]}.csv',
        '--controls',str(c['controls']),'--validate-controls',str(OUT/'repaired'/(name+'.controls.csv')),
        '--samples','8192','--passes','64']).stdout)
    assert abs(float(val['lap_seconds'])-float(v['lap_seconds']))<1e-4
    val.update(c,name=name);validations.append(val)
    table('searches.csv',rows);table('repaired.csv',repairs)
    if i%9==0:print('SMOOTH_STUDY',i+1,'/',len(cases),flush=True)
high=[]
for r in rows:
    for n in [16384,32768]:
        p=run(['./build/racing_ga','--smooth-track','--track',f'data/tracks/{r["track"]}.csv','--controls',str(r['controls']),
              '--validate-controls',str(OUT/'repaired'/(r['name']+'.controls.csv')),'--samples',str(n),'--passes','64'],check=False)
        v=fields(p.stdout);assert 'lap_seconds' in v and p.returncode in [0,1]
        v.update(name=r['name'],returncode=p.returncode);high.append(v)
centers=[]
for t,n in itertools.product(TRACKS,[4096,8192,16384,32768]):
    v=fields(run(['./build/racing_ga','--smooth-track','--track',f'data/tracks/{t}.csv',
        '--validate-controls','centerline','--samples',str(n),'--passes','64']).stdout);v.update(track=t);centers.append(v)
table('centerlines.csv',centers)
(OUT/'delivery_validation.json').write_text(json.dumps(validations,indent=2))
(OUT/'resolution_validation.json').write_text(json.dumps(high,indent=2))
(OUT/'COMPLETE').write_text('216 searches; 216 search-grid validations; 432 higher-grid checks\n')
print('SMOOTH_STUDY_COMPLETE',flush=True)
