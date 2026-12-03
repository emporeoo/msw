"""Write fresh Sol2 audit records and verify incoming test bytes stayed intact."""
import hashlib
import json
from pathlib import Path
import re
import sys

import audit_c

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def record(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    result = audit_c.audit()
    entry = json.loads((ROOT / 'analysis/phase7k1a-shared-core/sol2-review-entry.json').read_text())
    tests = {name: digest for name, digest in entry['files'].items()
             if Path(name).name.startswith('test_')}
    drift = [name for name, digest in tests.items()
             if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    result.update(incoming_test_files_checked=len(tests), incoming_test_drift=drift)
    result['passed'] = result['passed'] and not drift
    for prefix, value in (('secret_audit', {k: v for k, v in result.items() if k != 'files'}),
                          ('package_manifest', result['files'])):
        with (HERE / (prefix + '-' + label + '.json')).open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'files'}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(record(sys.argv[1]))
