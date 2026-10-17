"""Publish bounded packet/mapper observations; retain raw client/session data privately."""
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
import msgpack
from server.dev_gateway.protocol import decode


def client_records(text, marker):
    return [json.loads(line.split(marker, 1)[1]) for line in text.splitlines() if marker in line]


def unit_state(snapshot, guid):
    return next(row for row in snapshot['units'] if row['guid'] == guid)


if __name__ == '__main__':
    attempts = []
    for name in ('attempt1', 'attempt2'):
        folder = OUT / 'private' / name
        events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
        text = (folder / 'runtime-final.txt').read_text(errors='replace')
        received = client_records(text, 'PHASE7B_JSON ')
        samples = client_records(text, 'PHASE7E1_JSON ')
        packets = []
        for row in events:
            if row['event'] != 'combat_response' or row['gate_index'] != 8:
                continue
            frame = bytes.fromhex(row['plain_frame_hex'])
            packets.append(msgpack.unpackb(decode(frame[6:], 'NotifyMessage')['message'],
                                          raw=False, strict_map_key=False))
        cures = [p for p in packets if p[-1] == 245 and p[1] == 4999]
        deaths = [p for p in packets if p[-1] in (248, 249, 362)]
        metadata = [p for p in packets if p[-1] == 350]
        completed = [r['opcode'] for r in received if r['event'] == 'bootstrap_notify_completed']
        start = json.loads((folder / 'lifecycle-37.json').read_text())
        end = json.loads((folder / 'lifecycle-38.json').read_text())
        assert len(cures) == 6 and len({p[0] for p in cures}) == 6
        assert len(metadata) == 1 and len(metadata[0][0]) == 36
        assert sum(p[-1] == 351 for p in packets) == 36
        assert [p[-1] for p in deaths] == [248, 362, 248, 249, 249, 248, 249]
        assert [op for op in completed if op in (248, 249, 362)] == [p[-1] for p in deaths]
        assert start['collision_hashes'] == end['collision_hashes']
        assert start['state']['cures'].get('37') is None and end['state']['cures']['38'] == 67
        assert not any(r['event'] == 'combat_protocol_or_transport_error' for r in events)
        assert text.count('Traceback') == 0
        assert text.count('PHASE7E1_OBSERVER_ERROR') == 0
        record = dict(attempt=name, traffic_origin='live-client', client_count=1,
            damage_gameplay=False, mechanism_only=True, metadata_350_count=len(metadata[0][0]),
            received_351_count=completed.count(351), ordinary_245_cures=[dict(
                guid=p[0], unit_id=p[1], faction=p[2], x=p[3], z=p[4], yaw=p[5]) for p in cures],
            death_notification_order=[p[-1] for p in deaths], receiver_tracebacks=0,
            malformed_or_protocol_errors=0, custom_observer_samples=len(samples),
            server_masks_identical=True, tower37_spell_present=True, tower38_spell_absent=True)
        if samples:
            peak = next(r for r in samples if r['cure_count'] == 6)
            final = samples[-1]
            cure_ids = {p[0] for p in cures}
            assert all(unit_state(peak, guid)['mapper']['r'] == 0 for guid in cure_ids)
            assert all(unit_state(peak, guid)['unit_id'] == 4999 for guid in cure_ids)
            assert all(unit_state(peak, guid)['model'] for guid in cure_ids)
            assert final['cure_count'] == 5
            assert unit_state(final, 66)['mapper'] is None
            assert unit_state(final, 66)['unit_id'] is None
            assert unit_state(final, 67)['mapper'] is not None
            assert unit_state(final, 67)['unit_id'] == 4999
            assert unit_state(final, 37)['mapper']['r'] == 6
            assert unit_state(final, 38)['mapper']['r'] == 6
            masks = [r['mask'] for r in samples if r['mask']]
            assert masks and all(m == masks[0] for m in masks)
            assert masks[0][180]
            record.update(client_peak_cures=6, six_cures_registered_radius_zero=True,
                six_cure_models_created=True, final_client_cure_count=5,
                cure37_mapper_and_unit_removed=True, cure38_retained_without_spell=True,
                released_tower_mapper_objects_retained=True, client_collision_window_cells=len(masks[0]),
                client_blocked_cells=sum(masks[0]), client_collision_window_identical=True,
                tower37_center_blocked_after_release=True, custom_observer_errors=0)
        else:
            record['limitation'] = 'custom observer replaced during connection fallback; standard receiver only'
        attempts.append(record)
    assert attempts[1]['six_cures_registered_radius_zero']
    value = dict(verdict='bounded-complete', attempts=attempts, source_and_test_only=[
        'early enemy-hero trigger audience', 'opposite-faction 351 routing', 'autocard skip',
        'orientation-zero rejection/fallback'], not_live_proven=[
        'authentic damage', 'hero movement crossing the cure positions',
        'native proximity boundary and same-deadline scheduler order', 'original dedicated server'])
    (OUT / 'live_proof.json').write_text(json.dumps(value, indent=2) + '\n')
    print('Verified', len(attempts), 'one-client attempts; second includes client mapper/collision evidence')
