"""Create v5 pins for the independent closure-review repair; v1-v4 stay byte-identical.

The only production change is the 462 unit encoding in ``tower_combat.py``. Every other
v4 production pin, added data file and preserved entry artifact must still match v4.
"""
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
V4_SHA256 = '66d2d73c1a111e397401019c76b0aa6b526d2b004a4ab68fb6449a8bf52ebd70'
REPAIRED = 'server/combat_gateway/tower_combat.py'
RUNNER = 'analysis/phase7i1-tower-combat/run_tests.py'
CLOSURE_TEST = 'server/combat_gateway/tests/test_phase7i1_rewards_v1.py'
REVIEW_TEST = 'server/combat_gateway/tests/test_phase7i1_closure_review_v1.py'
CLOSURE_EVIDENCE = (
    'implementation_pins_v4.json', 'pin_closure.py', 'closure_entry.json', 'audit_closure.py',
    'closure_integrity.json', 'tests-closure-1.json', 'tests-focused-closure.json',
    'environment-record-closure.json', 'database-closure-before.json',
    'database-closure-after.json', 'HANDOFF_COMPLETENESS_AUDIT.md',
    'tests-opus-closure-asdelivered.json', 'database-opus-closure-review-before.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(name):
    return 'analysis/phase7i1-tower-combat/' + name


def main():
    v4_path = PHASE / 'implementation_pins_v4.json'
    if sha(v4_path) != V4_SHA256:
        raise ValueError('v4 manifest changed')
    v4 = json.loads(v4_path.read_text(encoding='utf-8'))
    for name, digest in v4['pins'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('unexpected production change: ' + name)
    for name, row in v4['added'].items():
        if name != REPAIRED and sha(ROOT / name) != row['sha256']:
            raise ValueError('unexpected added-file change: ' + name)
    for name, digest in v4['preserved'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('preserved entry evidence changed: ' + name)
    changed_verification = {n for n, d in v4['verification'].items() if sha(ROOT / n) != d}
    if not changed_verification <= {RUNNER, CLOSURE_TEST}:
        raise ValueError('unexpected verification change: %s' % sorted(changed_verification))
    v5 = dict(v4)
    v5['version'] = 'v5'
    v5['author'] = 'Opus independent closure review repair'
    v5['supersedes_for_runner'] = 'v5 active; v1/v2/v3/v4 manifests preserved as history'
    v5['added'] = {n: dict(row) for n, row in v4['added'].items()}
    v5['added'][REPAIRED]['sha256'] = sha(ROOT / REPAIRED)
    v5['review_repairs'] = {
        REPAIRED: dict(v4_sha256=v4['added'][REPAIRED]['sha256'],
                       reason='462 attacker/victim as ExtType 43 unit refs (source bson_msgpack '
                              'packing; base Notify PackParms pass-through)'),
        CLOSURE_TEST: dict(v4_sha256=v4['verification'][CLOSURE_TEST],
                           reason='462 wire assertion corrected from raw ints to ExtType 43'),
        RUNNER: dict(v4_sha256=v4['verification'][RUNNER],
                     reason='active manifest switched from v4 to v5; no other change'),
    }
    v5['preserved'] = dict(v4['preserved'])
    for name in CLOSURE_EVIDENCE:
        v5['preserved'][rel(name)] = sha(PHASE / name)
    v5['verification'] = {n: sha(ROOT / n) for n in (
        RUNNER, CLOSURE_TEST, REVIEW_TEST,
        rel('extract_tower_rewards.py'), rel('pin_closure_review.py'))}
    with (PHASE / 'implementation_pins_v5.json').open('x', encoding='utf-8') as stream:
        json.dump(v5, stream, indent=2)
        stream.write('\n')
    print('v5 pins created; preserved artifacts:', len(v5['preserved']))


if __name__ == '__main__':
    main()
