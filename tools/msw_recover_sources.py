"""Retry source reconstruction from preserved .pyc, then verify and publish gaps."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath
import subprocess
import sys

from msw_batch import fingerprint, write_json
from msw_marshal27 import Marshal27
from msw_normalize import validate_code
from msw_script_decoder import decompile_payload, validate_source, PY27_HEADER, DecompilationError

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dump/script-decoder/source-gaps'
PUBLISHED = ROOT / 'recovered-client'
GAPS = {'original': ('442c82b3', '4d65c34d', '6ed787c7', 'af050178', 'c12f52f7', 'd2e42803'),
        'revival': ('c58a65d3',)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifests():
    return {a: json.loads((PUBLISHED / (a + '_manifest.json')).read_text()) for a in GAPS}


def worker(spec):
    entry = spec['entry']
    folder = Path(spec['folder'])
    folder.mkdir(parents=True, exist_ok=True)
    data = (PUBLISHED / entry['pyc']).read_bytes()
    result = {'archive': spec['archive'], 'blob': entry['source_blob'],
              'pyc': entry['pyc'], 'pyc_sha256': hashlib.sha256(data).hexdigest(),
              'decoder_fingerprint': fingerprint(), 'success': False}
    try:
        if result['pyc_sha256'] != entry['sha256']['pyc'] or data[:8] != PY27_HEADER:
            raise ValueError('normalized pyc integrity failed')
        reader = Marshal27(data[8:])
        reader.load()
        count = sum(validate_code(c.co_code, c) for c in reader.codes)
        if len(reader.codes) != entry['code_objects'] or count != entry['normalized_instructions']:
            raise ValueError('normalized pyc structural counts changed')
        if sha(Path(entry['source_path'])) != entry['source_sha256']:
            raise ValueError('original blob integrity failed')
        result['structural_validation'] = 'pass'
        source, log = decompile_payload(data[8:], folder / '.grammar-cache')
        validate_source(source, folder / '.grammar-cache')
        target = folder / PureWindowsPath(entry['virtual_filename']).name
        target.write_text(source, encoding='utf8')
        result.update(success=True, source=str(target.resolve()), source_sha256=sha(target))
        if entry['py']:
            result['matches_previous_source'] = sha(target) == entry['sha256']['py']
        if log:
            (folder / 'decompile.log').write_text(log, encoding='utf8')
    except Exception as error:
        result.update(error=str(error), error_type=type(error).__name__)
        if isinstance(error, DecompilationError):
            (folder / 'decompile-error.log').write_text(error.log, encoding='utf8')
    if sha(PUBLISHED / entry['pyc']) != result['pyc_sha256']:
        raise ValueError('preserved pyc changed during decompilation')
    write_json(folder / 'result.json', result)
    return result


def run(sample=False):
    records = manifests()
    selected = []
    if sample:
        for name in ('final35', 'final300'):
            rows = json.loads((ROOT / 'dump/script-decoder/coverage300' / name / 'report.json').read_text())
            selected.extend(('original', Path(r['input']).stem) for r in rows)
        revival = [Path(b).stem for b, r in records['revival']['inputs'].items() if r['status'] == 'success']
        selected.extend(('revival', revival[round(i * (len(revival) - 1) / 19)]) for i in range(20))
    else:
        selected = [(a, b) for a, blobs in GAPS.items() for b in blobs]
    folder = OUT / ('regression' if sample else 'affected')
    folder.mkdir(parents=True, exist_ok=True)
    specs = []
    for archive, blob in selected:
        spec = {'archive': archive, 'entry': records[archive]['inputs'][blob + '.bin'],
                'folder': str(folder / archive / blob)}
        path = folder / (archive + '-' + blob + '.json')
        write_json(path, spec)
        specs.append(path)

    def invoke(path):
        command = [sys.executable, str(Path(__file__).resolve()), 'worker', '--spec', str(path)]
        spec = json.loads(path.read_text())
        logpath = Path(spec['folder']) / 'worker.log'
        logpath.parent.mkdir(parents=True, exist_ok=True)
        with logpath.open('w', encoding='utf8') as log:
            process = subprocess.run(command, stdout=log, stderr=log, timeout=600)
        if process.returncode:
            raise ValueError('source worker failed: ' + str(path))
        result = json.loads((Path(spec['folder']) / 'result.json').read_text())
        print(spec['archive'], result['blob'], 'pass' if result['success'] else result.get('error'), flush=True)
        return result

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(invoke, specs))
    write_json(folder / 'results.json', results)
    summary = {'inputs': len(results), 'recovered': sum(r['success'] for r in results),
               'unchanged_sources': sum(r.get('matches_previous_source', False) for r in results),
               'unchanged_pyc': len(results), 'decoder_fingerprint': fingerprint()}
    write_json(folder / 'summary.json', summary)
    print(json.dumps(summary), flush=True)


def publish():
    records = manifests()
    results = json.loads((OUT / 'affected/results.json').read_text())
    regression = json.loads((OUT / 'regression/summary.json').read_text())
    if regression['inputs'] != regression['recovered'] or regression['inputs'] != regression['unchanged_sources']:
        raise ValueError('source regression sample is not clean')
    version = fingerprint()
    if regression['decoder_fingerprint'] != version or any(r['decoder_fingerprint'] != version for r in results):
        raise ValueError('results do not match current tools')
    for archive, manifest in records.items():
        backup = OUT / (archive + '_manifest.before.json')
        if not backup.exists():
            write_json(backup, manifest)
    for result in results:
        archive, blob = result['archive'], result['blob']
        entry = records[archive]['inputs'][blob]
        audit = OUT / 'affected' / archive / Path(blob).stem / 'result.json'
        previous_errors = entry.get('source_recovery', {}).get('previous_errors', entry['errors'])
        entry['source_recovery'] = {'result': str(audit.resolve()), 'sha256': sha(audit),
                                    'previous_errors': previous_errors}
        if not result['success']:
            continue
        source = Path(result['source'])
        if sha(source) != result['source_sha256']:
            raise ValueError('new source integrity failed')
        validate_source(source.read_text(encoding='utf8'), OUT / '.publish-grammar-cache')
        checkpoint = Path(entry['checkpoint'])
        row = json.loads(checkpoint.read_text())
        prior = OUT / 'affected' / archive / Path(blob).stem / 'checkpoint.before.json'
        if not prior.exists():
            write_json(prior, row)
        bytecode = Path(row['pyc'])
        if sha(bytecode) != result['pyc_sha256'] or sha(PUBLISHED / entry['pyc']) != result['pyc_sha256']:
            raise ValueError('preserved bytecode integrity failed')
        stage_source = checkpoint.parent / source.name
        stage_source.write_bytes(source.read_bytes())
        row.update(source=str(stage_source.resolve()), source_sha256=sha(stage_source),
                   source_validated=True, fully_recovered=True, decoder_fingerprint=version)
        for key in ('error', 'error_type', 'failure_stage'):
            row.pop(key, None)
        row['stages'].update(decompile='pass', grammar='pass')
        write_json(checkpoint, row)
        target = PUBLISHED / archive / 'py' / (Path(blob).stem + '.py')
        if target.exists() and sha(target) != result['source_sha256']:
            raise ValueError('refusing to replace an existing different source')
        target.write_bytes(source.read_bytes())
        entry.update(status='success', py=target.relative_to(PUBLISHED).as_posix(),
                     pipeline_stage_reached='grammar', errors=[], decoder_fingerprint=version,
                     verified_with_fingerprint=version)
        entry['stages'].update(decompile='pass', grammar='pass')
        entry['sha256']['py'] = sha(target)
    for archive, manifest in records.items():
        entries = list(manifest['inputs'].values())
        stages, failures = Counter(), Counter()
        for e in entries:
            stages.update(k for k, v in e['stages'].items() if v == 'pass')
            for error in e['errors']:
                key = error['stage'] + ': ' + error['type']
                if error['type'] == 'DecompilationError':
                    key += ': ' + error['message'].splitlines()[0]
                failures[key] += 1
        summary = manifest['summary']
        summary.update(decompiled_py=stages['decompile'], grammar_valid_py=sum(bool(e['py']) for e in entries),
                       failures_by_reason=dict(failures), stages_passed=dict(stages), decoder_fingerprint=version)
        summary['output_bytes']['py'] = sum((PUBLISHED / e['py']).stat().st_size for e in entries if e['py'])
        manifest['source_recovery_updated_utc'] = datetime.now(timezone.utc).isoformat()
        write_json(PUBLISHED / (archive + '_manifest.json'), manifest)
        write_json(ROOT / 'dump/script-decoder/full-recovery' / (archive + '-summary.json'), summary)
    verify()


def verify():
    counts = Counter()
    for archive, manifest in manifests().items():
        for entry in manifest['inputs'].values():
            if sha(Path(entry['source_path'])) != entry['source_sha256']:
                raise ValueError('input blob changed')
            counts['unchanged_blobs'] += 1
            for kind in ('pyc', 'py'):
                if entry[kind]:
                    if sha(PUBLISHED / entry[kind]) != entry['sha256'][kind]:
                        raise ValueError('published hash mismatch')
                    counts['verified_' + kind] += 1
    write_json(OUT / 'integrity.json', dict(counts))
    print(json.dumps(dict(counts)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('affected', 'regression', 'publish', 'verify', 'worker'))
    parser.add_argument('--spec', type=Path)
    args = parser.parse_args()
    if args.action == 'worker':
        worker(json.loads(args.spec.read_text()))
    elif args.action == 'publish':
        publish()
    elif args.action == 'verify':
        verify()
    else:
        run(sample=args.action == 'regression')
