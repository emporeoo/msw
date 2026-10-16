"""Verify private startup evidence and publish only nonsecret protocol facts."""
from bisect import bisect_right
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import sys
import zlib

import msgpack

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.protocol import decode

spec = importlib.util.spec_from_file_location('prior', OUT.parent / 'phase7c3-hero-confirm/publish.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def plain(value):
    if isinstance(value, bytes): return value.decode()
    if isinstance(value, msgpack.ExtType):
        return dict(extension=value.code, value=msgpack.unpackb(value.data) if value.code == 44 else value.data.decode())
    if isinstance(value, (tuple, list)): return [plain(v) for v in value]
    if isinstance(value, dict): return {plain(k): plain(v) for k, v in value.items()}
    return value


def notification(frame_hex):
    return msgpack.unpackb(decode(bytes.fromhex(frame_hex)[6:], 'NotifyMessage')['message'],
                           raw=False, strict_map_key=False)


def verify(name):
    folder = OUT / 'private' / name
    events = json.loads((folder / 'combat_capture.json').read_text())['records']
    transport = prior.verify_streams(events)
    hall = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    responses = [r for r in hall if 'plain_frame_hex' in r and 'hex' in r]
    parser = FrameParser()
    frames = parser.feed(zlib.decompressobj().decompress(b''.join(bytes.fromhex(r['hex']) for r in responses)))
    parser.finish()
    assert [f.encode().hex() for f in frames] == [r['plain_frame_hex'] for r in responses]
    transport.update(hall_outbound_verified=True, independent_zlib_streams=True)
    order = []
    for e in events:
        if e['event'] == 'combat_response' and e['gate_index'] == 8:
            values = notification(e['plain_frame_hex'])
            order.append(dict(direction='S->C', gate=8, method=e['method'], opcode=values[-1],
                              parameters=plain(values[:-1]), timestamp_utc=e['timestamp_utc']))
        elif e['event'] == 'combat_frame' and e['method_index'] == 7:
            values = notification(e['frame_hex'])
            order.append(dict(direction='C->S', gate=7, opcode=values[-1], parameters=plain(values[:-1]),
                              timestamp_utc=e['timestamp_utc']))
    sent = [r['opcode'] for r in order if r['direction'] == 'S->C']
    index = sent.index(235)
    startup = sent[index:]
    expected = [235]
    if name.startswith('actors'): expected += [222] * 10
    if name.startswith('mapinit'):
        expected += [222] * 10 + [245, 246] + [245] * 9 + [245] * 42 + [350] + [325] * 100 + [409]
    assert startup == expected and 228 not in sent and sent.count(235) == 1
    completion = next(r for r in order if r['direction'] == 'C->S' and r['opcode'] == 487)
    tick = next(r for r in order if r['direction'] == 'S->C' and r['opcode'] == 235)
    assert completion['timestamp_utc'] < tick['timestamp_utc'] and tick['parameters'] == [0, [], True, 1]
    log = (folder / 'boundary-runtime.txt').read_text(errors='replace')
    assert 'Traceback (most recent call last)' not in log
    runtime = prior.runtime_records(log, 'PHASE7B_JSON ')
    for opcode in set(startup):
        assert sum(r['event'] == 'bootstrap_notify_completed' and r.get('opcode') == opcode for r in runtime) == startup.count(opcode)
    gates = sorted({r['tick']: r for r in prior.runtime_records(log, 'PHASE7A_JSON ')
                    if r['event'] == 'match_sample'}.values(), key=lambda r: r['tick'])
    ticks = [r['tick'] for r in gates]
    def connected(row):
        i = bisect_right(ticks, row['tick']) - 1
        return i >= 0 and i + 1 < len(gates) and row['tick'] - ticks[i] <= 2000 and ticks[i + 1] - row['tick'] <= 2000 and all(
            (gates[j].get(k) or {}).get('status') == 5
            for j in (i, i + 1) for k in ('hall_gate', 'combat_gate'))
    state = [r for r in runtime if r['event'] == 'startup_notify_state'][-1]
    assert connected(state)
    pongs = [r['timestamp_utc'] for r in hall if r['event'] == 'hall_response'
             and r['request_name'] == 'HallPing' and r['timestamp_utc'] >= completion['timestamp_utc']]
    assert pongs
    transport['hall_pongs_after_completion'] = len(pongs)
    evidence = dict(startup_packets=len(startup), opcode_counts={n: startup.count(n) for n in sorted(set(startup))},
                    receiver_completions_verified=True, tracebacks=0, both_sockets_connected_at_checkpoint=True,
                    actor_count=len(state['actors']), client_tick_at_checkpoint=state['total_tick'],
                    server_ticks=[0, 0], recurring_sync=False, gameplay_start_sent=False,
                    completion_to_first_tick_ms=(datetime.fromisoformat(tick['timestamp_utc'])
                        - datetime.fromisoformat(completion['timestamp_utc'])).total_seconds() * 1000)
    if name.startswith('mapinit'):
        actual = next(r for r in runtime if r['event'] == 'map_init_runtime')
        assert connected(actual) and len(actual['units']) == 50 and actual['grass_count'] == 100
        assert set(actual['components']) == {'spawn', 'monster', 'res_occupy', 'building_boom'}
        assert state['main_unit_guid'] == 11 and len(state['actors']) == 10
        heroes = [u for u in actual['units'] if u['actor_guid'] is not None]
        assert len(heroes) == 10 and all(u['model'] and u['actor_guid'] == u['guid'] - 10 for u in heroes)
        assert {u['guid'] for u in actual['units']} == set(range(11, 63)) - {43, 44}
        assert state['map_components'] and not next(r for r in runtime
            if r['event'] == 'startup_notify_state' and r['opcode'] == 350)['map_components']
        map_packet = next(r for r in order if r['direction'] == 'S->C' and r['opcode'] == 409)
        post = [r for r in order if r['direction'] == 'C->S' and r['timestamp_utc'] > map_packet['timestamp_utc']]
        assert post[0]['opcode'] == 546 and [r['opcode'] for r in post] == [546] + [515] * 4
        save('map_init_live.json', dict(classification='CONFIRMED live mapinit-05', packet=map_packet,
            plain_frame_hex='0800000008000a0491cd0199', runtime=actual, main_unit_guid=state['main_unit_guid'],
            registered_units=50, building_notifications=42, registered_buildings=40,
            source_excluded_door_guids=[43, 44], actor_count=10, tracebacks=0,
            both_sockets_connected=True, visible_ui='original VS loading screen100%', gameplay_started=False))
        save('first_post_map_init.json', dict(classification='CONFIRMED runtime state and observed client traffic',
            first_direct_state_edge='MapVisual.play_comps empty -> spawn,res_occupy,monster,building_boom',
            first_observed_client_packet=post[0], following_client_packets=post[1:],
            source_cause='NotifySetMainUnit246 -> EquipVisual.InitEquipmentRecommend/NotifySetRecommendEquipments; ConfigVisual.RefreshBattleSetting',
            causal_409_ack=False, requests_applied=False, responses_sent=0,
            next_server_scope='MapSystem core component constructors/Play_Init, before spring/faction-spell/rules/sound and228',
            exact_next_server_packet='UNKNOWN; core component init order must be audited before sending'))
        evidence.update(registered_units=50, hero_models=10, map_components=sorted(actual['components']),
                        grass_count=100, main_unit_guid=11, client_step=actual['client_step'],
                        client_game_status=actual['game_status'], post_map_notification_opcodes=[r['opcode'] for r in post])
    return transport, order, evidence


if __name__ == '__main__':
    runs = {name: verify(name) for name in ('tick-01', 'actors-04', 'mapinit-05')}
    save('transport_verification.json', {n: v[0] for n, v in runs.items()})
    save('message_order.json', {n: v[1] for n, v in runs.items()})
    save('live_state_evidence.json', {n: v[2] for n, v in runs.items()})
    print('Verified all three live startup checkpoints, exact166-packet final chain, coherent runtime and independent streams')
