#!/usr/bin/env python3
"""Fetch only pinned public track data and its upstream license, not a solver."""
from pathlib import Path
import argparse,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
COMMIT='a9995e2f5407f22eb7fb9dceac2b71a35276bb41'
BASE=f'https://raw.githubusercontent.com/TUMFTM/global_racetrajectory_optimization/{COMMIT}/'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--verify',action='store_true',help='verify local files without downloading')
parser.add_argument('--output-dir',type=Path,default=ROOT/'data/tracks')
args=parser.parse_args()
manifest_path=ROOT/'data/tracks/manifest.json'
manifest=json.loads(manifest_path.read_text())
assert manifest['commit']==COMMIT
payloads={}
for entry in manifest['files']:
    name=entry['name']
    url=BASE+('LICENSE' if name=='LICENSE' else 'inputs/tracks/'+name)
    assert entry['url']==url
    if args.verify:
        payload=(args.output_dir/name).read_bytes()
    else:
        with urllib.request.urlopen(url,timeout=30) as response:
            payload=response.read()
    if hashlib.sha256(payload).hexdigest()!=entry['sha256']:
        raise SystemExit(f'SHA-256 mismatch: {name}')
    payloads[name]=payload
    print(f'Verified {name}: {len(payload)} bytes')
if not args.verify:
    # Fetch and validate everything before replacing any local data.
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for name,payload in payloads.items():
        (args.output_dir/name).write_bytes(payload)
    (args.output_dir/'manifest.json').write_bytes(manifest_path.read_bytes())
