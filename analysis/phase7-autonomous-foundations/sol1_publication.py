"""Audit publication and both incoming review snapshots without printing secrets."""
import hashlib
import json
from pathlib import Path
import re
import sys

import audit_c
import run_tests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
C = ROOT / 'analysis/phase7k1a-shared-core'


def record(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    run_tests.verify()
    result = audit_c.audit()
    guarded = {}
    for name in ('sol2-review-entry.json', 'sol1-sol2-review-entry.json'):
        incoming = json.loads((C / name).read_text())['files']
        for path, digest in incoming.items():
            if Path(path).name.startswith('test_') or (
                    name == 'sol1-sol2-review-entry.json' and path.startswith('analysis/')):
                if path in guarded:
                    assert guarded[path] == digest, path
                guarded[path] = digest
    drift = [name for name, digest in guarded.items()
             if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    result.update(incoming_test_and_tool_files_checked=len(guarded), incoming_test_and_tool_drift=drift)
    result['passed'] = result['passed'] and not drift
    for prefix, value in (('secret_audit', {key: value for key, value in result.items() if key != 'files'}),
                          ('package_manifest', result['files'])):
        with (HERE / (prefix + '-' + label + '.json')).open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'files'}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(record(sys.argv[1]))
