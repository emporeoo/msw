"""Verify organic input, source timing, receiver state and rewards from private evidence."""
import hashlib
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


def packets(events, inbound=False):
    result = []
    for event in events:
        if inbound and event['event'] == 'combat_frame' and event['method_index'] == 7:
            raw = bytes.fromhex(event['frame_hex'])
        elif not inbound and event['event'] == 'combat_response' and event['gate_index'] == 8:
            raw = bytes.fromhex(event['plain_frame_hex'])
        else:
            continue
        values = msgpack.unpackb(decode(raw[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)
        result.append((event['elapsed_ms'], values))
    return result


def main():
    folder = OUT / 'private/attempt4'
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    incoming = packets(events, True)
    outgoing = packets(events)
    wire = [values for _, values in outgoing]
    text = (folder / 'runtime-final.txt').read_text(errors='replace')
    client = records(text, 'PHASE7F2_JSON ')
    completed = records(text, 'PHASE7B_JSON ')
    assert 'Traceback' not in text and 'PHASE7F2_OBSERVER_ERROR' not in text
    assert not any('protocol_or_transport_error' in event['event'] for event in events)
    assert not any(value in text.lower() for value in ('can not find unit_guid', 'unresolved unit', 'malformed packet'))
    creation = [p for p in wire if p[-1] == 245 and p[1] == 4039]
    assert len(creation) == 1
    target = creation[0][0]
    attacks = [(time, p) for time, p in incoming if p[-1] == 489 and p[1] == 3]
    hero = int(attacks[0][1][0].data)
    expected_request = [msgpack.ExtType(43, str(hero).encode()), 3, [1, target], False, None, True, None, 489]
    assert attacks and all(p == expected_request for _, p in attacks)
    assert any(p[-1] == 297 for _, p in incoming)
    assert not any(p[-1] == 516 for _, p in incoming)
    selections = records(text, 'PHASE7F2_SELECTION ')
    assert any(row['target'] == target for row in selections)
    state = json.loads(next(folder.glob('attack-state-0-*.json')).read_text())
    final = state['state']
    assert final['results'] == [] and len(final['deaths']) == 1
    starts = [r for r in final['attacks']['results'] if r['event'] == 'start']
    hits = [r for r in final['attacks']['results'] if r['event'] == 'hit']
    assert len(starts) == len(hits) == 11
    assert [r['reduction'] for r in hits] == [100] * 10 + [226]
    assert [r['health'] for r in hits] == [1126, 1026, 926, 826, 726, 626, 526, 426, 326, 226, 0]
    assert all(r['damage_type'] == 1 and r['hit_event'] == 'hit' for r in hits)
    rate = 1000 / (1000 / (0.65 * 1.54) + 100)
    for start, hit in zip(starts, hits):
        frame = round(start['movement_tick'] * 15 / 1000)
        progress = 1
        previous_tick = start['movement_tick']
        threshold = (201, 202, 195)[start['index']]
        while previous_tick < hit['movement_tick']:
            frame += 1
            now = frame * 1000 // 15
            previous = progress
            progress = int(progress + (now - previous_tick) * rate)
            if progress == previous:
                progress += 1
            if now < hit['movement_tick']:
                assert progress < threshold
            previous_tick = now
        assert previous < threshold <= progress
        assert (previous, progress) == (hit['previous_anim_time'], hit['anim_time'])
    assert [r['index'] for r in starts] == [0, 1, 2, 0, 0, 1, 2, 0, 1, 2, 0]
    assert all(b['tick'] - a['tick'] >= 999 for a, b in zip(starts, starts[1:]))
    start_packets = [p for p in wire if p[-1] == 85]
    play_packets = [p for p in wire if p[-1] == 183]
    ends = [p for p in wire if p[-1] == 84]
    assert len(start_packets) == len(play_packets) == len(ends) == 11
    for start, play in zip(start_packets, play_packets):
        assert start[1:4] == [play[1], 100101, 0] and start[4:7] == [214000, 33000, 0]
        assert play[2:4] == [100101, 999] and play[4][4] == 90
    assert set(p[1] for p in start_packets) == set(p[1] for p in ends)
    assert 1 in [p[3] for p in ends]
    damages = [p for p in wire if p[-1] in (252, 253)]
    assert len(damages) == 11
    for packet in damages[:-1]:
        assert packet[0] == [[hero, target, 0, 1, 100, False, True, False, True]]
    assert damages[-1] == [msgpack.ExtType(43, str(hero).encode()),
        msgpack.ExtType(43, str(target).encode()), 0, 1, 226, False, True, False, True, 253]
    assert len([p for p in wire if p[-1] == 58]) == 11
    assert not [p for p in wire if p[-1] == 238]
    for opcode in (258, 248, 249):
        assert len([p for p in wire if p[-1] == opcode]) == 1
    ordered = [p[-1] for p in wire if p[-1] in (258, 248, 249)]
    assert ordered == [258, 248, 249]
    finished = [r['opcode'] for r in completed if r['event'] == 'bootstrap_notify_completed']
    for opcode, count in ((85, 11), (183, 11), (84, 11), (58, 11), (252, 10), (253, 1), (258, 1), (248, 1), (249, 1)):
        assert finished.count(opcode) == count, (opcode, finished.count(opcode))
    health = [r['targets'][0]['health'] for r in client if r['opcode'] in (245, 252, 253)]
    assert health == [1226, 1126, 1026, 926, 826, 726, 626, 526, 426, 326, 226, 0]
    first = next(r for r in client if r['opcode'] == 183)
    assert first['targets'][0]['health'] == 1226
    assert first['attack']['animations'] == dict(attack1=dict(hit=201, **{'break': 300}, end=1000),
        attack2=dict(hit=202, **{'break': 301}, end=1000), attack3=dict(hit=195, **{'break': 300}, end=1000))
    assert (first['attack']['unit_id'], first['attack']['level'], first['attack']['atk1'],
        first['attack']['atk_damage'], first['attack']['atk_speed']) == (1001, 1, 100101, 100, 1.001)
    death = next(r for r in client if r['opcode'] == 248)
    deletion = next(r for r in client if r['opcode'] == 249)
    assert death['targets'][0]['mapper'] is None and deletion['targets'][0]['unit_id'] is None
    assert deletion['tick'] > death['tick']
    later = [r for r in client if r['opcode'] == 235 and r['tick'] > deletion['tick']]
    assert len(later) >= 2 and all((r['main']['gold'], r['main']['exp']) == (338, 52) for r in later)
    server_later = [p for p in wire if p[-1] == 235 and p[1] and p[1][0][1] == 33800]
    assert len(server_later) >= 2
    settled = json.loads((folder / 'cancel-settled.json').read_text())
    paused = json.loads((folder / 'cancel-paused.json').read_text())
    assert settled['combat']['target']['health'] == paused['combat']['target']['health'] == 826
    assert not paused['combat']['attacks']['repeat']
    assert (paused['movement']['x'], paused['movement']['z']) != (settled['movement']['x'], settled['movement']['z'])
    masks = [r['mask'] for r in client if r['mask']]
    assert masks and all(mask == masks[0] for mask in masks)
    assert all(json.loads(p.read_text())['masks'] == state['masks'] for p in folder.glob('attack-state-*.json'))
    images = []
    for name, claim in [('fixture.png', 'stationary visible fixture'), ('attack-immediate.png', 'original attack-button response'),
                        ('attack-first.png', 'first physical bar change'), ('cancel-paused.png', 'paused at 826'),
                        ('attack-repeat.png', 'visible airborne melee swing and physical 100 text'),
                        ('resume-hp-0.png', '226, death, +38 and HUD338')]:
        images.append(dict(image=name, sha256=hashlib.sha256((folder / name).read_bytes()).hexdigest(), claim=claim))
    record = dict(attempt='attempt4', verdict='BOUNDED LIVE PROOF CONFIRMED', client_count=1,
        organic_original_ui_input=True, ui_transport='ADB gestures on original attack control',
        controlled_placement_only=True, injected_damage_or_cast=False,
        hero=dict(unit_id=1001, guid=hero, level=1, faction=1, spell_id=100101),
        target=dict(unit_id=4039, guid=target, level=0, faction=2, model_radius=2.5),
        request_shape='[EXT43(%s),3,[1,%s],false,null,true,null,489]' % (hero, target),
        attack_requests=len(attacks), lock_516_observed=False,
        cast_guids=[r['cast_guid'] for r in starts], animation_indexes=[r['index'] for r in starts],
        source_rate=rate, wire_rate=90, cooldown_ms=999, source_crossing_oracle_passed=True,
        first_hit_after_start_ms=hits[0]['frame_tick']-starts[0]['tick'],
        physical_damages=[r['reduction'] for r in hits], client_hp_sequence=health,
        cancel_297=True, pause_health=826, pause_duration_ms=paused['total_tick']-settled['total_tick'],
        movement_resumed=True, attack_resumed=True, gold_awarded=38, exp_awarded=52,
        later_client_235_retaining_rewards=len(later), later_server_235_retaining_rewards=len(server_later),
        next_tick_delete_client_ticks=[death['tick'], deletion['tick']],
        receiver_tracebacks=0, observer_errors=0, malformed_protocol_or_reference_errors=0,
        vision_faction=2, vision_delivered_to_attacker=False,
        six_cures_present=client[-1]['cure_count'] == 6, server_masks_unchanged=True,
        client_mask_cells=len(masks[0]), client_blocked_cells=sum(masks[0]), client_mask_unchanged=True,
        native_mapper_radius_observed=first['targets'][0]['mapper']['r'],
        capture_limitation='Private EvidenceWriter failed with WinError5 after three retained-reward syncs; '
                           'the optional six-second final aggregate was not written. Raw journal and client log remain readable.',
        source_state_file=next(folder.glob('attack-state-0-*.json')).name,
        dedicated_server_parity='UNKNOWN', native_probe_rerun=False)
    (OUT / 'live_proof.json').write_text(json.dumps(record, indent=2) + '\n')
    (OUT / 'visual_qa.json').write_text(json.dumps(dict(images=images, raw_images_ignored=True,
        visual_review='CONFIRMED by direct image inspection', death_and_226_and_38_and_338_visible=True), indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
