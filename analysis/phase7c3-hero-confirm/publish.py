"""Publish selection contracts and verify captured streams without exposing login data."""
import hashlib
from bisect import bisect_right
import json
from pathlib import Path
import struct
import sys
import zlib

import msgpack

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.protocol import decode
from server.dev_gateway.matchmaking import plain


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def notification(frame_hex):
    return msgpack.unpackb(decode(bytes.fromhex(frame_hex)[6:], 'NotifyMessage')['message'],
                           raw=False, strict_map_key=False)


def verify_streams(events):
    raw = b''.join(bytes.fromhex(e['hex']) for e in events if e['event'] == 'combat_tcp_bytes')
    length = struct.unpack_from('<I', raw)[0] + 4
    parser = FrameParser()
    inbound = parser.feed(raw[:length])
    inbound += parser.feed(zlib.decompressobj().decompress(raw[length:]))
    parser.finish()
    assert [f.encode().hex() for f in inbound] == [e['frame_hex'] for e in events if e['event'] == 'combat_frame']
    responses = [e for e in events if e['event'] == 'combat_response']
    parser = FrameParser()
    outbound = parser.feed(zlib.decompressobj().decompress(
        b''.join(bytes.fromhex(e['wire_hex']) for e in responses)))
    parser.finish()
    assert [f.encode().hex() for f in outbound] == [e['plain_frame_hex'] for e in responses]
    return dict(inbound_frames=len(inbound), outbound_frames=len(outbound),
                combat_inbound_verified=True, combat_outbound_verified=True)


def runtime_records(log, marker):
    return [json.loads(line.split(marker, 1)[1]) for line in log.splitlines() if marker in line]


