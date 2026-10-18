"""Phase 7H-1 acceptance suite: versioned runner over the 7G-2B closure guards.

Supersedes nothing. It re-verifies the historical 7G-2A/7G-2B pins, then applies the
7H-1 pin set (`current_hashes.json` + `pin_supersession.json`), which records exactly
which production bytes this milestone changed and why. The 7G-2B closure runner and every
7G-2B record stay byte-identical; only its byte-verified guard functions are reused.

Run:
    .venv\\Scripts\\python.exe analysis/phase7h1-hero-death-respawn/run_tests.py <label>
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent
CLOSURE_PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
BASE = ROOT / 'analysis/phase7g2a-match-runtime'
sys.path.insert(0, str(ROOT))

CLOSURE_RUNNER_SHA256 = 'c5ee3c6239a6b6b7c0cdcc7772f07ff61859723cd9785ab742e4134050937749'
CURRENT_PINS_SHA256 = '8f3196dabca91a5b68e4239a0fbe1885e280828af9f23f4a5112cc1c951bb67e'
SUPERSESSION_SHA256 = '742d2dea836f4411a6e426ac17fe589b15de0b0d70a3d708679eaac5240c21a7'
ALLOWED_CHANGED = frozenset((
    'server/combat_gateway/combat_damage.py',
    'server/combat_gateway/match_runtime.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def closure():
    path = CLOSURE_PHASE / 'run_tests_closure.py'
    if sha(path) != CLOSURE_RUNNER_SHA256:
        raise ValueError('reused 7G-2B closure runner changed')
    spec = importlib.util.spec_from_file_location('closure_runner_reused', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normal(path):
    return os.path.normcase(os.path.abspath(os.fsdecode(path)))


def pinned_json(path, expected):
    """Byte-pinned JSON read that tolerates the historical record's non-UTF-8 byte.

    The accepted 7G-2B ``owner_approval.json`` carries one non-UTF-8 byte, so
    ``Path.read_text()`` fails under ``PYTHONUTF8=1``. The bytes are still pinned, and
    every field this runner reads is ASCII.
    """
    if sha(path) != expected:
        raise ValueError('pinned record changed: ' + str(path))
    raw = path.read_bytes()
    try:
        return json.loads(raw.decode('utf-8'))
    except UnicodeDecodeError:
        return json.loads(raw.decode('cp1252'))


def closure_targets(base):
    """``run_tests_rescoped.phase_targets`` without its locale-dependent reader."""
    phase = CLOSURE_PHASE
    approval = pinned_json(phase / 'continuation/owner_approval.json', base.APPROVAL_SHA256)
    for name, expected in approval['plans'].items():
        if sha(phase / name) != expected:
            raise ValueError('approved plan changed: ' + name)
    record = pinned_json(phase / 'continuation/test_supersession.json', base.SUPERSESSION_SHA256)
    if set(record['targets']) != base.TARGETS or record['owner_approval_sha256'] != base.APPROVAL_SHA256:
        raise ValueError('approved test target set changed')
    return {name: (entry['original_sha256'], entry['current_sha256'])
            for name, entry in record['targets'].items()}


def verify():
    guard = closure()
    redaction = guard.check_redaction()
    base = guard.rescoped()
    supersession = base.pinned_json(BASE / 'test_supersession.json', base.BASE_SUPERSESSION_SHA256)
    inherited = {supersession['target']: (supersession['original_sha256'],
                                          supersession['current_sha256'])}
    inherited.update({name: (entry['original_sha256'], entry['current_sha256'])
                      for name, entry in supersession['manifests'].items()})
    if set(inherited) != base.BASE_TARGETS:
        raise ValueError('historical 7G-2A target set changed')
    phase = closure_targets(base)
    current = base.pinned_json(PHASE / 'current_hashes.json', CURRENT_PINS_SHA256)
    recorded = base.pinned_json(PHASE / 'pin_supersession.json', SUPERSESSION_SHA256)
    if recorded['baseline_pins_sha256'] != sha(CLOSURE_PHASE / 'closure/current_hashes_v4.json'):
        raise ValueError('7G-2B closure pin file changed')
    for name, expected in current.items():
        if sha(ROOT / name) != expected:
            raise ValueError('7H-1 pin changed: ' + name)
    changed = {name for name, entry in recorded['entries'].items()
               if entry['original_sha256'] is not None
               and entry['original_sha256'] != entry['current_sha256']}
    if changed != ALLOWED_CHANGED:
        raise ValueError('unexpected production supersession set: %s' % (sorted(changed),))
    counts = {}
    for manifest in ('preserved_hashes.json', 'implementation_hashes.json'):
        rows = json.loads((BASE / manifest).read_text())
        for name, value in rows.items():
            expected = value['sha256'] if isinstance(value, dict) else value
            actual = sha(ROOT / name)
            if actual == expected or (inherited | phase).get(name) == (expected, actual):
                continue
            if manifest == 'implementation_hashes.json' and name in ALLOWED_CHANGED \
                    and current.get(name) == actual:
                continue
            raise ValueError('historical pin changed without approval: ' + name)
        counts[manifest] = len(rows)
    entries = json.loads((CLOSURE_PHASE / 'continuation/entry_hashes.json').read_text())
    for name, expected in entries.items():
        if name == 'analysis/phase7g2b-economy-leveling/supersession_proposal.md':
            continue
        if sha(CLOSURE_PHASE / 'private/continuation/deepseek-before' / name) != expected:
            raise ValueError('7G-2B entry snapshot changed: ' + name)
    return counts | dict(current=len(current), superseded_tests=sorted(phase),
                         redacted_proposal_sha256=redaction['redacted_sha256'],
                         production_supersession=sorted(changed))


def golden():
    spec = importlib.util.spec_from_file_location('phase7h1_golden', PHASE / 'golden_hero_death.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    clock = time.monotonic_ns
    try:
        data = module.encoded(module.derive())
    finally:
        time.monotonic_ns = clock
    if data != (PHASE / 'golden_candidate.json').read_bytes():
        raise ValueError('7H-1 golden replay differs from the recorded candidate')
    value = json.loads(data)
    return dict(sha256=hashlib.sha256(data).hexdigest(),
                scenarios=len(value['scenarios']),
                frames={name: len(body['frames']) for name, body in value['scenarios'].items()},
                sealed_7g2b=value['sealed_7g2b'])


def ignored_reads(opened):
    root = normal(ROOT)
    relative = sorted(os.path.relpath(path, root).replace('\\', '/') for path in opened
                      if path.startswith(root + os.sep) and os.path.isfile(path))
    result = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                            input='\0'.join(relative).encode(), capture_output=True)
    if result.returncode not in (0, 1):
        raise ValueError('git check-ignore failed')
    ignored = sorted({name for name in result.stdout.decode().split('\0') if name})
    groups = {}
    for name in ignored:
        parts = name.split('/')
        if '__pycache__' in parts:
            key = '**/__pycache__'
        elif 'private' in parts:
            index = parts.index('private')
            key = '/'.join(parts[:index + 1]) + '/' + (parts[index + 1] if len(parts) > index + 2 else '')
        else:
            key = '/'.join(parts[:2])
        groups[key] = groups.get(key, 0) + 1
    return ignored, dict(sorted(groups.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('--exclude', action='append', default=[],
                        help='test id prefix to omit; every omission is recorded')
    parser.add_argument('--exclude-reason', default=None,
                        help='why the omitted tests cannot run in this environment')
    args = parser.parse_args()
    if args.exclude and not args.exclude_reason:
        raise ValueError('an exclusion needs a recorded reason')
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid record label')
    record_path = PHASE / ('tests-' + args.label + '.json')
    log_path = PHASE / 'private' / ('tests-' + args.label + '.txt')
    reads_path = PHASE / 'private' / ('ignored-reads-' + args.label + '.json')
    if record_path.exists() or log_path.exists() or reads_path.exists():
        raise ValueError('reruns require a fresh label')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    runner_sha = sha(Path(__file__))
    opened = set()
    sys.addaudithook(closure().read_guard(opened))
    pins = verify()
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / folder / 'tests'), top_level_dir=str(ROOT))
               for folder in ('persistence', 'combat_gateway')]

    def flatten(suite):
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                yield from flatten(item)
            else:
                yield item

    excluded = []
    kept = []
    for suite in suites:
        for test in flatten(suite):
            if any(test.id().startswith(prefix) for prefix in args.exclude):
                excluded.append(test.id())
            else:
                kept.append(test)
    suite = unittest.TestSuite(kept)
    counts = dict(total=len(kept), excluded=len(excluded))
    base = closure().rescoped()
    clock_changes = []
    original_clock = time.monotonic_ns

    class Result(unittest.TextTestResult):
        def stopTest(self, test):
            if time.monotonic_ns is not original_clock:
                note = dict(test=str(test), clock_type=type(time.monotonic_ns).__name__)
                try:
                    note['restored'] = base.restore_fixture_clock(test.id(), original_clock)
                except ValueError:
                    self.addError(test, sys.exc_info())
                    note['unexpected'] = True
                    time.monotonic_ns = original_clock
                clock_changes.append(note)
            return super().stopTest(test)

    with log_path.open('x') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    golden_result, golden_error = None, None
    try:
        golden_result = golden()
    except Exception as error:
        golden_error = type(error).__name__ + ': ' + str(error)[:400]
    ignored, groups = ignored_reads(opened)
    reads_path.write_text(json.dumps(ignored, indent=1) + '\n')
    passed = (result.wasSuccessful() and not result.skipped and not result.unexpectedSuccesses
              and len(result.expectedFailures) == 1
              and 'test_phase7d1_review' in str(result.expectedFailures[0][0])
              and golden_error is None)
    record = dict(phase='7H-1', label=args.label,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        tests_run=result.testsRun,
        successful_tests=result.testsRun - len(result.expectedFailures)
            - len(result.failures) - len(result.errors) - len(result.skipped),
        passed=passed, suite_counts=counts, source_pins=pins, runner_sha256=runner_sha,
        excluded_tests=sorted(excluded), exclusion_reason=args.exclude_reason,
        coverage_complete=not excluded,
        golden=golden_result, golden_error=golden_error,
        fixture_clock_cleanup=clock_changes,
        ignored_repository_reads=dict(files=len(ignored), groups=groups,
            limitation='In-process audit hook; files read only by child processes are not listed'),
        failures=[str(test) for test, _ in result.failures],
        errors=[str(test) for test, _ in result.errors],
        skipped=[str(test) for test, _ in result.skipped],
        expected_failures=[str(test) for test, _ in result.expectedFailures],
        unexpected_successes=[str(test) for test in result.unexpectedSuccesses],
        real_postgresql_integration=True, persisted=False)
    record_path.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({key: record[key] for key in (
        'tests_run', 'successful_tests', 'passed', 'suite_counts', 'failures', 'errors',
        'skipped', 'expected_failures', 'unexpected_successes', 'golden_error')}, indent=1))
    if golden_result:
        print(json.dumps({key: golden_result[key] for key in ('sha256', 'scenarios', 'frames')}))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
