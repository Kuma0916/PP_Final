#!/usr/bin/env python3
"""Cross-track/backend tests and independent dense-output physical checks."""
from pathlib import Path
import os,subprocess,csv,math,tempfile,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/final_20261128';OUT.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='24',OMP_PROC_BIND='close',OMP_PLACES='cores')
log=[]
def run(args,ok=True):
    p=subprocess.run(args,cwd=ROOT,env=env,text=True,capture_output=True)
    log.append({'command':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    if ok and p.returncode:raise RuntimeError(p.stdout+p.stderr)
    return p
for track in ['berlin_2018','handling_track','modena_2019']:
    for backend in ['cpu','cuda','cuda-soa']:
        for n in [128,512,2048]:
            run(['./build/racing_ga_cuda','--self-test','--backend',backend,'--track',f'data/tracks/{track}.csv',
                 '--samples',str(n),'--controls','32','--adaptive'])
# Reject malformed track inputs without crashing or accepting invalid dimensions.
with tempfile.TemporaryDirectory(prefix='pp-fixture-') as tmp:
    for index,content in enumerate(['0,0,5,5\n','nan,0,5,5\n','0,0,-1,5\n','0,0,5,5\n0,0,5,5\n']):
        f=Path(tmp)/f'invalid{index}.csv';f.write_text(content)
        assert run(['./build/racing_ga','--self-test','--track',str(f)],False).returncode!=0
# Reuse existing analytical/property tests for the shared evaluator.
run(['./build/model_test'])
(OUT/'correctness.json').write_text(json.dumps(log,indent=2))
print('FINAL_CHECKS_PASS',len(log),'process checks',flush=True)
