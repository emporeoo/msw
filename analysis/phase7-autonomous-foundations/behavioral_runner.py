"""Assignment-owned behavioral orchestration derived from pinned J2 runner.

Original discovery, replacements, read guard, clock cleanup and goldens retained.
Current production is checked through explicit assignment successors.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
import unittest

HERE = __import__('pathlib').Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PHASE = ROOT / 'analysis/phase7j2-continuous-waves'
sys.path.insert(0, str(ROOT))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Loaded under a phase-unique name on purpose: EQ-1's own helpers import a bare
# ``preflight`` module and must keep resolving to EQ-1's file, not this one.
_own = _load('j2_preflight', os.path.join(PHASE, 'preflight.py'))
EQ1, I2, database, load, sha = _own.EQ1, _own.I2, _own.database, _own.load, _own.sha
sys.path.insert(0, str(ROOT / 'analysis/phase7k0-kit-contract'))
import phase as k0_phase
assignment_guard = _load('assignment_current_guard', HERE / 'run_tests.py')
import successors
assignment_entry = assignment_guard.verify()
k0_phase.rebind_head(_own, assignment_entry['head'])
_own.supersessions = lambda: successors.inherited_layer(_own)
verify, verify_i2 = _own.verify, _own.verify_i2
PHASE = _own.PHASE
ROOT = _own.ROOT
PHASE_TESTS = PHASE / 'tests'
PREFLIGHTS = {}


def using_preflight(folder):
    """Bind the bare name ``preflight`` to one phase's module for the enclosed block.

    Several phases' helpers import a bare ``preflight``; whichever module is cached in
    ``sys.modules`` wins. Each consumer therefore gets its own module explicitly rather
    than whichever phase happened to be imported first.
    """
    import contextlib

    @contextlib.contextmanager
    def bound():
        saved = sys.modules.get('preflight')
        if folder not in PREFLIGHTS:
            PREFLIGHTS[folder] = load('j0_preflight_' + folder.name.replace('-', '_'),
                                      folder / 'preflight.py')
        sys.modules['preflight'] = PREFLIGHTS[folder]
        try:
            yield PREFLIGHTS[folder]
        finally:
            if saved is not None:
                sys.modules['preflight'] = saved
            else:
                sys.modules.pop('preflight', None)
    return bound()


def with_path(folders):
    """Context-free helper: add the folders that are not yet importable, return the added."""
    added = []
    for folder in folders:
        folder = str(folder)
        if folder not in sys.path:
            sys.path.insert(0, folder)
            added.append(folder)
    return added


def eq1_golden():
    """EQ-1's equipment seal, loaded with EQ-1's own ``preflight`` bound."""
    added = with_path((EQ1, EQ1 / 'tests'))
    try:
        with using_preflight(EQ1):
            return load('j0_eq1_golden', EQ1 / 'golden_equipment.py').verify()
    finally:
        for folder in added:
            if folder in sys.path:
                sys.path.remove(folder)


def i2_golden():
    added = with_path((I2, ROOT / 'analysis/phase7h2-organic-hero-combat',
                       ROOT / 'analysis/phase7h1-hero-death-respawn'))
    try:
        with using_preflight(I2):
            return load('j0_i2_goldens', I2 / 'golden_structures_v2.py').verify()
    finally:
        for folder in added:
            sys.path.remove(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('invalid label')
    target = HERE / ('behavioral-' + args.label + '.json')
    log = HERE / 'private' / ('behavioral-' + args.label + '.txt')
    if target.exists() or log.exists():
        raise ValueError('fresh label required')
    log.parent.mkdir(parents=True, exist_ok=True)
    assignment_guard.verify()
    entry = verify()
    freeze, prior, replacements = verify_i2()
    pins_path = sorted(PHASE.glob('implementation_pins_v*.json'),
                       key=lambda p: int(p.stem.rsplit('v', 1)[1]))
    pin_file = pins_path[-1] if pins_path else None
    pins = json.loads(pin_file.read_text()) if pin_file else {}
    scoped = successors.current()
    for name, expected in pins.get('pins', {}).items():
        if sha(ROOT / name) != scoped.get(name, expected):
            raise ValueError('7J-2 implementation pin changed: ' + name)
    superseded = pins.get('superseded', {})

    temp = PHASE / 'private/temp'
    temp.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temp)
    os.environ['TEMP'] = os.environ['TMP'] = str(temp)
    h2 = ROOT / 'analysis/phase7h2-organic-hero-combat'
    inherited = load('j0_h1_guard', ROOT / json.loads((h2 / 'baseline.json').read_text())['latest_runner'])
    sys.addaudithook(inherited.closure().read_guard(set()))
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites += [loader.discover(str(ROOT / 'server' / name / 'tests'), top_level_dir=str(ROOT))
               for name in ('persistence', 'combat_gateway')]
    suites.append(loader.discover(str(EQ1 / 'tests')))
    suites.append(loader.discover(str(_own.J0 / 'tests')))
    suites.append(loader.discover(str(_own.J1 / 'tests')))
    if PHASE_TESTS.exists():
        suites.append(loader.discover(str(PHASE_TESTS)))
    suites.append(loader.loadTestsFromModule(load('j2_live_tooling_tests', PHASE / 'live/test_tooling.py')))
    suite = unittest.TestSuite(suites)
    import golden_successors
    for name, kind in (('test_wave_engagements', 'wave'), ('test_continuous_goldens', 'continuous')):
        golden_successors.bind(kind, sys.modules[name].golden)
    count = suite.countTestCases()
    applied = prior.apply_replacements(suite, replacements)
    original_clock = time.monotonic_ns
    cleanup = inherited.closure().rescoped()
    clock_changes = []
    wrapper_clocks = {
        'server.combat_gateway.tests.test_phase7i2_contracts_v2.SuccessorTests.test_paired_stream_successor_and_isolated_history_v2',
        'server.combat_gateway.tests.test_phase7i2_contracts_v2.SuccessorTests.test_single_stream_successor_and_isolated_history_v2',
    }

    class Result(unittest.TextTestResult):
        def stopTest(self, test):
            if time.monotonic_ns is not original_clock:
                try:
                    effective_id = replacements.get(test.id(), test.id())
                    if effective_id in wrapper_clocks:
                        module_name, class_name, method_name = effective_id.rsplit('.', 2)
                        expected = getattr(getattr(importlib.import_module(module_name), class_name), method_name)
                        if getattr(type(test), test._testMethodName) is not expected:
                            raise ValueError('fixture replacement callable mismatch')
                        from unittest.mock import Mock
                        if not isinstance(time.monotonic_ns, Mock):
                            raise ValueError('unexpected non-mock fixture clock')
                        # Replaced test nodes retain their old IDs while running this approved wrapper.
                        time.monotonic_ns = original_clock
                    else:
                        cleanup.restore_fixture_clock(test.id(), original_clock)
                    clock_changes.append(test.id())
                except ValueError:
                    self.addError(test, sys.exc_info())
                    time.monotonic_ns = original_clock
            return super().stopTest(test)

    try:
        # EQ-1's own tests and helpers import a bare ``preflight``; bind EQ-1's module
        # for the duration so they never resolve to this phase's file.
        with using_preflight(EQ1):
            with log.open('x', encoding='utf-8') as stream:
                result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    finally:
        for node, original, _ in applied:
            setattr(type(node), node._testMethodName, original)
    golden, golden_error = {}, None
    try:
        golden = i2_golden()
        golden['EQ-1'] = eq1_golden()
        for folder, script, seal in (
                (h2, 'golden_combat.py', 'golden_candidate_v2.json'),
                (ROOT / 'analysis/phase7i1-tower-combat', 'golden_tower.py', 'golden_tower_v2.json')):
            current = load('j0_' + folder.name.replace('-', '_'), folder / script).encoded()
            if current != (folder / seal).read_bytes():
                raise ValueError('historical component golden changed: ' + seal)
            golden[folder.name] = sha(folder / seal)
    except Exception as error:  # noqa: BLE001 - recorded, never masked
        golden_error = type(error).__name__ + ': ' + str(error)[:300]
    verify()
    assignment_guard.verify()
    scoped = successors.current()
    for name, expected in pins.get('pins', {}).items():
        if sha(ROOT / name) != scoped.get(name, expected):
            raise ValueError('7J-2 implementation pin changed during tests: ' + name)
    n1 = (len(result.expectedFailures) == 1
          and 'test_phase7d1_review' in result.expectedFailures[0][0].id())
    record = dict(phase='Assignment 1 behavioral', original_runner_sha256='296b2e14ee9e7cdfc893c987b9079b6f77d08f29685e754e0ea8bd61cda95873', scoped_production_successors=scoped, label=args.label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        baseline_head=entry['head'], runner_sha256=sha(__file__), discovered_tests=count,
        implementation_pins=pin_file.name if pin_file else None,
        implementation_pins_sha256=sha(pin_file) if pin_file else None,
        authorized_production_supersessions=sorted(superseded),
        supersession_authorization=json.loads(pin_file.read_text()).get('authorization')
            if pin_file else None,
        tests_run=result.testsRun, successful_tests=result.testsRun - len(result.failures)
            - len(result.errors) - len(result.skipped) - len(result.expectedFailures),
        passed=result.wasSuccessful() and n1 and not result.skipped and golden_error is None
            and result.testsRun == count,
        failures=[t.id() for t, _ in result.failures], errors=[t.id() for t, _ in result.errors],
        skipped=[t.id() for t, _ in result.skipped], expected_failures=[t.id() for t, _ in result.expectedFailures],
        unexpected_successes=[t.id() for t in result.unexpectedSuccesses], excluded_tests=[],
        superseded_tests=replacements, new_supersessions=0, protected_paths=len(entry['protected']),
        golden=golden, golden_error=golden_error, clock_cleanup=clock_changes,
        postgresql_tests_included=True, coverage_complete=result.testsRun == count,
        database=database())
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: record[k] for k in ('tests_run', 'successful_tests', 'passed',
        'failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes',
        'golden_error', 'authorized_production_supersessions')}, indent=2))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
