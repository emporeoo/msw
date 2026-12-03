"""Audit publication bytes with an accurate description of this batch's runner change.

``audit_c3.py`` is preserved byte-identically because it is part of the sealed incoming
analysis snapshot. This successor repeats its record logic verbatim and only replaces
the ``runner_change`` prose, which in v3 still described the damage-context batch.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

import audit_c
import audit_c3
import run_tests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

RUNNER_CHANGE = ('Register test_cure_statistics_k1a and test_hit_fx_k1a (source '
                 'damage/cure/buff statistics bookkeeping and the combined hit-FX '
                 'producer); no accepted test, golden, tolerance or successor changed')


def record(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    run_tests.verify()
    result = audit_c.audit()
    incoming = HERE / 'continuation3-incoming-v2.json'
    sealed = json.loads(incoming.read_text())['files']
    guarded = {name: digest for name, digest in sealed.items()
               if name.startswith('analysis/') and name.endswith('.py')
               and name != 'analysis/phase7-autonomous-foundations/run_tests.py'}
    drift = [name for name, digest in guarded.items()
             if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    result.update(incoming_analysis_python_checked=len(guarded), incoming_analysis_python_drift=drift,
                  incoming_snapshot_sha256=hashlib.sha256(incoming.read_bytes()).hexdigest(),
                  runner_change=RUNNER_CHANGE,
                  audit_predecessor=dict(name='audit_c3.py',
                                         sha256=hashlib.sha256(Path(audit_c3.__file__).read_bytes()).hexdigest(),
                                         reason='Preserved bytes; only the runner_change prose is superseded'))
    result['passed'] = result['passed'] and not drift
    for prefix, value in (('secret_audit', {k: v for k, v in result.items() if k != 'files'}),
                          ('package_manifest', result['files'])):
        with (HERE / (prefix + '-' + label + '.json')).open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'files'}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(record(sys.argv[1]))
