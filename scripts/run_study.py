#!/usr/bin/env python3
"""Reproducible preliminary study; run from the PP project root."""
import csv
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'study_20261023_v2'
OUT.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, OMP_NUM_THREADS='24', OMP_PROC_BIND='close', OMP_PLACES='cores')

def run(args):
    return subprocess.check_output(args, cwd=ROOT, env=env, text=True, stderr=subprocess.STDOUT)

def fields(output):
    return dict(item.split('=', 1) for item in output.strip().split() if '=' in item)

metadata = {'gpu': run(['nvidia-smi', '--query-gpu=name,driver_version,memory.total', '--format=csv']),
            'compiler': run(['nvcc', '--version']), 'cpu': run(['lscpu']),
            'environment': {k: env[k] for k in ['OMP_NUM_THREADS','OMP_PROC_BIND','OMP_PLACES']},
            'sources_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for folder in ['src', 'include', 'tests']
                               for p in (ROOT / folder).rglob('*') if p.is_file()}}
(OUT/'metadata.json').write_text(json.dumps(metadata, indent=2))
cases = list(itertools.product([64,512,2048,8192],[128,256,1024],[17,42,91],['cpu','omp','cuda']))
random.Random(20261023).shuffle(cases)
with (OUT/'evaluation.csv').open('w') as f, (OUT/'evaluation.log').open('w') as log:
    writer = None
    for index,(population,samples,seed,backend) in enumerate(cases):
        cmd = ['./build/racing_ga_cuda','--benchmark','--backend',backend,
               '--population',str(population),'--samples',str(samples),
               '--seed',str(seed),'--repetitions','7']
        output=run(cmd)
        log.write(' '.join(cmd)+'\n'+output); log.flush()
        row=fields(output)
        row.update(seed=seed)
        for key in ['mean_h2d_ms','mean_kernel_ms','mean_d2h_ms']: row.setdefault(key,'')
        if writer is None:
            writer=csv.DictWriter(f,fieldnames=list(row)); writer.writeheader()
        writer.writerow(row); f.flush()
        if index%12==0: print(f'evaluation {index+1}/{len(cases)}',flush=True)

with (OUT/'ga.csv').open('w') as f, (OUT/'validation.log').open('w') as log:
    writer=None
    for seed,backend in itertools.product([17,42,91],['cpu','omp','cuda']):
        prefix=f'results/study_20261023_v2/{backend}_seed{seed}'
        output=run(['./build/racing_ga_cuda','--backend',backend,'--population','1024',
                    '--samples','256','--generations','60','--seed',str(seed),
                    '--output-prefix',prefix])
        print(output.strip(),flush=True)
        row=fields(output); row.update(seed=seed)
        if writer is None:
            writer=csv.DictWriter(f,fieldnames=list(row)); writer.writeheader()
        writer.writerow(row); f.flush()
        for samples in [256,1024,4096]:
            output=run(['./build/racing_ga','--validate-controls',prefix+'.controls.csv',
                        '--samples',str(samples)])
            log.write(prefix+' '+output); log.flush()
print('STUDY_COMPLETE',flush=True)
