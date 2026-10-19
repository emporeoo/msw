"""Phase 7I-2 full regression runner.

Runs the complete discovered tree (dev_gateway, persistence and combat_gateway, including the
real PostgreSQL integration tests) under the established evidence-protection guards:

* every protected historical path and accepted source pin is re-verified before and after;
* five accepted 7H-2 and nine separately owner-authorized 7I-2 replacements run at
  their historical slots and are restored afterwards;
* current full-world bytes match the 7I-2 v2 correction seal (v1 preserved); explicit
  component isolation reproduces
  the historical 7G-2B seal; 7H-1/7H-2/7I-1 component goldens remain byte-identical;
* the Phase 7I-2 implementation pins must match.

Usage:  .venv\\Scripts\\python.exe analysis/phase7i2-structure-victory/run_tests.py <fresh-label>
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import unittest

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PHASE))

PRIOR = ROOT / 'analysis/phase7h2-organic-hero-combat'
APPROVAL_SHA256 = 'ab905b86717869741d5277d43fa9600a9d8f1f17e2a45ae3adad8c43c2a72350'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_history():
    """All protected historical bytes, accepted pins and this phase's freeze."""
    freeze = json.loads((PHASE / 'scope_freeze_v2.json').read_text())
    for name, expected in freeze['protected'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('protected historical bytes changed: ' + name)
    for name, row in freeze['sources'].items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('recovered source changed: ' + name)
    if sha(PHASE / 'SCOPING.md') != freeze['scoping_sha256']:
        raise ValueError('frozen SCOPING.md changed')
    # The accepted 7H-2 protection records, re-verified here without executing their module
    # (it imports a sibling ``baseline`` by bare name).
    for name, expected in json.loads((PRIOR / 'baseline.json').read_text())['protected'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('7H-2 protected historical bytes changed: ' + name)
    for name, row in json.loads((PRIOR / 'source_hashes.json').read_text()).items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('7H-2 recovered source changed: ' + name)
    return freeze


def approved_replacements():
    """Five unchanged 7H-2 slots plus nine explicitly authorized 7I-2 slots."""
    approval = json.loads((PRIOR / 'owner_approval.json').read_text())
    if sha(PRIOR / 'owner_approval.json') != APPROVAL_SHA256:
        raise ValueError('owner approval changed')
    replacements = load('h2_replacements', PRIOR / 'contract_replacements.py').REPLACEMENTS
    if (approval['replacements'] != replacements or len(replacements) != 5
            or sha(PRIOR / 'TEST_SUPERSESSION_PROPOSAL.md') != approval['proposal_sha256']):
        raise ValueError('approved five-case contract set changed')
    own = json.loads((PHASE / 'owner_approval.json').read_text())
    replacements = dict(replacements)
    replacements[own['replacement_id']] = 'server.combat_gateway.tests.test_phase7i2_structure.SourceTests.test_map_spell_defence_v1'
    additional = json.loads((PHASE / 'owner_approval_v2.json').read_text())
    if sha(PHASE / 'CONTRACT_CONFLICT.md') != additional['proposal_sha256']:
        raise ValueError('owner-authorized proposal changed')
    replacements.update(additional['additional_replacements'])
    # Owner-authorized F1/F2 correction: the same eight historical slots, v2 successor bodies.
    correction = json.loads((PHASE / 'owner_approval_v3.json').read_text())
    if (correction['supersedes_sha256'] != sha(PHASE / 'owner_approval_v2.json')
            or set(correction['additional_replacements']) != set(additional['additional_replacements'])
            or sha(PHASE / correction['review_basis']) != correction['review_basis_sha256']):
        raise ValueError('owner-authorized correction record changed')
    replacements.update(correction['additional_replacements'])
    return replacements


def apply_replacements(suite, replacements):
    found = []

    def visit(node):
        if isinstance(node, unittest.TestSuite):
            for child in node:
                visit(child)
            return
        if node.id() not in replacements:
            return
        module_name, class_name, method_name = replacements[node.id()].rsplit('.', 2)
        method = getattr(getattr(importlib.import_module(module_name), class_name), method_name)
        found.append((node, getattr(type(node), node._testMethodName), method))

    visit(suite)
    if len(found) != 14 or {node.id() for node, _, _ in found} != set(replacements):
        raise ValueError('discovery no longer contains exactly the fourteen approved historical slots')
    for node, _, method in found:
        setattr(type(node), node._testMethodName, method)
    return found


def implementation_pins():
    path = PHASE / 'implementation_pins_v7.json'
    pins = json.loads(path.read_text())
    for name, expected in pins['pins'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('implementation pin changed: ' + name)
    for name, row in pins.get('added', {}).items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('added file changed: ' + name)
    for name, expected in pins.get('preserved', {}).items():
        if sha(ROOT / name) != expected:
            raise ValueError('reviewed closure-entry file changed: ' + name)
    for name, expected in pins.get('verification', {}).items():
        if sha(ROOT / name) != expected:
            raise ValueError('closure verification file changed: ' + name)
    return path, pins


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    args = cli.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid label')
    record_path = PHASE / ('tests-' + args.label + '.json')
    log_path = PHASE / 'private' / ('tests-' + args.label + '.txt')
    if record_path.exists() or log_path.exists():
        raise ValueError('fresh label required')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    freeze = verify_history()
    pin_path, pins = implementation_pins()
    replacements = approved_replacements()
    temp = PHASE / 'private/temp'
    temp.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temp)
    os.environ['TEMP'] = os.environ['TMP'] = str(temp)

    prior_main = load('h1_runner_reused',
                      ROOT / json.loads((PRIOR / 'baseline.json').read_text())['latest_runner'])
    sys.addaudithook(prior_main.closure().read_guard(set()))

    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / folder / 'tests'), top_level_dir=str(ROOT))
               for folder in ('persistence', 'combat_gateway')]
    suite = unittest.TestSuite(suites)
    total = suite.countTestCases()
    applied = apply_replacements(suite, replacements)
    original_clock = time.monotonic_ns
    cleanup = prior_main.closure().rescoped()
    clock_changes = []

    class Result(unittest.TextTestResult):
        def getDescription(self, test):
            text = super().getDescription(test)
            return text + (' [approved replacement: ' + replacements[test.id()] + ']'
                           if test.id() in replacements else '')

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
            result = unittest.TextTestRunner(stream=stream, verbosity=2,
                                             resultclass=Result).run(suite)
    finally:
        for node, original, _ in applied:
            setattr(type(node), node._testMethodName, original)

    golden_result, golden_error = None, None
    try:
        # ``golden()`` lives in the inherited chain and imports sibling modules by bare
        # name, so the accepted phase folders must be importable for the duration.
        for folder in (PHASE, PRIOR, ROOT / 'analysis/phase7h1-hero-death-respawn'):
            sys.path.insert(0, str(folder))
        golden_result = load('i2_current_goldens', PHASE / 'golden_structures_v2.py').verify()
        current = load('h2_approved_goldens', PRIOR / 'golden_combat.py').encoded()
        if current != (PRIOR / 'golden_candidate_v2.json').read_bytes():
            raise ValueError('7H-2 golden replay changed')
        golden_result['phase7h2_scenarios'] = 5
        golden_result['phase7h2_sha256'] = hashlib.sha256(current).hexdigest()
        ours = load('i1_golden', ROOT / 'analysis/phase7i1-tower-combat/golden_tower.py').encoded()
        if ours != (ROOT / 'analysis/phase7i1-tower-combat/golden_tower_v2.json').read_bytes():
            raise ValueError('7I-1 reviewed golden replay changed')
        golden_result['phase7i1_scenarios'] = 4
        golden_result['phase7i1_sha256'] = hashlib.sha256(ours).hexdigest()
    except Exception as error:  # noqa: BLE001 - recorded, never masked
        golden_error = type(error).__name__ + ': ' + str(error)[:300]
    verify_history()
    implementation_pins()
    for name, expected in pins['pins'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('implementation pin changed during the run: ' + name)
    expected_n1 = (len(result.expectedFailures) == 1
                   and 'test_phase7d1_review' in str(result.expectedFailures[0][0]))
    record = dict(phase='7I-2', label=args.label,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        runner_sha256=sha(Path(__file__)), implementation_pins_sha256=sha(pin_path),
        scoping_sha256=freeze['scoping_sha256'], baseline_head=freeze['baseline_head'],
        discovered_tests=total, tests_run=result.testsRun,
        successful_tests=result.testsRun - len(result.failures) - len(result.errors)
            - len(result.skipped) - len(result.expectedFailures),
        passed=result.wasSuccessful() and expected_n1 and not result.skipped
            and golden_error is None,
        failures=[test.id() for test, _ in result.failures],
        errors=[test.id() for test, _ in result.errors],
        skipped=[test.id() for test, _ in result.skipped],
        expected_failures=[test.id() for test, _ in result.expectedFailures],
        unexpected_successes=[test.id() for test in result.unexpectedSuccesses],
        excluded_tests=[], superseded_tests=replacements,
        owner_contract_approval_sha256=APPROVAL_SHA256,
        supersession_requested_this_phase=9,
        additional_owner_approval_sha256=sha(PHASE / "owner_approval_v2.json"),
        correction_owner_approval_sha256=sha(PHASE / 'owner_approval_v3.json'),
        replacement_execution='five 7H-2 IDs and nine separately owner-authorized 7I-2 contract IDs invoke versioned assertions; originals preserved',
        coverage_complete=result.testsRun == total,
        protected_historical_paths=len(freeze['protected']),
        golden=golden_result, golden_error=golden_error, clock_cleanup=clock_changes,
        postgresql_tests_included=True,
        real_postgresql_verified=not any('server.persistence.tests' in test.id()
            for test, _ in result.errors + result.failures),
        persisted=False)
    with record_path.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps({key: record[key] for key in ('discovered_tests', 'tests_run',
        'successful_tests', 'passed', 'failures', 'errors', 'skipped',
        'expected_failures', 'unexpected_successes', 'golden_error')}, indent=2))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
