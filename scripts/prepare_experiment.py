#!/usr/bin/env python3
"""Prepare an empty, isolated measurement workspace; never run timed searches."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from check_reproduction import export_commit

ROOT = Path(__file__).resolve().parents[1]
STUDIES = {
    'smooth': ('smooth_20261129', ['make cpu cuda repair experiments',
        'python3 scripts/run_smooth_study.py', 'python3 scripts/replicate_smooth.py',
        'python3 scripts/smooth_resolution.py',
        'python3 scripts/smooth_resolution.py --controls-followup',
        'python3 scripts/analyze_extension.py --smooth', 'python3 tests/verify_smooth.py']),
    'extension': ('extension_20261129', ['make cpu cuda repair experiments',
        'python3 scripts/run_extension.py', 'python3 tests/verify_extension.py',
        'python3 scripts/analyze_extension.py --legacy']),
    'gpu-focus': ('gpu_focus_20261129', ['make cpu cuda repair',
        'python3 scripts/run_gpu_focus.py', 'python3 tests/verify_gpu_focus.py',
        'python3 scripts/analyze_gpu_focus.py']),
    'final': ('final_20261128', ['make cpu cuda repair',
        'python3 scripts/run_final_study.py', 'python3 scripts/postprocess_final.py',
        'python3 scripts/run_resolution_study.py', 'python3 scripts/compare_gpus.py',
        'python3 tests/verify_delivery.py', 'python3 scripts/analyze_final.py']),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', choices=STUDIES, required=True)
    parser.add_argument('--output', type=Path, required=True,
                        help='new directory outside the current repository')
    args = parser.parse_args()
    out = args.output.resolve()
    if out == ROOT or ROOT in out.parents:
        parser.error('--output must be outside the existing repository')
    if out.exists():
        parser.error('--output must not already exist; no existing data are removed')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    out.mkdir(parents=True, exist_ok=False)
    export_commit(out, revision)
    folder, commands = STUDIES[args.study]
    snapshot = None
    if args.study == 'extension':
        snapshot = out/'results/extension_20261129/source_snapshot'
        meta = json.loads((out/'results/extension_20261129/metadata.json').read_text())
        expected = meta['sources']
    elif args.study in ['gpu-focus', 'final']:
        snapshot = out/'reproducibility/source_snapshots'/folder
        expected = json.loads((snapshot/'provenance.json').read_text())['files']
    if snapshot:
        for name, digest in expected.items():
            if hashlib.sha256((snapshot/name).read_bytes()).hexdigest() != digest:
                raise ValueError(f'source snapshot mismatch: {name}')
        # Preserve the verified measured revision in the new result directory.
        saved = out/'measurement_source'
        shutil.copytree(snapshot, saved)
        for name in ['src', 'include']:
            shutil.rmtree(out/name)
            shutil.copytree(saved/name, out/name)
        shutil.copy2(saved/'Makefile', out/'Makefile')
        for name in ['scripts', 'tests']:
            if (saved/name).exists():
                shutil.copytree(saved/name, out/name, dirs_exist_ok=True)
    # Only the newly created export is modified. Original data and caches stay
    # untouched, and no archived record can masquerade as a new measurement.
    shutil.rmtree(out/'results'/folder)
    if snapshot:
        (out/'results'/folder).mkdir()
        shutil.copytree(out/'measurement_source', out/'results'/folder/'source_snapshot')
    plan = dict(schema=1, study=args.study, revision=revision,
                prepared_utc=datetime.now(timezone.utc).isoformat(),
                output_directory=str(out), result_directory=f'results/{folder}',
                commands=commands,
                sources={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()
                         for name in ['src','include'] for p in (out/name).rglob('*') if p.is_file()},
                note='Commands are a measurement plan, not execution evidence. Old date fields in archived runners identify the original study design. Hardware/compiler metadata are recorded at runtime.')
    (out/'measurement_plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    print(f'Prepared {args.study}: {out}\ncd {out}')
    print('\n'.join(commands))
    print('No timed experiment has been executed. See docs/EXPERIMENT_GENERATION.md.')


if __name__ == '__main__':
    main()
