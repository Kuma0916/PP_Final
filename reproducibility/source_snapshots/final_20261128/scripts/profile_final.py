#!/usr/bin/env python3
from pathlib import Path
import subprocess,os,csv,io,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/final_20261128/profiles';OUT.mkdir(exist_ok=True)
summary=[]
for p in [512,8192]:
    for backend in ['cuda','cuda-soa']:
        cmd=['/usr/local/cuda/bin/ncu','--set','basic','--section','Occupancy',
             '--section','LaunchStats','--launch-count','1','--csv',
             './build/racing_ga_cuda','--benchmark','--backend',backend,'--adaptive',
             '--track','data/tracks/berlin_2018.csv','--population',str(p),
             '--samples','512','--repetitions','1']
        result=subprocess.run(cmd,cwd=ROOT,env=dict(os.environ,CUDA_VISIBLE_DEVICES='0'),text=True,capture_output=True)
        text=result.stdout+'\n'+result.stderr;(OUT/f'{backend}_p{p}.csv').write_text(text)
        lines=text.splitlines();header=next((i for i,s in enumerate(lines) if s.startswith('"ID","Process ID"')),None)
        row={'population':p,'backend':backend,'returncode':result.returncode}
        if header is not None:
            for r in csv.DictReader(io.StringIO('\n'.join(lines[header:]))):
                name=r.get('Metric Name','')
                if name in ['Achieved Occupancy','Theoretical Occupancy','Registers Per Thread','SM Count','Block Size','Grid Size','Duration','Compute (SM) Throughput','Memory Throughput','Waves Per SM']:
                    row[name]=r.get('Metric Value','');row[name+'_unit']=r.get('Metric Unit','')
        summary.append(row);print('PROFILE',backend,p,'status',result.returncode,flush=True)
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
