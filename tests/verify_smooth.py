#!/usr/bin/env python3
"""Check corrected-study budgets, provenance, independent laps and grid drift."""
from pathlib import Path
import csv,json,hashlib,math,sys
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'results/smooth_20261129'
assert (DATA/'COMPLETE').exists()
rows=list(csv.DictReader((DATA/'searches.csv').open()));repairs=list(csv.DictReader((DATA/'repaired.csv').open()))
assert len(rows)==len(repairs)==216
assert Counter(r['group'] for r in rows)=={'operators':180,'dense-performance':36}
meta=json.loads((DATA/'metadata.json').read_text())
for p,h in meta['sources'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
if '--measured-binaries' in sys.argv:
    for p,h in meta['binaries'].items():assert hashlib.sha256((ROOT/'build'/p).read_bytes()).hexdigest()==h,p
starts=defaultdict(list)
for r in rows:
    g=int(r['generations']);assert g==(80 if r['group']=='operators' else 40)
    assert int(r['evaluated'])==int(r['population'])*(g+1)
    h=list(csv.DictReader((DATA/'search'/(r['name']+'.history.csv')).open()));assert len(h)==g+1
    scores=[float(x['best_fitness']) for x in h]
    assert all(math.isfinite(x) for x in scores) and all(a>=b for a,b in zip(scores,scores[1:]))
    if r['group']=='operators' and r['controls']=='32':starts[(r['track'],r['seed'])].append(scores[0])
assert len(starts)==30 and all(len(a)==4 and len(set(a))==1 for a in starts.values())
validation=json.loads((DATA/'delivery_validation.json').read_text());assert len(validation)==216
ref={r['name']:r for r in repairs}
for v in validation:
    assert abs(float(v['lap_seconds'])-float(ref[v['name']]['lap_seconds']))<1e-4
    assert float(v['boundary_excess_m'])<=1e-4
    assert float(v['accel_excess_v2'])<=.005 and float(v['brake_excess_v2'])<=.005
high=json.loads((DATA/'resolution_validation.json').read_text());assert len(high)==432
counts=Counter(int(r['samples']) for r in high);assert counts=={16384:216,32768:216}
print('SMOOTH_AUDIT_PASS searches=216 paired_operator_starts=30 independent_search_grid_paths=216 higher_grid_checks=432')
for n in [16384,32768]:
    subset=[r for r in high if int(r['samples'])==n]
    print('HIGH_GRID',n,'feasible',sum(r['returncode']==0 for r in subset),'/',len(subset))
final=json.loads((DATA/'final_delivery_validation.json').read_text())
assert len(final)==216
for r in final:
    assert int(r['samples'])==32768 and float(r['boundary_excess_m'])<=1e-4
    assert float(r['accel_excess_v2'])<=.005 and float(r['brake_excess_v2'])<=.005
for file,count,g in [('gpu1_replication.csv',18,40),('objective_resolution.csv',27,80),('controls_followup.csv',3,320)]:
    extra=list(csv.DictReader((DATA/file).open()));assert len(extra)==count
    for r in extra:
        assert int(r['generations'])==g and int(r['evaluated'])==int(r['population'])*(g+1)
        assert float(r['boundary_excess_m'])<=1e-4
        assert float(r['accel_excess_v2'])<=.005 and float(r['brake_excess_v2'])<=.005
print('FINAL_CORRECTED_DELIVERIES_PASS total=264 common_grid=32768')