if __name__ == '__main__':
    transport = {}
    for run in ('period-01', 'accept-02'):
        events = json.loads((OUT / 'private' / run / 'combat_capture.json').read_text())['records']
        transport[run] = verify_streams(events)
    run = OUT / 'private/accept-02'
    events = json.loads((run / 'combat_capture.json').read_text())['records']
    order = []
    names = {1452: 'NotifyPlayerSelectHero', 1453: 'NotifyPlayerConfirmSelectHero',
             1455: 'NotifyPlayerSelectHeroInfo', 1800: 'NotifyUploadVoiceState'}
    for event in events:
        if event['event'] == 'combat_response':
            row = dict(direction='S->C', method=event['method'], gate_index=event['gate_index'],
                       timestamp_utc=event['timestamp_utc'], wire_length=event['wire_length'],
                       plain_length=len(bytes.fromhex(event['plain_frame_hex'])))
            if row['gate_index'] == 8:
                values = notification(event['plain_frame_hex'])
                row['opcode'] = values[-1]
                if values[-1] == 1402:
                    row['parameters'] = plain(values[:-1])
                if values[-1] == 1405:
                    member, info, opcode = values
                    assert member == msgpack.ExtType(47, b'4d53574c4f47494e30303031')
                    assert info == {b'select_hero': 1001, b'select_status': 1, b'hero_info': {}}
                    save('select_update.json', dict(method='NotifySelectHero', opcode=opcode, gate_index=8,
                        wrapper='[EXT47(human_guid),select_hero_info,1405]',
                        member_extension=dict(code=member.code, guid=member.data.decode()), info=plain(info),
                        keys='BIN', integers=['select_hero', 'select_status'],
                        timestamp_utc=event['timestamp_utc'], plain_frame_hex=event['plain_frame_hex']))
            order.append(row)
        elif event['event'] == 'combat_frame':
            gate = event['method_index']
            row = dict(direction='C->S', gate_index=gate, timestamp_utc=event['timestamp_utc'])
            if gate == 7:
                values = notification(event['frame_hex'])
                row.update(opcode=values[-1], method=names.get(values[-1], 'unclassified'),
                           parameters=plain(values[:-1]))
                if values[-1] in (1452, 1453):
                    confirm = values[-1] == 1453
                    request = json.loads((run / ('confirm_request.json' if confirm else 'first_selection_request.json')).read_text())
                    request.update(timestamp_utc=event['timestamp_utc'], plain_frame_hex=event['frame_hex'],
                        parameter_wire_types=['BIN', 'INT', 'BOOL'], selection_period=3,
                        trigger='original Lock Hero button' if confirm else 'original Captain America tile',
                        action_origin='agent using original visible UI through emulator input', automatic=False,
                        service_route=None, callback_id=None,
                        state_effect='captured only; remains SELECT1' if confirm else 'temporary member hero1001/statusSELECT1')
                    save('confirm_request.json' if confirm else 'select_request.json', request)
            elif gate == 4:
                service = decode(bytes.fromhex(event['frame_hex'])[6:], 'ServiceMessage')
                index = service['entity_msg']['method']['index']
                row.update(method_index=index, parameters='<private login data / infrastructure omitted>')
            else:
                row.update(method='connect_server', parameters='<private device identity omitted>')
            order.append(row)
    save('message_order.json', order)
    assert [r.get('opcode') for r in order if r['direction'] == 'S->C' and r['gate_index'] == 8] == [223, 1400, 1402, 1402, 1405]
    log = (OUT / 'private/accept02-final-runtime.txt').read_text(errors='replace')
    records = runtime_records(log, 'PHASE7B_JSON ')
    gates = sorted({r['tick']: r for r in runtime_records(log, 'PHASE7A_JSON ')
                    if r['event'] == 'match_sample'}.values(), key=lambda r: r['tick'])
    ticks = [r['tick'] for r in gates]

    def connected(sample):
        index = bisect_right(ticks, sample['tick']) - 1
        if index < 0 or sample['tick'] - ticks[index] > 1100:
            return False
        return all((gates[index].get(name) or {}).get('status') == 5
                   for name in ('hall_gate', 'combat_gate'))

    samples = sorted({r['tick']: r for r in records if r['event'] == 'bootstrap_sample'
                      and r.get('select_period') == 3 and connected(r)}.values(), key=lambda r: r['tick'])
    accepted = [r for r in samples if r.get('ui_selected_hero') == 1001
                and r.get('ui_display_hero') == 1001 and r.get('ui_has_selected')
                and any(m['type'] == 1 and m['hero'] == 1001 and m['status'] == 1 for m in r['roster'])]
    assert accepted and all(len(r['roster']) == 10 and len(r['ai_members']) == 9 for r in samples)
    assert all(r['client_step'] == 3 and not r['combat_ui'] for r in samples)
    assert 'Traceback' not in log
    save('live_state_evidence.json', dict(run='accept-02', distinct_period_samples=len(samples),
        accepted_samples=len(accepted), accepted_span_ms=accepted[-1]['tick'] - accepted[0]['tick'],
        client_step=3, select_period=3, ui_selected_hero=1001, ui_display_hero=1001,
        human_runtime_hero=1001, human_runtime_status=1, roster_count=10, ai_count=9,
        only_healthy_connected_samples=True, stale_after_disconnect_samples_excluded=True,
        tracebacks=0, combat_ui_seen=False, loading_started=False,
        evidence_files=['private/accept02-picked-screen.png', 'private/accept02-confirm-screen.png',
                        'private/accept02-final-runtime.txt'],
        accepted_first_sample=accepted[0], accepted_last_sample=accepted[-1]))
    hall = [json.loads(l) for l in (run / 'events.jsonl').read_text().splitlines()]
    responses = [e for e in hall if 'plain_frame_hex' in e and 'hex' in e]
    parser = FrameParser()
    decoded = parser.feed(zlib.decompressobj().decompress(b''.join(bytes.fromhex(e['hex']) for e in responses)))
    parser.finish()
    assert [f.encode().hex() for f in decoded] == [e['plain_frame_hex'] for e in responses]
    begin = next(e['timestamp_utc'] for e in events if e['event'] == 'selection_period_activated')
    end = next(e['timestamp_utc'] for e in events if e['event'] == 'combat_disconnected')
    pongs = [dict(timestamp_utc=e['timestamp_utc'], request=e['request_name']) for e in hall
             if e['event'] == 'hall_response' and e['request_name'] == 'HallPing' and begin <= e['timestamp_utc'] <= end]
    assert pongs
    transport.update(independent_zlib_streams=True, hall_outbound_verified=True,
        hall_response_frames=len(decoded), hall_pongs_during_selection=pongs,
        loading_notification_sent=False, confirmation_acknowledged=False)
    save('transport_verification.json', transport)
    state = json.loads((run / 'hero_selection.json').read_text())
    assert state['state'] == 'CONFIRM_CAPTURED' and state['select_period'] == 3
    save('accepted_state.json', state)
    historical = json.loads((OUT / 'historical_test_hashes.json').read_text())
    assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == value for name, value in historical.items())
    before, after = (json.loads((OUT / (name + '-db.json')).read_text()) for name in ('before', 'after'))
    assert all(before[k] == after[k] for k in ('accounts', 'players', 'migrations', 'account_count', 'player_count'))
    print('Published selection/confirmation evidence; independent streams and database verified')
