"""Owner-approved current full suite; historical runners and records stay immutable."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent
CONT = PHASE / 'continuation'
BASE = ROOT / 'analysis/phase7g2a-match-runtime'
sys.path.insert(0, str(ROOT))
APPROVAL_SHA256 = '36c9f6aad7fff006cfffeafd7665347204c2560e392118f7b1343f1997a6ce70'
SUPERSESSION_SHA256 = '6aa307990d5c40c65ec22973db96e0d1da5ec7c034fe38abf12d45429f20e72e'
BASE_SUPERSESSION_SHA256 = '342f610f72a1ce2a0ce465bf69b173ee4118bd0a009d4956d08bd0b77185135e'
CURRENT_PINS_SHA256 = '9e42f82ad555334edf1209e164d0fa4fe2165122fe639cfb18ca0280de5c3731'
CURRENT_PINS_FILE = 'current_hashes_v3.json'
KNOWN_CLOCK_LEAKS = frozenset((
    'server.combat_gateway.tests.test_phase7g2a_runtime.RaceTests.test_two_clients_poll_while_input_and_teardown_race',
    'server.combat_gateway.tests.test_phase7g2a_runtime.RaceTests.test_concurrent_drivers_reproduce_the_single_driver_journal',
    'server.combat_gateway.tests.test_phase7g2a_runtime.JournalTests.test_paired_frames_match_the_sealed_prechange_bytes'))
TARGETS = frozenset(('server/combat_gateway/tests/test_phase7g1_match_end.py',
                     'server/combat_gateway/tests/test_phase7g2a_runtime.py'))
BASE_TARGETS = frozenset((
    'analysis/phase7d2-removal-lifecycle/closure7d1_test_hashes.json',
    'analysis/phase7e1-combat-entity-lifecycle/closure7d2_test_hashes.json',
    'analysis/phase7f1-direct-damage/inherited_test_hashes.json',
    'analysis/phase7f2-organic-basic-attack/baseline_evidence_hashes.json',
    'analysis/phase7f2-organic-basic-attack/inherited_test_hashes.json',
    'analysis/phase7g1-match-end/baseline_evidence_hashes.json',
    'analysis/phase7g1-match-end/inherited_test_hashes.json',
    'server/combat_gateway/tests/test_peer_layers.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pinned_json(path, expected):
    if sha(path) != expected:
        raise ValueError('pinned record changed: ' + str(path))
    return json.loads(path.read_text())


def phase_targets(root=ROOT):
    phase = root / 'analysis/phase7g2b-economy-leveling'
    approval = pinned_json(phase / 'continuation/owner_approval.json', APPROVAL_SHA256)
    for name, expected in approval['plans'].items():
        if sha(phase / name) != expected:
            raise ValueError('approved plan changed: ' + name)
    record = pinned_json(phase / 'continuation/test_supersession.json', SUPERSESSION_SHA256)
    if set(record['targets']) != TARGETS or record['owner_approval_sha256'] != APPROVAL_SHA256:
        raise ValueError('approved test target set changed')
    for name, entry in record['targets'].items():
        if sha(root / entry['original_path']) != entry['original_sha256']:
            raise ValueError('historical test original changed: ' + name)
        if sha(root / name) != entry['current_sha256']:
            raise ValueError('approved current test changed: ' + name)
    return {name: (entry['original_sha256'], entry['current_sha256'])
            for name, entry in record['targets'].items()}


def restore_fixture_clock(test_id, original):
    if time.monotonic_ns is original:
        return False
    if test_id not in KNOWN_CLOCK_LEAKS or not isinstance(time.monotonic_ns, Mock):
        raise ValueError('unexpected process-global clock mutation: ' + test_id)
    # Concurrent patch contexts in the inherited harness can restore another mock.
    time.monotonic_ns = original
    return True


def verify():
    phase = phase_targets()
    base = pinned_json(BASE / 'test_supersession.json', BASE_SUPERSESSION_SHA256)
    inherited = {base['target']: (base['original_sha256'], base['current_sha256'])}
    inherited.update({name: (entry['original_sha256'], entry['current_sha256'])
                      for name, entry in base['manifests'].items()})
    if set(inherited) != BASE_TARGETS:
        raise ValueError('historical 7G-2A target set changed')
    current = pinned_json(CONT / CURRENT_PINS_FILE, CURRENT_PINS_SHA256)
    for name, expected in current.items():
        if sha(ROOT / name) != expected:
            raise ValueError('current implementation/tool pin changed: ' + name)
    counts = {}
    for manifest in ('preserved_hashes.json', 'implementation_hashes.json'):
        rows = json.loads((BASE / manifest).read_text())
        for name, value in rows.items():
            expected = value['sha256'] if isinstance(value, dict) else value
            actual = sha(ROOT / name)
            if actual == expected:
                continue
            if (inherited | phase).get(name) == (expected, actual):
                continue
            if manifest == 'implementation_hashes.json' and name in (
                    'server/combat_gateway/combat_damage.py', 'server/combat_gateway/match_runtime.py'):
                if current.get(name) == actual:
                    continue
            raise ValueError('historical pin changed without approval: ' + name)
        counts[manifest] = len(rows)
    for name, expected in json.loads((CONT / 'entry_hashes.json').read_text()).items():
        if sha(PHASE / 'private/continuation/deepseek-before' / name) != expected:
            raise ValueError('entry snapshot changed: ' + name)
    return counts | dict(current=len(current), superseded_tests=sorted(phase))


def golden():
    spec = importlib.util.spec_from_file_location('rescoped_goldens', PHASE / 'golden_rescoped.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    clock = time.monotonic_ns
    try:
        data = module.encoded(module.derive())
    finally:
        time.monotonic_ns = clock
    if data != (CONT / 'golden-candidate.json').read_bytes():
        raise ValueError('current replay differs from independently validated review candidate')
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid record label')
    record_path = CONT / ('tests-' + args.label + '.json')
    log_path = PHASE / 'private' / ('tests-rescoped-' + args.label + '.txt')
    if record_path.exists() or log_path.exists():
        raise ValueError('reruns require a fresh label')
    runner_sha = sha(Path(__file__))
    pins = verify()
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / folder / 'tests'), top_level_dir=str(ROOT))
               for folder in ('persistence', 'combat_gateway')]
    counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'),
                      (suite.countTestCases() for suite in suites)))
    diagnostics, clock_changes = [], []
    original_clock = time.monotonic_ns

    class Result(unittest.TextTestResult):
        def addError(self, test, error):
            gateway = getattr(test, 'gateway', None)
            if gateway is not None:
                diagnostics.append(dict(test=str(test), stop_reason=gateway.stop_reason,
                    clock_type=type(time.monotonic_ns).__name__, monotonic_ms=time.monotonic() * 1000,
                    monotonic_ns_ms=time.monotonic_ns() / 1000000,
                    protocol_errors=[row.get('error') for row in getattr(test, 'events', [])
                                     if row.get('event') == 'combat_protocol_or_transport_error']))
            return super().addError(test, error)

        def stopTest(self, test):
            if time.monotonic_ns is not original_clock:
                note = dict(test=str(test), clock_type=type(time.monotonic_ns).__name__)
                try:
                    note['restored'] = restore_fixture_clock(test.id(), original_clock)
                except ValueError:
                    self.addError(test, sys.exc_info())
                    note['unexpected'] = True
                    time.monotonic_ns = original_clock
                clock_changes.append(note)
            return super().stopTest(test)

    with log_path.open('x') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(unittest.TestSuite(suites))
    diagnostic_path = PHASE / 'private' / ('fixture-diagnostics-' + args.label + '.json')
    diagnostic_path.write_text(json.dumps(dict(errors=diagnostics, clock_changes=clock_changes), indent=2) + '\n')
    golden_sha, golden_error = None, None
    try:
        golden_sha = golden()
    except Exception as error:
        golden_error = type(error).__name__ + ': ' + str(error)[:400]
    passed = (result.wasSuccessful() and not result.skipped and not result.unexpectedSuccesses
              and len(result.expectedFailures) == 1
              and 'test_phase7d1_review' in str(result.expectedFailures[0][0])
              and golden_error is None)
    record = dict(implementer='Codex approved continuation; Opus review pending',
        timestamp_utc=datetime.now(timezone.utc).isoformat(), label=args.label,
        tests_run=result.testsRun, successful_tests=result.testsRun - len(result.expectedFailures)
            - len(result.failures) - len(result.errors) - len(result.skipped),
        passed=passed, suite_counts=counts, source_pins=pins,
        approval_sha256=APPROVAL_SHA256, supersession_sha256=SUPERSESSION_SHA256,
        runner_sha256=runner_sha, golden_sha256=golden_sha, golden_error=golden_error,
        fixture_clock_cleanup=clock_changes,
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
