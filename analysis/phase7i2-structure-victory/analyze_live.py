"""Verify the retained original-client proof and publish only bounded combat facts."""
from collections import Counter
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
RUN = PHASE / 'private/live/attempt-9'
UI = PHASE / 'private/ui'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(text, marker):
    return [json.loads(line.split(marker, 1)[1]) for line in text.splitlines() if marker in line]


def main():
    runtime = UI / 'a9-protected-retreat-runtime.txt'
    text = runtime.read_text(errors='replace')
    entered = records(text, 'PHASE7I2_RECV_ENTER ')
    done = records(text, 'PHASE7I2_RECV_DONE ')
    structures = records(text, 'PHASE7I2_STRUCTURES ')
    assert Counter(r['opcode'] for r in entered) == Counter(r['opcode'] for r in done)
    assert 'PHASE7I2_OBSERVER_ERROR' not in text
    gameovers = [r for r in done if r['opcode'] == 230]
    assert len(gameovers) == 1
    over = gameovers[0]
    assert over['args'][:4] == [1, None, {'unit_guid': 34}, [2]]
    assert over['args'][4]['reason'] == 1
    first = done[:done.index(over)+1]
    additions = [r['args'] for r in first if r['opcode'] == 669]
    removals = [r['args'] for r in first if r['opcode'] == 670]
    assert len(additions) == 16
    assert [r[0]['unit_guid'] for r in removals] == [25, 26, 34]
    keys = {r[0]['unit_guid']: r[1] for r in additions}
    assert all(keys[r[0]['unit_guid']] == r[1] for r in removals)
    assert all(sum(r['opcode'] == 248 and r['args'][1] == {'unit_guid': guid}
                   for r in first) == 1 for guid in (24, 25, 26, 34))
    assert not any(r['opcode'] == 249 and r['args'][0] == {'unit_guid': 34} for r in done)
    assert any(r['opcode'] == 461 and r['args'][:2] == [41, 16] for r in first)
    cures = [r['args'][:3] for r in first if r['opcode'] == 259]
    assert len(cures) == 5 and all(r[0] == {'unit_guid': 12} and r[2] > 0 for r in cures)
    state_rows = [json.loads(line) for line in (RUN/'structure-states.jsonl').read_text().splitlines()]
    ended = next(r for r in state_rows if r['end']['is_gameover'])
    assert ended['hp']['34'] == 0
    end = ended['end']
    assert end['shutdown_deadline'] == end['over_tick'] + 3000
    events = [json.loads(line) for line in (RUN/'events.jsonl').read_text().splitlines()]
    shutdown = [r for r in events if r['event'] == 'match_shutdown']
    assert len(shutdown) == 1 and shutdown[0]['shutdown_count'] == 1
    assert shutdown[0]['tick'] >= end['shutdown_deadline']
    assert any(r['method'] == 'CombatGameShutdown' and r['tick'] == end['shutdown_deadline']
               for r in shutdown[0]['trace'])
    returns = [r for r in events if r['event'] == 'match_end_request']
    assert len(returns) == 1 and returns[0]['state'] == 'RELEASED'
    assert sum(r['event'] == 'selection_completed' for r in events) == 2
    assert (RUN/'position-fixture-2.json').exists()
    last = json.loads((RUN/'structure-current.json').read_text())
    assert not last['end']['is_gameover'] and '25' in last['protected']
    assert last['hp']['24'] == 5000 and last['hp']['25'] == 7500
    assert structures[-1]['25']['health'] == 7500
    assert structures[-1]['25']['immune']['attack_select'] == 1
    actions = [json.loads(line) for line in (UI/'ui-actions.jsonl').read_text().splitlines()]
    assert all(any(r['label'] == label for r in actions) for label in (
        'a9-protected-attack-one', 'a9-protected-attack-two'))
    staged = [json.loads(line) for line in (RUN/'hp-fixture.jsonl').read_text().splitlines()]
    assert [r['target'] for r in staged] == [24, 25, 26, 34]
    assert all(r['caster'] == 11 and r['after'] == 1 for r in staged)
    integrity = json.loads((PHASE/'live/device_integrity-attempt-9.json').read_text())
    assert integrity['document_count'] == 113
    assert all(integrity[k] for k in ('document_hashes_identical', 'neox_identical',
        'apk_obb_native_identical', 'npks_identical', 'guest_unchanged', 'client_stopped',
        'generated_overlay_removed'))
    screenshots = ['a9-t2-result', 'a9-victory-check', 'a9-victory', 'a9-result-detail',
        'a9-hall-restored', 'a9-second-map', 'a9-protected-after']
    output = dict(phase='7I-2', run='attempt-9', verdict='PASS',
        tier='CONFIRMED original-client staged mechanism proof; not full-health gameplay parity',
        original_receiver_enter_done_counts={str(k):v for k,v in
            sorted(Counter(r['opcode'] for r in done).items())},
        observer_errors=0, first_match_initial_immune_count=16,
        unlocks=[dict(unit=r[0]['unit_guid'], key=r[1]) for r in removals],
        actual_client_lethal_hits=[dict(unit=r['target'], tick=r['tick'],
            pre_hit_health_fixture=r['after']) for r in staged],
        well_kills_enemy_16=True, ally_12_cures=[r[1:] for r in cures],
        base_victory=dict(reason=1, event=None, base=34, failed_factions=[2],
            over_tick=end['over_tick'], shutdown_deadline=end['shutdown_deadline'],
            shutdown_observed_tick=shutdown[0]['tick'], shutdown_count=1),
        base_delete_249_count=0, visible_win=True, normal_results=True,
        hall_return_state='RELEASED', same_gateway_process=True, allocations_entered=2,
        rebuilt_protected_tower_25=dict(health=7500, predecessor_24_health=5000,
            attack_select_immune=1, client_attack_gestures=2,
            limit='Client selection refusal; no hostile 489 is fabricated. Server rejection is separately integration-tested.'),
        fixture_disclosure=json.loads((RUN/'proof-provenance.json').read_text()),
        results_limit='Existing skeletal result statistics, including KDA/objective totals, are not parity evidence.',
        restoration=integrity,
        private_evidence_sha256={str(p.relative_to(PHASE)).replace('\\','/'):sha(p)
            for p in [runtime, RUN/'events.jsonl', RUN/'structure-states.jsonl',
                RUN/'hp-fixture.jsonl', RUN/'proof-provenance.json']
                + [UI/(name+'.png') for name in screenshots]})
    target = PHASE/'live-proof.json'
    if target.exists():
        assert json.loads(target.read_text()) == output, 'sealed live proof changed'
    else:
        target.write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8')
    print('PASS: original receivers, actual lane/base hits, WIN/results, requeue, protection and restoration')


if __name__ == '__main__':
    main()
