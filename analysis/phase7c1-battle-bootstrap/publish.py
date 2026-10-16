"""Publish structural evidence; keep raw device, credential and session bytes private."""
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import msgpack
from server.dev_gateway.activities import rpc_index
from server.dev_gateway.matchmaking import plain
from server.dev_gateway.protocol import decode


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def main():
    names = ['PlayerLoginCombat', 'RequestCombatServerTime', 'CombatPing']
    requests, responses, orders, transport, states = [], [], {}, [], {}
    for run in ('passive-01', 'bootstrap-02'):
        folder = OUT / 'private' / run
        events = json.loads((folder / 'combat_capture.json').read_text())['records']
        order, received, sent = [], [], []
        for event in events:
            if event['event'] not in ('combat_frame', 'combat_response'):
                continue
            outgoing = event['event'] == 'combat_response'
            frame = bytes.fromhex(event['plain_frame_hex' if outgoing else 'frame_hex'])
            index = int.from_bytes(frame[4:6], 'little')
            entry = dict(run=run, direction='S->C' if outgoing else 'C->S', gate_index=index,
                timestamp_utc=event['timestamp_utc'], plain_length=len(frame))
            if outgoing:
                sent.append((frame, bytes.fromhex(event['wire_hex'])))
                entry.update(method=event['method'], wire_length=event['wire_length'])
                if index == 5:
                    data = decode(frame[6:], 'EntityMessage')
                    entry.update(method_index=data['method']['index'], target_entity_hex=data['id'].hex())
                    entry['parameters'] = plain(msgpack.unpackb(data['parameters'], raw=False))
                    entry['parameters']['code'] = '<private session label>'
                elif index == 8:
                    values = plain(msgpack.unpackb(decode(frame[6:], 'NotifyMessage')['message'],
                                                   raw=False, strict_map_key=False))
                    entry.update(notification_opcode=values[-1], parameters=values[:-1],
                        target='implicit genv.player on the combat connection', one_way=True)
                else:
                    entry['parameters'] = {'type': 1}
                responses.append(entry)
            else:
                received.append(frame)
                if index == 2:
                    entry.update(method='connect_server', parameters={
                        'type': 0, 'entityid': 'MSWLOGIN0001', 'dstn': 'game_1',
                        'deviceid': '<redacted>', 'authmsg': '<redacted device UDID>'})
                elif index == 4:
                    service = decode(frame[6:], 'ServiceMessage')
                    entity = service['entity_msg']
                    method_index = entity['method']['index']
                    method = next((n for n in names if rpc_index(n) == method_index), 'UNKNOWN')
                    parameters = plain(msgpack.unpackb(entity['parameters'], raw=False,
                        strict_map_key=False)) if entity.get('parameters') else {}
                    if method == 'PlayerLoginCombat':
                        parameters['data']['d_i'] = '<45-key device map redacted>'
                    elif method == 'CombatPing':
                        parameters['time'] = '<client milliseconds>'
                    entry.update(method=method, method_index=method_index,
                        target_entity_hex=entity['id'].hex(), service_type='CombatService',
                        service_subid=service['service_id']['service_guid'],
                        parameters=parameters, response_sent=False)
                    if method == 'PlayerLoginCombat':
                        entry.pop('response_sent')
                        entry.update(synchronous_result_sent=False, battle_bootstrap_sent=run == 'bootstrap-02')
                elif index == 7:
                    values = plain(msgpack.unpackb(decode(frame[6:], 'NotifyMessage')['message'], raw=False))
                    entry.update(method='NotifyUploadVoiceState', notification_opcode=values[-1],
                        parameters=values[:-1], response_sent=False, category='voice infrastructure')
                else:
                    entry['method'] = 'UNKNOWN'
                requests.append(entry)
            order.append(entry)
        orders[run] = order
        reader = zlib.decompressobj()
        assert b''.join(reader.decompress(wire) for _, wire in sent) == b''.join(f for f, _ in sent)
        incoming = [bytes.fromhex(e['hex']) for e in events if e['event'] == 'combat_tcp_bytes']
        raw = b''.join(incoming)
        first = int.from_bytes(raw[:4], 'little') + 4
        assert raw[:first] == received[0]
        assert zlib.decompressobj().decompress(raw[first:]) == b''.join(received[1:])
        transport.append(dict(run=run, incoming_combat_stream_verified=True,
            outgoing_combat_stream_verified=True, outgoing_frames=len(sent), incoming_frames=len(received)))
        log_name = 'passive-final' if run == 'passive-01' else 'bootstrap-final'
        log = (OUT / ('private/' + log_name + '-runtime.txt')).read_text(errors='replace')
        records = [json.loads(line.split('PHASE7B_JSON ', 1)[1]) for line in log.splitlines()
                   if 'PHASE7B_JSON ' in line]
        network = [json.loads(line.split('PHASE7A_JSON ', 1)[1]) for line in log.splitlines()
                   if 'PHASE7A_JSON ' in line]
        connected = [r for r in network if r['event'] == 'match_sample'
                     and r.get('combat_gate') and r['combat_gate']['status'] == 5
                     and r.get('hall_gate') and r['hall_gate']['status'] == 5]
        samples = [r for r in records if r['event'] == 'bootstrap_sample' and r['client_step'] in (1, 2)]
        # The observer can be installed at both KCP and TCP entry; collapse paired samples.
        unique = {}
        for row in samples:
            unique.setdefault(row['tick'] // 100, row)
        samples = list(unique.values())
        if run == 'bootstrap-02':
            samples = [s for s in samples if s['client_step'] == 2]
            assert samples and all(s['members'] == ['4d53574c4f47494e30303031'] for s in samples)
            assert '>>>InitCombatGame, map_guid:4d53574d4150303030303031' in log
            assert not any(r.get('opcode') in (1400, 225) for r in records)
        states[run] = dict(sample_count=len(samples),
            sample_span_seconds=round((samples[-1]['tick'] - samples[0]['tick']) / 1000, 3),
            first=samples[0], last=samples[-1],
            notification_records=[r for r in records if r['event'].startswith('bootstrap_notify')])
        healthy = [s for s in samples if any(abs(s['tick'] - n['tick']) < 100 for n in connected)]
        states[run]['both_sockets_connected'] = dict(sample_count=len(healthy),
            span_seconds=round((healthy[-1]['tick'] - healthy[0]['tick']) / 1000, 3))
    save('combat_request_catalog.json', requests)
    candidates = {'UpdateCombatServerTime': ['t:int'], 'CombatPong': ['time:int'],
        'CombatSync': ['combat_info:dict'],
        'ReconnectCombatGameSuccCb': ['map:str', 'stub:int', 'time:int'],
        'CombatGameCancel': ['ret:int', 'map:str']}
    responses.extend(dict(method=name, method_index=rpc_index(name), gate_index=5,
        direction='S->C', parameters_schema=schema, implemented=False, one_way=True,
        target_entity_hex='4d53574c4f47494e30303031',
        classification='CONFIRMED source contract; not fresh bootstrap')
        for name, schema in candidates.items())
    save('combat_response_catalog.json', responses)
    save('message_order.json', orders)
    save('transport_verification.json', transport)
    save('live_state_evidence.json', states)
    save('next_boundary.json', dict(reached='INITCOMBAT=2, pre-hero roster preparation',
        next_server_notification='NotifyStartHeroSelect', notification_opcode=1400,
        gate_index=8, parameters=['hero_select_info'], implemented=False,
        resulting_state='SELECTHERO=3, gui.GotoHeroSelect()',
        first_post_bootstrap_client_notification='NotifyUploadVoiceState', client_gate_index=7,
        client_notification_opcode=1800, client_parameters=['existing human guid', 0, 0],
        client_notification_category='voice infrastructure, not a roster or hero request',
        first_hero_request_observed=False, loading_observed=False, synchronization_observed=False))
    print(json.dumps({run: {'samples': row['sample_count'], 'seconds': row['sample_span_seconds']}
                      for run, row in states.items()}))


if __name__ == '__main__':
    main()
