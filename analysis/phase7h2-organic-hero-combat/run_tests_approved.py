"""Full regression with exactly five owner-approved, versioned contract replacements."""
import argparse
from datetime import datetime, timezone
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import unittest

from baseline import ROOT, PHASE, load, sha
from contract_replacements import REPLACEMENTS
from pin_implementation import verify_history

sys.path.insert(0, str(ROOT))
APPROVAL_SHA256 = 'ab905b86717869741d5277d43fa9600a9d8f1f17e2a45ae3adad8c43c2a72350'


def replace_contracts(suite):
    approval_path = PHASE / 'owner_approval.json'
    if sha(approval_path) != APPROVAL_SHA256:
        raise ValueError('owner approval changed')
    approval = json.loads(approval_path.read_text())
    if (approval['replacements'] != REPLACEMENTS or len(REPLACEMENTS) != 5
            or sha(PHASE / 'TEST_SUPERSESSION_PROPOSAL.md') != approval['proposal_sha256']):
        raise ValueError('approved five-case contract set changed')
    found = []

    def visit(node):
        if isinstance(node, unittest.TestSuite):
            for child in node:
                visit(child)
            return
        if node.id() not in REPLACEMENTS:
            return
        replacement = REPLACEMENTS[node.id()]
        module_name, class_name, method_name = replacement.rsplit('.', 2)
        method = getattr(getattr(importlib.import_module(module_name), class_name), method_name)
        original = getattr(type(node), node._testMethodName)
        found.append((node, original, method))

    visit(suite)
    if len(found) != 5 or {node.id() for node, _, _ in found} != set(REPLACEMENTS):
        raise ValueError('discovery no longer contains exactly the approved historical slots')
    for node, _, method in found:
        setattr(type(node), node._testMethodName, method)
    return found


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('--pins', type=int, required=True)
    args = cli.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid label')
    record_path = PHASE / ('tests-' + args.label + '.json')
    log_path = PHASE / 'private' / ('tests-' + args.label + '.txt')
    if record_path.exists() or log_path.exists():
        raise ValueError('fresh label required')
    baseline = verify_history()
    temp = PHASE / 'private/temp'
    temp.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temp)
    os.environ['TEMP'] = os.environ['TMP'] = str(temp)
    pin_path = PHASE / ('implementation_pins_v%d.json' % args.pins)
    pins = json.loads(pin_path.read_text())
    for name, expected in pins['pins'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('implementation pin changed: ' + name)
    prior = load('h1_runner_approved_reuse', ROOT / baseline['latest_runner'])
    sys.addaudithook(prior.closure().read_guard(set()))
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / folder / 'tests'), top_level_dir=str(ROOT))
               for folder in ('persistence', 'combat_gateway')]
    suite = unittest.TestSuite(suites)
    total = suite.countTestCases()
    replacements = replace_contracts(suite)
    original_clock = time.monotonic_ns
    cleanup = prior.closure().rescoped()
    clock_changes = []

    class Result(unittest.TextTestResult):
        def getDescription(self, test):
            text = super().getDescription(test)
            return text + (' [approved replacement: ' + REPLACEMENTS[test.id()] + ']'
                           if test.id() in REPLACEMENTS else '')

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
        with log_path.open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    finally:
        for node, original, _ in replacements:
            setattr(type(node), node._testMethodName, original)
    golden_result, golden_error = None, None
    try:
        golden_result = prior.golden()
        current_golden = load('h2_approved_goldens', PHASE / 'golden_combat.py').encoded()
        if current_golden != (PHASE / 'golden_candidate_v2.json').read_bytes():
            raise ValueError('7H-2 golden replay changed')
        golden_result['phase7h2_scenarios'] = 5
        golden_result['phase7h2_sha256'] = __import__('hashlib').sha256(current_golden).hexdigest()
    except Exception as error:
        golden_error = type(error).__name__ + ': ' + str(error)[:300]
    verify_history()
    expected_n1 = len(result.expectedFailures) == 1 and 'test_phase7d1_review' in str(result.expectedFailures[0][0])
    record = dict(phase='7H-2', label=args.label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        runner_sha256=sha(Path(__file__)), implementation_pins_sha256=sha(pin_path),
        discovered_tests=total, tests_run=result.testsRun,
        successful_tests=result.testsRun - len(result.failures) - len(result.errors)
            - len(result.skipped) - len(result.expectedFailures),
        passed=result.wasSuccessful() and expected_n1 and not result.skipped and golden_error is None,
        failures=[test.id() for test, _ in result.failures],
        errors=[test.id() for test, _ in result.errors],
        skipped=[test.id() for test, _ in result.skipped],
        expected_failures=[test.id() for test, _ in result.expectedFailures],
        unexpected_successes=[test.id() for test in result.unexpectedSuccesses],
        excluded_tests=[], superseded_tests=REPLACEMENTS, owner_contract_approval_sha256=APPROVAL_SHA256,
        replacement_execution='five original IDs invoke approved new assertions; those new assertions also run at their own discovered IDs',
        coverage_complete=result.testsRun == total, protected_historical_paths=len(baseline['protected']),
        golden=golden_result, golden_error=golden_error, clock_cleanup=clock_changes,
        postgresql_tests_included=True,
        real_postgresql_verified=not any('server.persistence.tests' in test.id()
            for test, _ in result.errors + result.failures), persisted=False)
    with record_path.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps({key: record[key] for key in ('discovered_tests', 'tests_run', 'successful_tests',
        'passed', 'failures', 'errors', 'skipped', 'expected_failures', 'golden_error')}, indent=2), flush=True)
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
