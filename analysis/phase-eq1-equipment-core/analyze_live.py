"""Seal authentic requests, original receiver completion and staged attack evidence."""
from collections import Counter
import hashlib
import json

import msgpack

from preflight import PHASE, ROOT, sha, verify
from wire_oracle import validate
from server.combat_gateway.pregame import client_values
from server.dev_gateway.framing import FrameParser


def unpack_hex(raw):
    frame = FrameParser().feed(bytes.fromhex(raw))[0]
    return client_values(frame) if frame.method_index in (7, 8) else None


def main():
    verify()
    run = PHASE / 'private/live/implementation-2'
    events = [json.loads(s) for s in (run / 'events.jsonl').read_text().splitlines()]
    log_path = run / 'runtime-final.txt'
    log = log_path.read_text(errors='replace')
    assert not log.count('PHASEEQ1_OBSERVER_ERROR')
    assert not log.count('Traceback (most recent call last):')
    client = {}
    for tag in ('ENTER', 'DONE'):
        marker = 'PHASEEQ1_RECV_' + tag + ' '
        client[tag] = [json.loads(line.split(marker, 1)[1]) for line in log.splitlines() if marker in line]
    assert Counter(r['opcode'] for r in client['ENTER']) == Counter(r['opcode'] for r in client['DONE'])
    assert [r['args'] for r in client['ENTER']] == [r['args'] for r in client['DONE']]
    assert Counter(r['opcode'] for r in client['DONE'])[265] == 4
    incoming, outgoing = [], []
    for row in events:
        if row['event'] == 'combat_frame' and row.get('method_index') == 7:
            values = unpack_hex(row['frame_hex'])
            if values[-1] in (496, 497):
                assert len(values) == 3 and values[0] == msgpack.ExtType(43, b'11')
                incoming.append(dict(method=7, opcode=values[-1], unit_ext=43,
                    unit_guid=11, argument=values[1], frame_sha256=hashlib.sha256(bytes.fromhex(row['frame_hex'])).hexdigest()))
        elif row['event'] == 'combat_response' and 'plain_frame_hex' in row:
            values = unpack_hex(row['plain_frame_hex'])
            if values is not None:
                outgoing.append((row, values))
    assert [(r['opcode'], r['argument']) for r in incoming] == [(496, 1001), (496, 1004), (497, 0), (496, 1029)]
    gear = [(i, row, values) for i, (row, values) in enumerate(outgoing) if values[-1] == 265]
    assert len(gear) == 4
    assert [v[1] for _, _, v in gear] == [[], [0], [0], []]
    assert [v[3:6] for _, _, v in gear] == [[1001, 0, []], [1004, 0, []], [0, -1, []], [1029, 0, []]]
    assert [type(v[2]) for _, _, v in gear] == [int, int, float, int]
    for _, _, values in gear:
        validate(values)
    changes = []
    done = client['DONE']
    for index, row in enumerate(done):
        if row['opcode'] != 265:
            continue
        following = next(r for r in done[index + 1:] if r['opcode'] == 261)
        item = row['args'][3]
        before, after = row['main'], following['main']
        if item in (1001, 1004, 0):
            expected = {1001: 20, 1004: 60, 0: -80}[item]
            assert abs(after['attack'] - before['attack'] - expected) < 1e-9
        else:
            assert abs(after['max_health'] - before['max_health'] - 300) < 1e-9
        assert after['equipments'] == ([item] + [None] * 5 if item else [None] * 6)
        changes.append(dict(item=item, level=after['level'], gold_notice=row['args'][2],
            attack_before_261=before['attack'], attack_after_261=after['attack'],
            max_hp_before_261=before['max_health'], max_hp_after_261=after['max_health'],
            health_after_261=after['health'], slots=after['equipments']))
    hp_index = gear[-1][0]
    health = outgoing[hp_index - 1][1]
    assert health[-1] == 255 and health[2] is True
    validate(health)
    next_mod = next(values for _, values in outgoing[hp_index + 1:] if values[-1] == 261)
    assert any(code == 6 for guid, mods in next_mod[0] if guid == 11 for code, _ in mods)
    states_path = run / 'equipment-states.jsonl'
    states = [json.loads(line) for line in states_path.read_text().splitlines()]
    hits = {}
    for state in states:
        for result in state['combat']['attacks']['results']:
            if result['event'] == 'hit':
                hits[result['cast_guid']] = result
    assert len(hits) == 2
    assert [(r['health_before'], r['health'], r['reduction']) for r in hits.values()] == [(1226, 1033, 193), (1033, 840, 193)]
    assert any(s['equipment']['11'][0] == 1004 and s['attack'] == 193.275 for s in states)
    result = next(v for _, v in outgoing if v[-1] == 230)
    result_dict = result[-2]
    hero_data = result_dict.get('hero_data', result_dict.get(b'hero_data'))
    hero = next(h for h in hero_data.values() if h.get('hero_guid', h.get(b'hero_guid')) == 11)
    assert hero.get('equipments', hero.get(b'equipments')) == [1029] + [None] * 5
    assert any(r['opcode'] == 230 for r in done)
    assert any(r['event'] == 'match_end_request' and r['method'] == 'LeaveCombatGame' and r['state'] == 'RELEASED' for r in events)
    early = json.loads((PHASE / 'private/live/capture-1/gameplay.json').read_text())
    assert early['movement']['unit_guid'] == 11 and early['movement']['actor_guid'] == 1
    restoration = [json.loads((PHASE / ('live/device_integrity-' + label + '.json')).read_text())
                   for label in ('capture-1', 'implementation-1', 'implementation-2')]
    assert all(r['document_count'] == 113 and all(r[k] for k in ('document_hashes_identical', 'neox_identical',
        'apk_obb_native_identical', 'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed')) for r in restoration)
    screenshots = ('saber-bought', 'ebony-bought', 'equipped-hit', 'sell-detail', 'ebony-sold',
                   'hp-bought', 'result-with-equipment', 'result-equipment-table', 'hall-final')
    record = dict(phase='EQ-1', verdict='PASS', evidence_tier='CONFIRMED original-client staged online mechanism',
        early_496='capture-before-production.json; actual bound actor 1 / unit 11 confirmed',
        incoming=incoming, original_receiver_completed=dict(Counter(r['opcode'] for r in done)),
        python_tracebacks=0, observer_errors=0, changes=changes,
        equipment_hp_notice=dict(opcode=255, explicit_play_anim=True, order=[255, 265, 261]),
        real_melee=dict(caster_level=3, base_attack=113.275, equipment_attack=80,
            effective_attack=193.275, hit_damage=[193, 193], target_hp=[1226, 1033, 840],
            original_client_input=True, injected_damage=False),
        results=dict(original_230_completed=True, equipments=[1029] + [None] * 5,
            score=hero.get('score', hero.get(b'score')), reason=result[0],
            real_ui_surrender=True, icon_visually_verified=True, hall_allocation_released=True),
        staging=json.loads((run / 'proof-provenance.json').read_text()),
        restoration=dict(attempts=3, documents_each=113, all_identical=True, retained_guest_unchanged=True),
        limitations=['Only 1001/1004/1029 live; other four items integration-tier.',
            'No two-client live run; paired gateways and opposing-faction cursors are integration-tier.',
            'Partial-health proportional scaling is integration-tier; live HP purchase was at full health.',
            'Live hero levels advanced naturally; level-1 120/180 is integration-tier.',
            'Application replay intent is indistinguishable from legitimate repeated buys without a transaction ID.',
            'No original dedicated-server parity claim.'],
        private_evidence_sha256={'events.jsonl': sha(run / 'events.jsonl'), 'runtime-final.txt': sha(log_path),
            'equipment-states.jsonl': sha(states_path)},
        screenshot_sha256={name + '.png': sha(PHASE / ('private/client0/' + name + '.png')) for name in screenshots})
    target = PHASE / 'live-proof.json'
    record = json.loads(json.dumps(record))
    if target.exists():
        assert json.loads(target.read_text()) == record, 'live seal changed'
    else:
        target.write_text(json.dumps(record, indent=2) + '\n')
    print('PASS: four authentic shop requests; complete original receivers; two real 193 hits; equipment results; all restorations verified')


if __name__ == '__main__':
    main()
