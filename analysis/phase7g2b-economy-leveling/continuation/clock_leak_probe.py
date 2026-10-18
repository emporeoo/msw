"""Probe the inherited threaded race fixture without changing its source."""
import io
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

CLASSES = ['server.combat_gateway.tests.test_pregame.PregameSocketTests',
           'server.combat_gateway.tests.test_selection_accept.AcceptanceSocketTests',
           'server.combat_gateway.tests.test_startup.StartupSocketTests']


def fixtures(label):
    log = io.StringIO()
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in CLASSES)
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    (OUT.parent / 'private/continuation' / ('clock-' + label + '.txt')).write_text(log.getvalue())
    return dict(run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                passed=result.wasSuccessful())


if __name__ == '__main__':
    original = time.monotonic_ns
    probes = []
    try:
        for trial in range(1, 4):
            suite = unittest.defaultTestLoader.loadTestsFromName(
                'server.combat_gateway.tests.test_phase7g2a_runtime.RaceTests.test_two_clients_poll_while_input_and_teardown_race')
            result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
            leaked = time.monotonic_ns is not original
            row = dict(trial=trial, race_test_passed=result.wasSuccessful(), leaked=leaked,
                       clock_type=type(time.monotonic_ns).__name__)
            if leaked:
                row['with_leak'] = fixtures('leaked')
                time.monotonic_ns = original
                row['after_restore'] = fixtures('restored')
                probes.append(row)
                break
            probes.append(row)
    finally:
        time.monotonic_ns = original
    record = dict(source='7G-2A RaceTests.test_two_clients_poll_while_input_and_teardown_race (method unchanged)', probes=probes,
                  production_change=False, test_source_change=False)
    path = OUT / 'clock_leak_confirmed.json'
    assert not path.exists()
    path.write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps(record))
