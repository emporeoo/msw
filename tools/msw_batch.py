"""Explicit recovery job scheduling, verified resume records, and isolated workers."""

import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys


def fingerprint():
    digest = hashlib.sha256()
    directory = Path(__file__).parent
    for name in ('msw_script_decoder.py', 'msw_batch.py', 'msw_normalize.py', 'msw_opcode_map.json',
                 'msw_marshal27.py', 'msw_rotor.py', 'msw_decompiler.py'):
        digest.update(name.encode())
        digest.update((directory / name).read_bytes())
    for package in ('xdis', 'uncompyle6', 'fissix'):
        digest.update((package + '=' + version(package)).encode())
    return digest.hexdigest()


def write_json(path, data):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(data, indent=2), encoding='utf8')
    temporary.replace(path)


def validate_paths(paths, output):
    output = output.resolve()
    if len({path.stem for path in paths}) != len(paths): raise ValueError('input stems must be unique')
    for path in paths:
        resolved = path.resolve()
        if (output == resolved or output in resolved.parents or output == resolved.parent or
                resolved.parent in output.parents):
            raise ValueError('output must be separate from source blob directories')
    return output


def cached_success(path, output, stage, decoder_fingerprint, keep=False):
    folder = output / path.stem
    try:
        row = json.loads((folder / 'result.json').read_text(encoding='utf8'))
        source = Path(row['source']).resolve()
        if not row.get('fully_recovered') or not row.get('source_validated'): return None
        if row.get('stages', {}).get('grammar') != 'pass': return None
        if row.get('input_stage') != stage or row.get('decoder_fingerprint') != decoder_fingerprint: return None
        if Path(row['input']).resolve() != path.resolve() or source.parent != folder.resolve(): return None
        if row['sha256'] != hashlib.sha256(path.read_bytes()).hexdigest(): return None
        if row['source_sha256'] != hashlib.sha256(source.read_bytes()).hexdigest(): return None
        bytecode = Path(row['pyc']).resolve()
        if bytecode != (folder / 'normalized.pyc').resolve(): return None
        if row['pyc_sha256'] != hashlib.sha256(bytecode.read_bytes()).hexdigest(): return None
        if keep and any(not (folder / name).is_file() for name in
                        ('decrypted.marshal', 'normalized.marshal', 'normalized.pyc')): return None
        return dict(row, skipped=True)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def isolated_worker(path, output, stage, keep, timeout):
    result_file = output / path.stem / 'result.json'
    result_file.unlink(missing_ok=True)
    command = [sys.executable, str(Path(__file__).with_name('msw_script_decoder.py')),
               str(path), '--out', str(output), '--input-stage', stage]
    if keep: command.append('--keep-intermediates')
    timed_out = False
    try:
        completed = subprocess.run(command, capture_output=True, text=True, encoding='utf8',
                                   errors='replace', timeout=timeout)
        diagnostic = completed.stdout + completed.stderr
    except subprocess.TimeoutExpired:
        timed_out = True
        diagnostic = 'worker exceeded %s seconds' % timeout
    try:
        row = json.loads(result_file.read_text(encoding='utf8'))
    except (OSError, ValueError):
        row = None
    if row is None:
        row = {'input': str(path.resolve()), 'stages': {}, 'success': False, 'fully_recovered': False}
        stage_name = 'worker'
    else:
        stage_name = 'decompile' if row.get('success') else 'worker'
    if timed_out or ('failure_stage' not in row and not row.get('fully_recovered')):
        row.update(failure_stage=stage_name, error_type='TimeoutError' if timed_out else 'WorkerError',
                   error=diagnostic[-4000:], fully_recovered=False, source_validated=False)
        row['stages'][stage_name] = 'fail'
        result_file.parent.mkdir(parents=True, exist_ok=True)
        write_json(result_file, row)
    return row, command


def run_jobs(paths, output, stage='auto', keep=False, resume=False, isolated=False, timeout=120):
    from msw_script_decoder import process, rotor_key
    from msw_rotor import Rotor
    output = validate_paths(paths, output)
    output.mkdir(parents=True, exist_ok=True)
    decoder_fingerprint = fingerprint()
    rotor = Rotor(rotor_key())
    rows, commands = [], []
    for index, path in enumerate(paths, 1):
        row = cached_success(path, output, stage, decoder_fingerprint, keep) if resume else None
        if row is None:
            if isolated:
                row, command = isolated_worker(path, output, stage, keep, timeout)
                commands.append(command)
            else:
                row = process(path, output, stage, rotor, keep)
            row['skipped'] = False
        rows.append(row)
        status = 'skipped' if row['skipped'] else 'source' if row.get('fully_recovered') else row.get('failure_stage', 'failed')
        print('%d/%d %s: %s%s' % (index, len(paths), path.name, status,
              ('; ' + row['error'].splitlines()[0][:180]) if row.get('error') else ''), flush=True)
        # Per-file checkpoints retain progress between aggregate report writes.
        if index % 25 == 0 or index == len(paths):
            write_json(output / 'report.json', rows)
            if isolated: write_json(output / 'commands.json', commands)
    return rows
