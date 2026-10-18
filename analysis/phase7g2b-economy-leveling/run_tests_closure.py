"""7G-2B closure acceptance suite: redacted publication pins, no unredacted proposal reads.

Supersedes run_tests_rescoped.py as the active runner after owner decision F8. That runner,
its records and every earlier pin file stay unchanged; its guard functions are reused only
after its exact bytes are verified.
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
CONT = PHASE / 'continuation'
CLOSURE = PHASE / 'closure'
BASE = ROOT / 'analysis/phase7g2a-match-runtime'
sys.path.insert(0, str(ROOT))
RESCOPED_RUNNER_SHA256 = '2d6004d7a9f87938477c3d3c794547cae350fe0207563cb210adc110f727c231'
REDACTION_SHA256 = '6989567b9964727aec7be30a54e7d5c3fef4e043ba16db0af688ed941b07156f'
CURRENT_PINS_SHA256 = '46b1de1d59e0c0bfafa349051feeb1b68aa82a566c5885170d9ed1d3601a91e5'
PROPOSAL = 'analysis/phase7g2b-economy-leveling/supersession_proposal.md'
ENTRY_EXEMPT = frozenset((PROPOSAL,))
FORBIDDEN = (str(PHASE / 'private/closure/supersession_proposal.unredacted.md'),
             str(PHASE / 'private/continuation/deepseek-before' / PROPOSAL))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rescoped():
    path = PHASE / 'run_tests_rescoped.py'
    if sha(path) != RESCOPED_RUNNER_SHA256:
        raise ValueError('reused rescoped runner changed')
    spec = importlib.util.spec_from_file_location('rescoped_runner_reused', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normal(path):
    return os.path.normcase(os.path.abspath(os.fsdecode(path)))


def read_guard(opened):
    forbidden = frozenset(normal(path) for path in FORBIDDEN)

    def hook(event, args):
        if event != 'open' or not args or isinstance(args[0], int) or args[0] is None:
            return
        path = normal(args[0])
        if path in forbidden:
            raise PermissionError('unredacted proposal read is forbidden in the active runner')
        opened.add(path)
    return hook


def check_redaction(root=ROOT):
    base = rescoped()
    record = base.pinned_json(root / 'analysis/phase7g2b-economy-leveling/closure/redaction_record.json',
                              REDACTION_SHA256)
    if record['path'] != PROPOSAL or sha(root / PROPOSAL) != record['redacted_sha256']:
        raise ValueError('published proposal is not the pinned redaction')
    return record


def verify():
    base = rescoped()
    redaction = check_redaction()
    phase = base.phase_targets()
    supersession = base.pinned_json(BASE / 'test_supersession.json', base.BASE_SUPERSESSION_SHA256)
    inherited = {supersession['target']: (supersession['original_sha256'], supersession['current_sha256'])}
    inherited.update({name: (entry['original_sha256'], entry['current_sha256'])
                      for name, entry in supersession['manifests'].items()})
    if set(inherited) != base.BASE_TARGETS:
        raise ValueError('historical 7G-2A target set changed')
    current = base.pinned_json(CLOSURE / 'current_hashes_v4.json', CURRENT_PINS_SHA256)
    if current.get(PROPOSAL) != redaction['redacted_sha256']:
        raise ValueError('current pins do not carry the redacted proposal')
    for name, expected in current.items():
        if sha(ROOT / name) != expected:
            raise ValueError('current implementation/tool pin changed: ' + name)
    counts = {}
    for manifest in ('preserved_hashes.json', 'implementation_hashes.json'):
        rows = json.loads((BASE / manifest).read_text())
        for name, value in rows.items():
            expected = value['sha256'] if isinstance(value, dict) else value
            actual = sha(ROOT / name)
            if actual == expected or (inherited | phase).get(name) == (expected, actual):
                continue
            if (manifest == 'implementation_hashes.json' and name in (
                    'server/combat_gateway/combat_damage.py', 'server/combat_gateway/match_runtime.py')
                    and current.get(name) == actual):
                continue
            raise ValueError('historical pin changed without approval: ' + name)
        counts[manifest] = len(rows)
    entries = json.loads((CONT / 'entry_hashes.json').read_text())
    if entries[PROPOSAL] != redaction['original_sha256']:
        raise ValueError('entry snapshot does not record the redacted original')
    for name, expected in entries.items():
        if name in ENTRY_EXEMPT:
            continue
        if sha(PHASE / 'private/continuation/deepseek-before' / name) != expected:
            raise ValueError('entry snapshot changed: ' + name)
    return counts | dict(current=len(current), superseded_tests=sorted(phase),
                         entry_snapshot_verified=len(entries) - len(ENTRY_EXEMPT),
                         entry_snapshot_exempt=sorted(ENTRY_EXEMPT),
                         redacted_proposal_sha256=redaction['redacted_sha256'])


def ignored_reads(opened):
    """Group repository files read during the run that a fresh checkout would not contain."""
    root = normal(ROOT)
    relative = sorted(os.path.relpath(path, root).replace('\\', '/') for path in opened
                      if path.startswith(root + os.sep) and os.path.isfile(path))
    # NUL-separated bytes: Windows text pipes would append CR to every path.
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
            key = '/'.join(parts[:parts.index('private') + 1]) + '/' + (
                parts[parts.index('private') + 1] if len(parts) > parts.index('private') + 2 else '')
        else:
            key = '/'.join(parts[:2])
        groups[key] = groups.get(key, 0) + 1
    return ignored, dict(sorted(groups.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid record label')
    record_path = CLOSURE / ('tests-' + args.label + '.json')
    log_path = PHASE / 'private/closure' / ('tests-closure-' + args.label + '.txt')
    reads_path = PHASE / 'private/closure' / ('ignored-reads-' + args.label + '.json')
    if record_path.exists() or log_path.exists() or reads_path.exists():
        raise ValueError('reruns require a fresh label')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    runner_sha = sha(Path(__file__))
    opened = set()
    sys.addaudithook(read_guard(opened))
    base = rescoped()
    pins = verify()
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / folder / 'tests'), top_level_dir=str(ROOT))
               for folder in ('persistence', 'combat_gateway')]
    counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'),
                      (suite.countTestCases() for suite in suites)))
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
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(
            unittest.TestSuite(suites))
    golden_sha, golden_error = None, None
    try:
        golden_sha = base.golden()
    except Exception as error:
        golden_error = type(error).__name__ + ': ' + str(error)[:400]
    ignored, groups = ignored_reads(opened)
    reads_path.write_text(json.dumps(ignored, indent=1) + '\n')
    forbidden_read = any(normal(path) in opened for path in FORBIDDEN)
    passed = (result.wasSuccessful() and not result.skipped and not result.unexpectedSuccesses
              and len(result.expectedFailures) == 1
              and 'test_phase7d1_review' in str(result.expectedFailures[0][0])
              and golden_error is None and not forbidden_read)
    record = dict(implementer='Opus closure pass after owner decisions F1/F8',
        timestamp_utc=datetime.now(timezone.utc).isoformat(), label=args.label,
        tests_run=result.testsRun, successful_tests=result.testsRun - len(result.expectedFailures)
            - len(result.failures) - len(result.errors) - len(result.skipped),
        passed=passed, suite_counts=counts, source_pins=pins, runner_sha256=runner_sha,
        golden_sha256=golden_sha, golden_error=golden_error, fixture_clock_cleanup=clock_changes,
        unredacted_proposal_read=forbidden_read,
        ignored_repository_reads=dict(files=len(ignored), groups=groups,
            limitation='In-process audit hook; files read only by child processes are not listed'),
        failures=[str(test) for test, _ in result.failures], errors=[str(test) for test, _ in result.errors],
        skipped=[str(test) for test, _ in result.skipped],
        expected_failures=[str(test) for test, _ in result.expectedFailures],
        unexpected_successes=[str(test) for test in result.unexpectedSuccesses],
        real_postgresql_integration=True)
    record_path.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
