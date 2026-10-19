"""Verify the bounded 7I-2 correction live run (F1 pedestals, F2 661/662) from raw evidence.

Reads ignored raw material only: the original-client runtime log with the v2 receiver
observer, the gateway run directory and the HP fixture log. Seals ``live-proof-correction-1.json``
and refuses to rewrite it with different content.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

PHASE = Path(__file__).resolve().parent
UI = PHASE / 'private/ui'
RUN = PHASE / 'private/live/correction-1'
TARGET = PHASE / 'live-proof-correction-1.json'
PROTECTED = [21, 22, 25, 26, 27, 28, 29, 32, 33, 34, 35, 36, 39, 40,
             45, 46, 49, 50, 51, 52, 55, 56, 57, 58, 61, 62]
SAMPLED = (21, 22, 25, 26, 27, 34, 45, 46, 49, 50)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(text, marker):
    return [json.loads(m.group(1)) for m in re.finditer(re.escape(marker) + r'(\{.*\})', text)]


def main():
    runtime = UI / 'c1-final-runtime.txt'
    epoch = (PHASE / 'private/client0/epoch.txt').read_text().strip()
    text = runtime.read_text(errors='replace')
    assert text.count('PHASE7I2_EPOCH ' + epoch) == 1
    text = text.rsplit('PHASE7I2_EPOCH ' + epoch, 1)[1]
    enter = records(text, 'PHASE7I2_RECV_ENTER ')
    done = records(text, 'PHASE7I2_RECV_DONE ')
    buffs = records(text, 'PHASE7I2_BUFFS ')
    assert Counter(r['opcode'] for r in enter) == Counter(r['opcode'] for r in done)
    assert 'PHASE7I2_OBSERVER_ERROR' not in text
    ref = lambda guid: {'unit_guid': guid}
    adds = [r['args'] for r in done if r['opcode'] == 669]
    buff_adds = [r['args'] for r in done if r['opcode'] == 661]
    assert len(adds) == 28 and len(buff_adds) == 26
    keys = {a[0]['unit_guid']: a[1] for a in adds if a[2] == 104}
    assert sorted(keys) == PROTECTED
    assert [keys[g] for g in PROTECTED] == list(range(keys[21], keys[21] + 26))
    assert {a[0]['unit_guid']: (a[1], a[2]) for a in adds if a[2] == 102} == {41: (41, 102), 42: (42, 102)}
    # Each 661 directly follows the 669 of the same unit and key in original receiver order.
    order = [r for r in done if r['opcode'] in (669, 661)]
    for i, r in enumerate(order):
        if r['opcode'] == 661:
            unit = r['args'][0]['unit_guid']
            assert order[i-1]['opcode'] == 669 and order[i-1]['args'][:3] == [ref(unit), keys[unit], 104]
            assert r['args'] == [ref(unit), ref(unit), 100036, keys[unit], 0, 0, 1, None, False, None, 661]
    initial = [b for b in buffs if b['opcode'] == 661][-1]['buffs']
    for guid in SAMPLED:
        assert initial[str(guid)] == dict(buff_info={str(keys[guid]): 100036},
                                          immune_tmpl={str(keys[guid]): 104}), guid
    # Tower 24 dies by actual client melee: 462, its cure 248, then 670/662 for 25 and pedestal 49.
    rows = [(r['opcode'], r['args']) for r in done if r['opcode'] in (462, 248, 670, 662, 249)]
    kill = next(i for i, (op, a) in enumerate(rows) if op == 462 and a[1] == ref(24))
    death = next(i for i, (op, a) in enumerate(rows) if op == 248 and a[1] == ref(24))
    unlock = [(op, a) for op, a in rows[kill:death] if op in (670, 662)]
    assert unlock == [(670, [ref(25), keys[25], 670]), (662, [ref(25), 100036, keys[25], ref(25), 662]),
                      (670, [ref(49), keys[49], 670]), (662, [ref(49), 100036, keys[49], ref(49), 662])]
    assert sum(op in (670, 662) for op, _ in rows) == 4
    final = buffs[-1]['buffs']
    for guid in SAMPLED:
        expected = ({} if guid in (25, 49) else {str(keys[guid]): 100036})
        assert final[str(guid)]['buff_info'] == expected, guid
    assert final['25']['immune_tmpl'] == {} and final['49']['immune_tmpl'] == {}
    staged = [json.loads(line) for line in (RUN / 'hp-fixture.jsonl').read_text().splitlines()]
    assert [(r['target'], r['caster'], r['after']) for r in staged] == [(24, 11, 1)]
    integrity = json.loads((PHASE / 'live/device_integrity-correction-1.json').read_text())
    assert integrity['document_count'] == 113 and all(integrity[k] for k in (
        'document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
        'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed'))
    output = dict(phase='7I-2', run='correction-1', verdict='PASS',
        tier='CONFIRMED original-client receiver/state proof for the F1/F2 correction; staged tower-24 HP fixture; not gameplay parity',
        original_receiver_enter_done_counts={str(k): v for k, v in sorted(Counter(r['opcode'] for r in done).items())},
        observer_errors=0, initial_protection_669=26, initial_well_669=2, initial_protection_661=26,
        protection_keys={str(g): keys[g] for g in PROTECTED},
        pedestal_initial_client_state={str(g): initial[str(g)] for g in (45, 46, 49, 50)},
        unlock_on_tower_24=[dict(opcode=op, unit=a[0]['unit_guid'], key=a[2] if op == 662 else a[1])
                            for op, a in unlock],
        post_unlock_client_state={str(g): final[str(g)] for g in (25, 49)},
        observed_f3_limit='Client immune_tmpl holds only the protection key; no default (key=GUID) immunity '
                          'for towers or pedestals is present. F3 is excluded from this correction.',
        fixture_disclosure=dict(test_only_positions=True, test_only_hp=True, hp_fixture_targets=[24],
                                prerequisite_deaths_staged=[], attack_input_injected=False,
                                notification_injected=False),
        restoration=integrity,
        private_evidence_sha256={str(p.relative_to(PHASE)).replace('\\', '/'): sha(p) for p in (
            runtime, RUN / 'events.jsonl', RUN / 'hp-fixture.jsonl')},
        observer_hashes=json.loads((PHASE / 'live/observer_hashes-correction-1.json').read_text()))
    if TARGET.exists():
        assert json.loads(TARGET.read_text()) == output, 'sealed correction live proof changed'
    else:
        TARGET.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8')
    print('PASS: F1/F2 original receivers, client buff/immunity state, unlock order and restoration')


if __name__ == '__main__':
    main()
