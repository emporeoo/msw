"""Verify packet and read-only client evidence; publish only sanitized results."""
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
import msgpack
from server.dev_gateway.protocol import decode


def records(text, marker):
    return [json.loads(line.split(marker, 1)[1]) for line in text.splitlines() if marker in line]


def summarize(name):
    folder = OUT / 'private' / name
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    if not (folder / 'damage-final.json').exists():
        return dict(attempt=name, combat_proof=False,
                    reason='Account proof watcher absent; connection ended before account creation.')
    text = (folder / 'runtime-final.txt').read_text(errors='replace')
    client = records(text, 'PHASE7F1_JSON ')
    received = records(text, 'PHASE7B_JSON ')
    packets = []
    for event in events:
        if event['event'] == 'combat_response' and event['gate_index'] == 8:
            raw = bytes.fromhex(event['plain_frame_hex'])
            packets.append(msgpack.unpackb(decode(raw[6:], 'NotifyMessage')['message'],
                                          raw=False, strict_map_key=False))
    targets = [p for p in packets if p[-1] == 245 and p[1] == 4039]
    assert len(targets) == 1
    guid = targets[0][0]
    damage = [p for p in packets if p[-1] in (252, 253, 258, 248, 249)]
    assert [p[-1] for p in damage] == [252, 252, 253, 258, 248, 249]
    assert damage[0] == [[[11, guid, 0, 7, 100, False, False, False, True]], [[guid, 1126]], 252]
    assert damage[1] == [[[11, guid, 0, 7, 100, False, False, False, True]], [[guid, 1026]], 252]
    assert damage[2] == [msgpack.ExtType(43, b'11'), msgpack.ExtType(43, str(guid).encode()),
                         0, 7, 1026, False, False, False, True, 253]
    assert damage[3] == [msgpack.ExtType(43, b'11'), 52, 52, 258]
    assert damage[4][3:5] == [{b'11': [[338, 338], 38]}, {b'11': 52}]
    complete = [r['opcode'] for r in received if r['event'] == 'bootstrap_notify_completed'
                and r['opcode'] in (252, 253, 258, 248, 249)]
    assert complete == [252, 252, 253, 258, 248, 249]
    health = [r['targets'][0]['health'] for r in client if r['opcode'] in (245, 252, 253)]
    assert health == [1226, 1126, 1026, 0]
    death = next(r for r in client if r['opcode'] == 248)
    deletion = next(r for r in client if r['opcode'] == 249)
    assert death['targets'][0]['mapper'] is None
    assert deletion['targets'][0]['unit_id'] is None
    assert deletion['tick'] > death['tick']
    assert (death['main']['gold'], death['main']['exp'], death['main']['total_exp']) == (338, 52, 52)
    later = [r for r in client if r['opcode'] == 235 and r['tick'] >= deletion['tick']]
    assert len(later) >= 2 and all((r['main']['gold'], r['main']['exp']) == (338, 52) for r in later)
    syncs = [p[1] for p in packets if p[-1] == 235 and p[1] and p[1][0][1] == 33800]
    assert len(syncs) >= 2 and all(s[0] == [11, 33800, 33800, 3800, 0] for s in syncs)
    assert all(s[-1] == [20, 30000, 30000, 0, 3800] for s in syncs)
    final = json.loads((folder / 'damage-final.json').read_text())
    state = final['state']
    assert len(state['deaths']) == 1 and len(state['results']) == 4
    assert state['results'][-1]['reason'] == 'already_dead'
    assert final['masks_unchanged']
    assert len(final['lifecycle']['cures']) == 6
    masks = [r['mask'] for r in client if r['mask']]
    assert masks and all(m == masks[0] for m in masks)
    assert not text.count('Traceback') and not text.count('PHASE7F1_OBSERVER_ERROR')
    assert not any('protocol_or_transport_error' in e['event'] for e in events)
    unresolved = [line for line in text.splitlines() if any(s in line.lower()
        for s in ('can not find unit_guid', 'unresolved unit', 'malformed packet'))]
    assert not unresolved
    return dict(attempt=name, combat_proof=True, traffic_origin='live-client', client_count=1,
        controlled_fixture=True, controlled_direct_action=True, organic_attacks=False,
        target_guid=guid, target_config=4039, hero_guid=11, client_hp=health,
        packet_order=[245, *complete], exp=52, gold_awarded=38, final_gold=338,
        exp_current=death['main']['exp'], exp_total=death['main']['total_exp'],
        later_client_235_retaining_rewards=len(later), later_server_235_retaining_rewards=len(syncs),
        next_tick_delete_client_ticks=[death['tick'], deletion['tick']],
        one_death_reward_release_delete=True, postdeath_repeated_trigger='already_dead',
        receiver_tracebacks=0, observer_errors=0, malformed_or_protocol_errors=0,
        unresolved_unit_references=0, source_spell_id=state['deaths'][0]['spell_id'],
        soldier_assists=state['deaths'][0]['assists'],
        six_cures_present=True, server_masks_unchanged=True,
        client_static_window_cells=len(masks[0]), client_blocked_cells=sum(masks[0]),
        client_static_window_unchanged=True, client_samples=len(client),
        client_mapper_radius_observed=client[0]['targets'][0]['mapper']['r'],
        limitation='Visible bars reviewed separately; moving minion native parity remains UNKNOWN.')


if __name__ == '__main__':
    attempts = [summarize(name) for name in ('attempt1', 'attempt2', 'attempt3')]
    (OUT / 'live_proof.json').write_text(json.dumps(dict(attempts=attempts,
        dedicated_server_parity='UNKNOWN', native_probe_rerun=False), indent=2) + '\n')
    print(json.dumps(attempts, indent=2))
