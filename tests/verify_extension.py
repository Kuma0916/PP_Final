#!/usr/bin/env python3
"""Audit all extension cases without discarding inconvenient outcomes."""
from pathlib import Path
import csv,hashlib,json,math
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/extension_20261129'
assert (DATA/'COMPLETE').exists()
rows=list(csv.DictReader((DATA/'searches.csv').open()))
repaired=list(csv.DictReader((DATA/'repaired.csv').open()))
assert len(rows)==len(repaired)==396
assert Counter(r['group'] for r in rows)=={'traffic':180,'operators':180,'dense-performance':36}
meta=json.loads((DATA/'metadata.json').read_text())
snapshot=DATA/'source_snapshot'
source_root=snapshot if snapshot.exists() else ROOT
for p,h in meta['sources'].items():assert hashlib.sha256((source_root/p).read_bytes()).hexdigest()==h,p
if not snapshot.exists():
    for p,h in meta['binaries'].items():assert hashlib.sha256((ROOT/'build'/p).read_bytes()).hexdigest()==h,p
traffic=defaultdict(list);operators=defaultdict(list)
for r in rows:
    assert int(r['generations'])==80
    assert int(r['evaluated'])==int(r['population'])*81
    p=DATA/'search'/(r['name']+'.history.csv')
    history=list(csv.DictReader(p.open()));assert len(history)==81
    scores=[float(h['best_fitness']) for h in history]
    assert all(math.isfinite(x) for x in scores)
    assert all(a>=b for a,b in zip(scores,scores[1:])),r['name']
    if r['group']=='traffic':traffic[(r['track'],r['population'],r['samples'],r['seed'])].append(r)
    if r['group']=='operators' and r['controls']=='32':operators[(r['track'],r['seed'])].append(scores[0])
assert len(traffic)==60 and len(operators)==30
for group in traffic.values():
    assert len(group)==3
    controls=[(DATA/'search'/(r['name']+'.controls.csv')).read_bytes() for r in group]
    assert controls[0]==controls[1]==controls[2]
    histories=[list(csv.DictReader((DATA/'search'/(r['name']+'.history.csv')).open())) for r in group]
    assert len({tuple(h['best_fitness'] for h in hs) for hs in histories})==1
for starts in operators.values():assert len(starts)==4 and len(set(starts))==1
validation=json.loads((DATA/'delivery_validation.json').read_text());assert len(validation)==396
by_name={r['name']:r for r in repaired}
for v in validation:
    assert float(v['boundary_excess_m'])<=1e-4
    assert float(v['accel_excess_v2'])<=.005 and float(v['brake_excess_v2'])<=.005
    assert abs(float(v['lap_seconds'])-float(by_name[v['name']]['lap_seconds']))<1e-4
high=json.loads((DATA/'resolution_validation.json').read_text());assert len(high)==216
print('EXTENSION_AUDIT_PASS cases=396 exact_traffic_triplets=60 paired_operator_starts=30 dense_deliveries=396 higher_grid_checks=216')
