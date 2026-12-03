#!/usr/bin/env python3
"""Rebuild every retained plot in an isolated export and compare plotted data."""
import argparse
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'reproducibility/figure_reference.json.gz'
CATALOG = ROOT / 'reproducibility/figure_catalog.json'


def compare(expected, actual, location='root'):
    """Compare structure/labels exactly; allow CPU floating point roundoff."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or expected.keys() != actual.keys():
            raise ValueError(f'{location}: object keys changed')
        for key in expected:
            compare(expected[key], actual[key], f'{location}.{key}')
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            raise ValueError(f'{location}: series length changed')
        for i, (a, b) in enumerate(zip(expected, actual)):
            compare(a, b, f'{location}[{i}]')
    elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if not isinstance(actual, (int, float)) or not math.isfinite(actual):
            raise ValueError(f'{location}: non-finite/missing number')
        if not math.isclose(expected, actual, rel_tol=1e-7, abs_tol=1e-8):
            raise ValueError(f'{location}: expected {expected}, got {actual}')
    elif expected != actual:
        raise ValueError(f'{location}: expected {expected!r}, got {actual!r}')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def environment():
    import matplotlib
    import numpy
    import scipy
    from matplotlib import ft2font
    return dict(python=platform.python_version(), platform=platform.platform(),
                numpy=numpy.__version__, matplotlib=matplotlib.__version__,
                scipy=scipy.__version__, freetype=ft2font.__freetype_version__)


def export_commit(destination, revision):
    process = subprocess.Popen(['git', 'archive', '--format=tar', revision],
                               cwd=ROOT, stdout=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
            archive.extractall(destination, filter='data')
    finally:
        process.stdout.close()
    if process.wait():
        raise RuntimeError('git archive failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-reference', action='store_true',
                        help='explicitly replace the reference after reviewing intended changes')
    parser.add_argument('--work-dir', type=Path, help='retain workspace at this NEW directory')
    args = parser.parse_args()
    catalog = json.loads(CATALOG.read_text())
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    # Export the committed tree: ignored files, local binaries, environments,
    # uncommitted edits and the nested Overleaf repository cannot supply inputs.
    result_dir = ROOT / 'reproduction'
    result_dir.mkdir(exist_ok=True)
    result = dict(status='running', revision=revision, environment=environment(),
                  tolerance=dict(relative=1e-7, absolute=1e-8), figures=[])
    temporary = None
    start = time.monotonic()
    if args.work_dir:
        work = args.work_dir.resolve()
        work.mkdir(parents=True, exist_ok=False)
    else:
        temporary = tempfile.TemporaryDirectory(prefix='pp-reproduction-')
        work = Path(temporary.name)
    try:
        export_commit(work, revision)
        # Freeze provenance before analysis rewrites derived summaries/paths.
        inputs = {str(p.relative_to(work)): digest(p)
                  for folder in ['data', 'results']
                  for p in sorted((work / folder).rglob('*')) if p.is_file()}
        if not args.record_reference:
            with gzip.open(REFERENCE, 'rt') as source:
                expected = json.load(source)
            compare(expected['input_sha256'], inputs, 'input_sha256')
            compare(expected['catalog'], catalog, 'catalog')
        # Require actual regeneration, including proposal/historical outputs.
        for item in catalog['figures']:
            pdf = work / item['pdf']
            for path in [pdf, pdf.with_suffix('.png'), pdf.with_suffix('.plot.json')]:
                path.unlink(missing_ok=True)
        for name in catalog['tables']:
            (work / name).unlink(missing_ok=True)
        for name in catalog['summaries'] + catalog['csv_tables']:
            (work / name).unlink(missing_ok=True)
        commands = [
            [sys.executable, 'scripts/fetch_tracks.py', '--verify'],
            ['make', 'figures-all', f'PYTHON={sys.executable}'],
            [sys.executable, 'tests/verify_extension.py'],
            [sys.executable, 'tests/verify_smooth.py'],
        ]
        for index, command in enumerate(commands):
            log = result_dir / f'check-{index}.log'
            print('Running:', ' '.join(command), flush=True)
            with log.open('w') as out:
                subprocess.run(command, cwd=work, stdout=out, stderr=subprocess.STDOUT, check=True)
        figures = {}
        for item in catalog['figures']:
            name = item['pdf']
            pdf = work / name
            if not pdf.read_bytes().startswith(b'%PDF-'):
                raise ValueError(f'{name}: missing/invalid PDF')
            audit = json.loads(pdf.with_suffix('.plot.json').read_text())
            if not audit['axes']:
                raise ValueError(f'{name}: empty figure')
            figures[name] = audit
            if not args.record_reference:
                compare(expected['figures'][name], audit, name)
            result['figures'].append(name)
        tables = {name: (work / name).read_text() for name in catalog['tables']}
        summaries = {name: json.loads((work / name).read_text())
                     for name in catalog['summaries']}
        csv_tables = {name: (work / name).read_text() for name in catalog['csv_tables']}
        if not args.record_reference:
            compare(expected['tables'], tables, 'table_macros')
            compare(expected['summaries'], summaries, 'analysis_summaries')
            compare(expected['csv_tables'], csv_tables, 'summary_csv')
            # Mutation check: prove a real plotted-value regression is rejected.
            sample = json.loads(json.dumps(next(a for a in figures.values()
                                                if a['axes'][0]['lines'])))
            changed = json.loads(json.dumps(sample))
            point = changed['axes'][0]['lines'][0]['xy'][0]
            point[1] = float(point[1]) + 1.0
            try:
                compare(sample, changed, 'intentional_mutation')
            except ValueError:
                result['mutation_detection'] = 'pass'
            else:
                raise ValueError('mutation test failed to reject a changed plotted value')
        else:
            reference = dict(schema=1, revision=revision, environment=result['environment'],
                             input_sha256=inputs, catalog=catalog, figures=figures, tables=tables,
                             summaries=summaries, csv_tables=csv_tables)
            REFERENCE.parent.mkdir(exist_ok=True)
            with gzip.open(REFERENCE, 'wt') as out:
                json.dump(reference, out, allow_nan=False, separators=(',', ':'))
        result.update(status='reference_recorded' if args.record_reference else 'pass',
                      input_files=len(inputs), tables=list(tables),
                      summaries=list(summaries), csv_tables=list(csv_tables),
                      seconds=round(time.monotonic()-start, 2))
        print(f"REPRODUCTION_{result['status'].upper()} figures={len(figures)} tables={len(tables)}", flush=True)
    except Exception as error:
        result.update(status='fail', error=str(error))
        raise
    finally:
        (result_dir / 'check.json').write_text(json.dumps(result, indent=2)+'\n')
        if temporary:
            temporary.cleanup()


if __name__ == '__main__':
    main()
