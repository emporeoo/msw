"""Opus independent-review oracle for 7I-2 (review evidence only; changes nothing).

1. Stream oracle: the sealed full-world successor golden, minus only the added
   669/670/408/259 frames, against the same 15 scenarios replayed now with
   ``start_objectives`` isolated. Reports any residual byte difference.
2. Pedestal protection: counts BUILDING_FLAG (66) placements that have a
   pre_die_list. Source ``InitTowersAttackOrder`` skips only DOOR (65) and GOD (67).

Runs project server code only. Recovered client Python is never imported or run.
Usage: .venv\\Scripts\\python.exe analysis/phase7i2-structure-victory/opus_review_oracle.py
"""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
OUT = PHASE / 'opus-review-oracle.json'
ADDED = {'NotifyAddImmune', 'NotifyDelImmune', 'NotifyQuanshuiStatus', 'NotifyUnitCure'}
INPUTS = {
    'analysis/phase7i2-structure-victory/golden_structures_v1.json':
        '2e7373433d4da8300ba39ecf4e3f38963abafa3f0b0d7229e05f8e594ed400f1',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stream_oracle():
    from server.combat_gateway.tower_combat import TowerCombat
    spec = importlib.util.spec_from_file_location(
        'opus_harness', ROOT / 'analysis/phase7g2a-match-runtime/golden_replay.py')
    harness = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(harness)
    with patch.object(TowerCombat, 'start_objectives', return_value=None):
        isolated = json.loads(json.dumps(harness.run()))
    sealed = json.loads((PHASE / 'golden_structures_v1.json').read_text())['scenarios']
    if sorted(sealed) != sorted(isolated) or len(sealed) != 15:
        raise ValueError('scenario set differs')
    scenarios, deltas, length_mismatch = {}, Counter(), 0
    for name in sorted(sealed):
        rows = []
        for new, old in zip(sealed[name]['sessions'], isolated[name]['sessions']):
            added = Counter(f[0] for f in new['frames'] if f[0] in ADDED)
            a = [f for f in new['frames'] if f[0] not in ADDED]
            b = [f for f in old['frames'] if f[0] not in ADDED]
            if len(a) != len(b):
                raise ValueError('frame count differs after stripping: ' + name)
            changed = Counter()
            for x, y in zip(a, b):
                if x == y:
                    continue
                changed[x[0]] += 1
                bx, by = bytes.fromhex(x[1]), bytes.fromhex(y[1])
                if x[0] != y[0] or len(bx) != len(by):
                    length_mismatch += 1
                    continue
                deltas.update(p - q for p, q in zip(bx, by) if p != q)
            rows.append(dict(added=dict(added), frames=len(a), changed=dict(changed)))
        scenarios[name] = rows
    return dict(scenarios=scenarios, byte_deltas={str(k): v for k, v in sorted(deltas.items())},
                name_or_length_mismatches=length_mismatch)


def pedestal_protection():
    lifecycle = json.loads((ROOT / 'server/combat_gateway/lifecycle_data.json').read_text())
    structures = json.loads((ROOT / 'server/combat_gateway/structure_data.json').read_text())
    sub_type = {21 + i: b['sub_type'] for i, b in enumerate(lifecycle['buildings'])}
    flags = [p['guid'] for p in structures['placements']
             if sub_type[p['guid']] == 66 and p['pre_die_guids']]
    return dict(flag_sub_type_66_with_pre_die_list=flags, count=len(flags),
                candidate_protected_sub_types=[61, 631, 632, 633])


def main():
    for name, expected in INPUTS.items():
        if sha(ROOT / name) != expected:
            raise ValueError('input pin changed: ' + name)
    result = dict(label='opus-independent-review', inputs=INPUTS,
                  stream=stream_oracle(), pedestals=pedestal_protection(),
                  reading=('Residual deltas of +14 (binary GUID) and +2/-6 (ASCII decimal GUID '
                           '66->80 in ExtType 43 data) are the 14 protection-key allocations '
                           'shifting later runtime GUIDs.'))
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(dict(byte_deltas=result['stream']['byte_deltas'],
                          mismatches=result['stream']['name_or_length_mismatches'],
                          pedestals=result['pedestals']['count'])))


if __name__ == '__main__':
    main()
