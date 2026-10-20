"""EQ-1 complete regression runner. Always supply a fresh label."""
import argparse
from datetime import datetime, timezone
import json
import os
import re
import sys
import tempfile
import time
import unittest

from preflight import PHASE, ROOT, load, sha, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid label')
    target = PHASE / ('tests-' + args.label + '.json')
    log = PHASE / 'private' / ('tests-' + args.label + '.txt')
    if target.exists() or log.exists():
        raise ValueError('fresh label required')
    entry = verify()
    pin_files = sorted(PHASE.glob('implementation_pins_v*.json'), key=lambda p: int(p.stem.rsplit('v', 1)[1]))
    pin_file = pin_files[-1] if pin_files else None
    pins = json.loads(pin_file.read_text())['pins'] if pin_file else {}
    for name, expected in pins.items():
        if sha(ROOT / name) != expected:
            raise ValueError('EQ-1 implementation pin changed: ' + name)
    prior_path = ROOT / 'analysis/phase7i2-structure-victory'
    prior = load('eq1_inherited_runner', prior_path / 'run_tests.py')
    prior.verify_history()
    replacements = prior.approved_replacements()
    temp = PHASE / 'private/temp'
    temp.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temp)
    os.environ['TEMP'] = os.environ['TMP'] = str(temp)
    h2 = ROOT / 'analysis/phase7h2-organic-hero-combat'
    inherited = load('eq1_h1_guard', ROOT / json.loads((h2 / 'baseline.json').read_text())['latest_runner'])
    sys.addaudithook(inherited.closure().read_guard(set()))
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / name / 'tests'), top_level_dir=str(ROOT))
               for name in ('persistence', 'combat_gateway')]
    if (PHASE / 'tests').exists():
        suites.append(loader.discover(str(PHASE / 'tests')))
    suite = unittest.TestSuite(suites)
    count = suite.countTestCases()
    applied = prior.apply_replacements(suite, replacements)
    original_clock = time.monotonic_ns
    cleanup = inherited.closure().rescoped()
    clock_changes = []

    class Result(unittest.TextTestResult):
        def stopTest(self, test):
            if time.monotonic_ns is not original_clock:
                try:
                    cleanup.restore_fixture_clock(test.id(), original_clock)
                    clock_changes.append(test.id())
                except ValueError:
                    self.addError(test, sys.exc_info())
                    time.monotonic_ns = original_clock
            return super().stopTest(test)

    try:
        with log.open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    finally:
        for node, original, _ in applied:
            setattr(type(node), node._testMethodName, original)
    golden, golden_error = {}, None
    try:
        for folder in (prior_path, h2, ROOT / 'analysis/phase7h1-hero-death-respawn'):
            sys.path.insert(0, str(folder))
        golden = load('eq1_i2_goldens', prior_path / 'golden_structures_v2.py').verify()
        for folder, script, seal in (
            (h2, 'golden_combat.py', 'golden_candidate_v2.json'),
            (ROOT / 'analysis/phase7i1-tower-combat', 'golden_tower.py', 'golden_tower_v2.json')):
            current = load('eq1_' + folder.name.replace('-', '_'), folder / script).encoded()
            if current != (folder / seal).read_bytes():
                raise ValueError('historical component golden changed: ' + seal)
            golden[folder.name] = sha(folder / seal)
        if (PHASE / 'golden_equipment_v1.json').exists():
            sys.path.insert(0, str(PHASE))
            golden['EQ-1'] = load('eq1_equipment_golden', PHASE / 'golden_equipment.py').verify()
    except Exception as error:
        golden_error = type(error).__name__ + ': ' + str(error)[:300]
    verify()
    prior.verify_history()
    for name, expected in pins.items():
        if sha(ROOT / name) != expected:
            raise ValueError('EQ-1 implementation pin changed during tests: ' + name)
    n1 = len(result.expectedFailures) == 1 and 'test_phase7d1_review' in result.expectedFailures[0][0].id()
    record = dict(phase='EQ-1', label=args.label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        baseline_head=entry['head'], runner_sha256=sha(__file__), discovered_tests=count,
        implementation_pins=pin_file.name if pin_file else None,
        implementation_pins_sha256=sha(pin_file) if pin_file else None,
        tests_run=result.testsRun, successful_tests=result.testsRun - len(result.failures)
            - len(result.errors) - len(result.skipped) - len(result.expectedFailures),
        passed=result.wasSuccessful() and n1 and not result.skipped and golden_error is None,
        failures=[t.id() for t, _ in result.failures], errors=[t.id() for t, _ in result.errors],
        skipped=[t.id() for t, _ in result.skipped], expected_failures=[t.id() for t, _ in result.expectedFailures],
        unexpected_successes=[t.id() for t in result.unexpectedSuccesses], excluded_tests=[],
        superseded_tests=replacements, new_supersessions=0, protected_paths=len(entry['protected']),
        golden=golden, golden_error=golden_error, clock_cleanup=clock_changes,
        postgresql_tests_included=True, coverage_complete=result.testsRun == count)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: record[k] for k in ('tests_run', 'successful_tests', 'passed',
        'failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes', 'golden_error')}, indent=2))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
