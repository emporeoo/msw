"""Audit current publication and immutable tools/tests from this rotation's incoming seal."""
import hashlib
import json
from pathlib import Path
import re
import sys

import audit_c
import run_tests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SNAPSHOT = ROOT / 'analysis/phase7k1a-shared-core/sol2-sol1-review-entry-v2.json'


def record(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    run_tests.verify()
    result = audit_c.audit()
    incoming = json.loads(SNAPSHOT.read_text())['files']
    guarded = {name: digest for name, digest in incoming.items()
               if name.startswith('analysis/') and name.endswith('.py')
               and name != 'analysis/phase7-autonomous-foundations/run_tests.py'}
    drift = [name for name, digest in guarded.items()
             if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    result.update(incoming_test_and_tool_files_checked=len(guarded), incoming_test_and_tool_drift=drift,
                  incoming_snapshot_sha256=hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest(),
                  runner_change='Additive C/native/roster suites and explicit unaccepted pre-add successor; incoming originals unchanged')
    result['passed'] = result['passed'] and not drift
    for prefix, value in (('secret_audit', {key: value for key, value in result.items() if key != 'files'}),
                          ('package_manifest', result['files'])):
        with (HERE / (prefix + '-' + label + '.json')).open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'files'}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(record(sys.argv[1]))
