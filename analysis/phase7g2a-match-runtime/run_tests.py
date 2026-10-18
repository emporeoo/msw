"""Full 7G-2A suite. Labels preserve the accepted result on reruns.

The suite is the same three discoveries the 7G-1 runner used, plus the new
phase-local runtime tests. It verifies that accepted tests/evidence and the
sealed pre-change golden baseline are byte-identical, and that the tested
implementation matches the recorded hashes.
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
sys.path.insert(0, str(ROOT))


# Opus review F6: the owner-approved supersession is pinned here, so editing the
# declaration file cannot widen what the runner tolerates.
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


def supersessions():
    path = OUT / 'test_supersession.json'
    if hashlib.sha256(path.read_bytes()).hexdigest() != SUPERSESSION_SHA256:
        raise ValueError('owner-approved supersession record changed')
    record = json.loads(path.read_text())
    declared = {record['target']: (record['original_sha256'], record['current_sha256'])}
    for name, entry in record['manifests'].items():
        declared[name] = (entry['original_sha256'], entry['current_sha256'])
    if set(declared) != SUPERSEDED_PATHS:
        raise ValueError('owner-approved supersession paths changed')
    return declared


def pinned(path, declared):
    rows = json.loads(path.read_text())
    accepted = []
    for name, value in rows.items():
        expected = value['sha256'] if isinstance(value, dict) else value
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual == expected:
            continue
        if declared.get(name) == (expected, actual):
            accepted.append(name)
            continue
        raise ValueError('pinned bytes changed: ' + name)
    return len(rows), accepted


if __name__ == '__main__':
    label = sys.argv[1] if len(sys.argv) > 1 else None
    if label is not None and not re.fullmatch('[a-z0-9-]+', label):
        raise ValueError('invalid record label')
    declared = supersessions()
    verified = {name: pinned(OUT / (name + '.json'), declared)
                for name in ('preserved_hashes', 'implementation_hashes')}
    pins = {name: count for name, (count, _) in verified.items()}
    superseded = sorted({name for _, accepted in verified.values() for name in accepted})
    if set(superseded) != SUPERSEDED_PATHS:
        raise ValueError('superseded pins differ from the owner-approved set')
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
        source_pins=pins, owner_approved_supersessions=superseded,
        failures=[str(c) for c, _ in result.failures], errors=[str(c) for c, _ in result.errors],
        skipped=[str(c) for c, _ in result.skipped],
        expected_failures=[str(c) for c, _ in result.expectedFailures],
        unexpected_successes=[str(c) for c in result.unexpectedSuccesses],
        real_postgresql_integration=True)
    filename = 'tests-%s.json' % label if label else 'tests.json'
    (OUT / filename).write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if good else 1)
