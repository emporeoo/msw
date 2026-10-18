"""Full Phase 7G-2B suite. Labels preserve the accepted result on reruns.

The suite is the same three discoveries the 7G-2A runner used, plus the new
phase-local economy tests. It re-verifies the reviewed 7G-2A baseline (152 pins
plus the owner-approved supersession allowance) and the 7G-2B implementation,
data, extractor and test pins before running anything.

Run:  .venv\\Scripts\\python.exe analysis/phase7g2b-economy-leveling/run_tests.py [label]
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BASE = ROOT / 'analysis/phase7g2a-match-runtime'
sys.path.insert(0, str(ROOT))

# The reviewed 7G-2A baseline is pinned exactly as 7G-2A closed it, including its
# owner-approved supersession record and its eight declared paths.
BASELINE_PINS = BASE / 'preserved_hashes.json'
BASELINE_SUPERSESSION = BASE / 'test_supersession.json'
SUPERSESSION_SHA256 = '342f610f72a1ce2a0ce465bf69b173ee4118bd0a009d4956d08bd0b77185135e'
SUPERSEDED_PATHS = frozenset((
    'analysis/phase7d2-removal-lifecycle/closure7d1_test_hashes.json',
    'analysis/phase7e1-combat-entity-lifecycle/closure7d2_test_hashes.json',
    'analysis/phase7f1-direct-damage/inherited_test_hashes.json',
    'analysis/phase7f2-organic-basic-attack/baseline_evidence_hashes.json',
    'analysis/phase7f2-organic-basic-attack/inherited_test_hashes.json',
    'analysis/phase7g1-match-end/baseline_evidence_hashes.json',
    'analysis/phase7g1-match-end/inherited_test_hashes.json',
    'server/combat_gateway/tests/test_peer_layers.py'))

# 7G-2B declares its own supersessions separately. Empty until the owner decides
# on the three accepted-test premises this milestone invalidates.
PHASE_SUPERSESSION = OUT / 'test_supersession.json'


def supersessions():
    if hashlib.sha256(BASELINE_SUPERSESSION.read_bytes()).hexdigest() != SUPERSESSION_SHA256:
        raise ValueError('owner-approved 7G-2A supersession record changed')
    record = json.loads(BASELINE_SUPERSESSION.read_text())
    declared = {record['target']: (record['original_sha256'], record['current_sha256'])}
    for name, entry in record['manifests'].items():
        declared[name] = (entry['original_sha256'], entry['current_sha256'])
    if set(declared) != SUPERSEDED_PATHS:
        raise ValueError('owner-approved supersession paths changed')
    return declared


def phase_supersessions():
    if not PHASE_SUPERSESSION.exists():
        return {}
    record = json.loads(PHASE_SUPERSESSION.read_text())
    return {name: (entry['original_sha256'], entry['current_sha256'])
            for name, entry in record['targets'].items()}


def pinned(path, declared, strict):
    rows = json.loads(path.read_text())
    accepted = []
    for name, value in rows.items():
        expected = value['sha256'] if isinstance(value, dict) else value
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual == expected:
            continue
        if not strict and declared.get(name) == (expected, actual):
            accepted.append(name)
            continue
        raise ValueError('pinned bytes changed: ' + name)
    return len(rows), accepted


if __name__ == '__main__':
    label = sys.argv[1] if len(sys.argv) > 1 else None
    if label is not None and not re.fullmatch('[a-z0-9-]+', label):
        raise ValueError('invalid record label')
    declared = supersessions()
    phase_declared = phase_supersessions()
    baseline_count, superseded = pinned(BASELINE_PINS, declared, strict=False)
    if set(superseded) != SUPERSEDED_PATHS:
        raise ValueError('superseded pins differ from the owner-approved set')
    implementation_count, phase_changed = pinned(OUT / 'implementation_hashes.json',
                                                 phase_declared, strict=False)
    pins = dict(baseline=baseline_count, implementation=implementation_count)
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites.extend(loader.discover(str(ROOT / 'server' / name / 'tests'), top_level_dir=str(ROOT))
                  for name in ('persistence', 'combat_gateway'))
    counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'),
                      (s.countTestCases() for s in suites)))
    (OUT / 'private').mkdir(exist_ok=True)
    with (OUT / 'private' / ('tests-%s.txt' % (label or 'accepted'))).open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(suites))
    good = (result.wasSuccessful() and not result.skipped and len(result.expectedFailures) == 1
            and 'test_phase7d1_review' in str(result.expectedFailures[0][0]))
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=label,
        tests_run=result.testsRun, successful_tests=result.testsRun - len(result.expectedFailures)
            - len(result.failures) - len(result.errors), passed=good, suite_counts=counts,
        source_pins=pins, owner_approved_supersessions=sorted(superseded),
        phase_supersessions=sorted(phase_changed),
        failures=[str(c) for c, _ in result.failures], errors=[str(c) for c, _ in result.errors],
        skipped=[str(c) for c, _ in result.skipped],
        expected_failures=[str(c) for c, _ in result.expectedFailures],
        unexpected_successes=[str(c) for c in result.unexpectedSuccesses],
        real_postgresql_integration=True)
    filename = 'tests-%s.json' % label if label else 'tests.json'
    (OUT / filename).write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if good else 1)
