"""Inventory, run isolated archive batches, and publish recovery artifacts as data."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from msw_batch import write_json, fingerprint, cached_success
from msw_normalize import OPCODE_MAP, SUPER

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'dump/script-decoder/full-recovery'
OUT = ROOT / 'recovered-client'
INPUTS = {
    'original': ROOT / 'tools/denpk2/extracted-original-backup/blobs',
    'revival': ROOT / 'revival-extracted/extracted/blobs',
}
PARTS = 8


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory):
    return [{'input': str(p.resolve()), 'blob': p.name, 'size': p.stat().st_size,
             'sha256': sha(p), 'header': p.read_bytes()[:2].hex()}
            for p in sorted(directory.iterdir()) if p.is_file()]


def prepare():
    WORK.mkdir(parents=True, exist_ok=True)
    for name, directory in INPUTS.items():
        rows = inventory(directory)
        target = WORK / (name + '-inputs-before.json')
        if target.exists():
            if json.loads(target.read_text()) != rows:
                raise ValueError('source inventory changed: ' + name)
        else:
            write_json(target, rows)
        if any(row['header'] not in ('aa5b', 'cfc3') for row in rows):
            raise ValueError('unexpected input header in ' + name)
        for part in range(PARTS):
            folder = WORK / name / ('part%d' % part)
            folder.mkdir(parents=True, exist_ok=True)
            write_json(folder / 'inputs.json', [row['input'] for row in rows[part::PARTS]])
        print(name, len(rows), 'inputs', sum(row['size'] for row in rows), 'bytes', flush=True)
    baseline = Counter()
    for name in ('final300', 'final35'):
        for row in json.loads((ROOT / 'dump/script-decoder/coverage300' / name / 'report.json').read_text()):
            baseline.update({int(k): v for k, v in row.get('opcodes', {}).items()})
    write_json(WORK / 'baseline-opcodes.json', dict(sorted(baseline.items())))


def run(name, failed_only=False):
    def part_job(part):
        folder = WORK / name / ('part%d' % part)
        manifest = folder / 'inputs.json'
        prefix = 'retry-' if failed_only else ''
        if failed_only:
            paths = json.loads(manifest.read_text())
            paths = [p for p in paths if not json.loads(
                (folder / 'outputs' / Path(p).stem / 'result.json').read_text()).get('fully_recovered')]
            if not paths: return 0
            manifest = folder / 'retry-inputs.json'
            write_json(manifest, paths)
        command = [sys.executable, str(ROOT / 'tools/msw_script_decoder.py'), '--batch',
                   '--manifest', str(manifest), '--out', str(folder / 'outputs')]
        if failed_only: command.extend(('--timeout', '600'))
        write_json(folder / (prefix + 'launch-command.json'), command)
        with (folder / (prefix + 'run.log')).open('a', encoding='utf8') as log:
            result = subprocess.run(command, stdout=log, stderr=log)
        write_json(folder / (prefix + 'exit.json'), {'returncode': result.returncode,
                                       'completed_utc': datetime.now(timezone.utc).isoformat()})
        print(name, part, 'completed, exit', result.returncode, flush=True)
        return result.returncode
    with ThreadPoolExecutor(max_workers=PARTS) as pool:
        codes = list(pool.map(part_job, range(PARTS)))
    return int(any(codes))


def publish(name):
    before = json.loads((WORK / (name + '-inputs-before.json')).read_text())
    after = inventory(INPUTS[name])
    if before != after: raise ValueError('source inventory changed: ' + name)
    write_json(WORK / (name + '-inputs-after.json'), after)
    rows = []
    counts = Counter()
    stages = Counter()
    failures = Counter()
    size = Counter()
    decoder_version = fingerprint()
    from msw_script_decoder import validate_source, PY27_HEADER
    from msw_marshal27 import Marshal27
    from msw_normalize import validate_code
    for index, item in enumerate(before):
        staging = WORK / name / ('part%d' % (index % PARTS)) / 'outputs'
        row = json.loads((staging / Path(item['blob']).stem / 'result.json').read_text())
        if not row.get('fully_recovered') and not row.get('failure_stage'):
            raise ValueError('input has no completed result: ' + item['blob'])
        if row.get('sha256') != item['sha256']: raise ValueError('checkpoint input hash mismatch')
        counts.update({int(k): v for k, v in row.get('opcodes', {}).items()})
        for stage, state in row['stages'].items():
            if state == 'pass': stages[stage] += 1
        entry = {'source_blob': item['blob'], 'source_path': item['input'],
                 'source_sha256': item['sha256'], 'input_size': item['size'],
                 'virtual_filename': row.get('filename'), 'payload_kind': row.get('payload_kind'),
                 'status': 'success' if row.get('fully_recovered') else 'failure',
                 'stages': row['stages'], 'pipeline_stage_reached': row.get('failure_stage', 'grammar'),
                 'py': None, 'pyc': None, 'sha256': {},
                 'warnings': [{'message': warning} for warning in row.get('warnings', [])], 'errors': [],
                 'opcode_issues': row.get('unmapped_opcodes', []),
                 'code_objects': row.get('code_objects', 0),
                 'normalized_instructions': row.get('instructions', 0),
                 'opcodes': row.get('opcodes', {}), 'superinstructions': row.get('superinstructions', 0),
                 'decoder_fingerprint': row.get('decoder_fingerprint'),
                 'verified_with_fingerprint': decoder_version,
                 'checkpoint': str((staging / Path(item['blob']).stem / 'result.json').resolve())}
        if row.get('fully_recovered') and cached_success(
                Path(item['input']), staging, 'auto', row['decoder_fingerprint']) is None:
            raise ValueError('successful checkpoint failed integrity checks')
        for artifact, key, hashkey in (('py', 'source', 'source_sha256'), ('pyc', 'pyc', 'pyc_sha256')):
            if artifact == 'py' and not row.get('fully_recovered'): continue
            if key not in row: continue
            src = Path(row[key])
            if sha(src) != row[hashkey]: raise ValueError('artifact hash mismatch')
            if artifact == 'py':
                validate_source(src.read_text(encoding='utf8'), WORK / '.grammar-cache')
            else:
                data = src.read_bytes()
                if data[:8] != PY27_HEADER: raise ValueError('invalid normalized pyc header')
                reader = Marshal27(data[8:])
                reader.load()
                instructions = sum(validate_code(code.co_code, code) for code in reader.codes)
                if instructions != row['instructions']: raise ValueError('instruction count changed')
            target = OUT / name / artifact / (Path(item['blob']).stem + '.' + artifact)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
            if sha(target) != row[hashkey]: raise ValueError('published artifact hash mismatch')
            entry[artifact] = target.relative_to(OUT).as_posix()
            entry['sha256'][artifact] = row[hashkey]
            size[artifact] += target.stat().st_size
        if row.get('error'):
            entry['errors'].append({'stage': row.get('failure_stage'), 'type': row.get('error_type'),
                                    'message': row['error']})
            reason = row.get('failure_stage', 'worker') + ': ' + row.get('error_type', 'Error')
            if row.get('error_type') == 'DecompilationError':
                reason += ': ' + row['error'].splitlines()[0]
            failures[reason] += 1
        for logname in ('decompile.log', 'decompile-error.log', 'normalized.dis.txt'):
            log = staging / Path(item['blob']).stem / logname
            if log.exists() and log.stat().st_size:
                entry['warnings'].append({'diagnostic': str(log.resolve()), 'sha256': sha(log)})
        rows.append(entry)
        if (index + 1) % 500 == 0 or index + 1 == len(before):
            print(name, 'verified and published', index + 1, '/', len(before), flush=True)
    baseline = {int(k): v for k, v in json.loads((WORK / 'baseline-opcodes.json').read_text()).items()}
    observed = set(counts) & set(OPCODE_MAP)
    summary = {'total_inputs': len(rows), 'decoded': stages['marshal'],
               'normalized_pyc': sum(bool(r['pyc']) for r in rows),
               'decompiled_py': stages['decompile'], 'grammar_valid_py': sum(bool(r['py']) for r in rows),
               'failures_by_reason': dict(failures), 'code_objects': sum(r['code_objects'] for r in rows),
               'normalized_instructions': sum(r['normalized_instructions'] for r in rows),
               'regular_opcode_coverage_before': len(set(baseline) & set(OPCODE_MAP)),
               'regular_opcode_coverage_archive': len(observed),
               'regular_opcode_coverage_after': len((observed | set(baseline)) & set(OPCODE_MAP)),
               'regular_mappings': len(OPCODE_MAP),
               'newly_observed_mappings': ['0x%02x' % k for k in sorted(observed - set(baseline))],
               'superinstructions': {('0x%02x' % k): counts[k] for k in SUPER if counts[k]},
               'newly_observed_superinstructions': ['0x%02x' % k for k in
                                                    sorted((set(counts) & set(SUPER)) - set(baseline))],
               'unknown_opcodes': ['0x%02x' % k for k in sorted(set(counts) - set(OPCODE_MAP) - set(SUPER))],
               'output_bytes': dict(size), 'source_inputs_unchanged': before == after,
               'decoder_fingerprint': decoder_version, 'stages_passed': dict(stages)}
    manifest = {'archive': name, 'source_directory': str(INPUTS[name]),
                'created_utc': datetime.now(timezone.utc).isoformat(), 'summary': summary,
                'inputs': {r['source_blob']: r for r in rows}}
    write_json(OUT / (name + '_manifest.json'), manifest)
    write_json(WORK / (name + '-summary.json'), summary)
    print(json.dumps({name: summary}, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'original', 'retry-original', 'revival',
                                         'retry-revival', 'publish', 'publish-revival'))
    args = parser.parse_args()
    if args.action == 'prepare': prepare()
    elif args.action == 'publish':
        for name in INPUTS: publish(name)
    elif args.action == 'publish-revival': publish('revival')
    elif args.action == 'retry-original': sys.exit(run('original', failed_only=True))
    elif args.action == 'retry-revival': sys.exit(run('revival', failed_only=True))
    else: sys.exit(run(args.action))
