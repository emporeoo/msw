"""Derive redacted protocol catalogs and transport checks from private evidence."""
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import msgpack
from server.dev_gateway.protocol import decode
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.transport import CompressedStream


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def runtime(name):
    log = (OUT / 'private' / (name + '-runtime.txt')).read_text(errors='replace')
    records = {}
    for marker in ('PHASE7A_JSON ', 'PHASE7B_JSON '):
        records[marker] = [json.loads(line.split(marker, 1)[1]) for line in log.splitlines() if marker in line]
    return records


def wire_type(value):
    return ('BIN' if isinstance(value, bytes) else 'STR' if isinstance(value, str) else
            'NIL' if value is None else 'BOOL' if type(value) is bool else
            'INT' if type(value) is int else 'MAP' if isinstance(value, dict) else
            'ARRAY' if isinstance(value, list) else type(value).__name__)


if __name__ == '__main__':
    requests, responses, checks = [], [], []
    for run in ('connect-01', 'session-02'):
        folder = OUT / 'private' / run
        if not (folder / 'combat_capture.json').exists():
            continue
        events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
        combat = [e for e in events if e['event'].startswith('combat') or e['event'] == 'player_login_combat_captured']
        first = next(e for e in combat if e['event'] == 'combat_frame')
        request = decode(bytes.fromhex(first['frame_hex'])[6:], 'ConnectServerRequest')
        (folder / 'first_combat_frame.json').write_text(json.dumps(dict(decoded={
            k: {'hex': v.hex()} if isinstance(v, bytes) else v for k, v in request.items()})))
        requests.append(dict(run=run, order=1, direction='C->S', gate_index=2, method='connect_server',
            timestamp_utc=first['timestamp_utc'], frame_length=len(bytes.fromhex(first['frame_hex'])),
            compressed=False, parameters=dict(type=request['type'], deviceid='<fresh transport id redacted>',
                entityid_hex=request['entityid'].hex(), authmsg='<device UDID redacted>',
                authmsg_length=len(request['authmsg']), dstn=request['dstn'].decode('ascii'))))
        output_stream = CompressedStream()
        for event in combat:
            if event['event'] != 'combat_response':
                continue
            wire = bytes.fromhex(event['wire_hex'])
            plain = output_stream.decode(wire)
            assert plain.hex() == event['plain_frame_hex']
            response = dict(run=run, direction='S->C', method=event['method'],
                timestamp_utc=event['timestamp_utc'], gate_index=event['gate_index'], compressed=True,
                wire_length=event['wire_length'], stream='independent persistent combat zlib')
            if event['method'] == 'connect_reply':
                response.update(parameters={'type': 1}, plain_frame_hex=plain.hex(), wire_hex=wire.hex())
            else:
                entity = decode(plain[6:], 'EntityMessage')
                parameters = msgpack.unpackb(entity['parameters'], raw=False)
                response.update(method_index=entity['method']['index'], target_entity_hex=entity['id'].hex(),
                    parameters=dict(map=parameters['map'].decode('ascii'), stub=parameters['stub'],
                                    code='<session label redacted>', time=parameters['time']),
                    code_type='msgpack BIN -> Python 2 str', map_type='msgpack BIN -> Python 2 str')
            responses.append(response)
        login_path = folder / 'player_login_combat_private.json'
        if login_path.exists():
            value = json.loads(login_path.read_text())
            public = copy.deepcopy(value)
            login_event = next(e for e in combat if e['event'] == 'combat_frame' and e['method_index'] == 4
                and decode(bytes.fromhex(e['frame_hex'])[6:], 'ServiceMessage')['entity_msg']['method']['index'] == 1790729274)
            login_entity = decode(bytes.fromhex(login_event['frame_hex'])[6:], 'ServiceMessage')['entity_msg']
            raw_parameters = msgpack.unpackb(login_entity['parameters'], raw=False, strict_map_key=False)
            raw_data = raw_parameters[b'data']
            public.update(timestamp_utc=login_event['timestamp_utc'],
                plain_frame_length=len(bytes.fromhex(login_event['frame_hex'])),
                parameter_key_wire_type=wire_type(next(iter(raw_parameters))),
                data_wire_types={k.decode('ascii'): wire_type(v) for k, v in raw_data.items()},
                device_wire_types={k.decode('ascii'): wire_type(v) for k, v in raw_data[b'd_i'].items()},
                reliable_explicit_on_wire='reliable' in login_entity)
            device = public['parameters']['data']['d_i']
            public['device_field_types'] = {k: type(v).__name__ for k, v in device.items()}
            public['parameters']['data']['d_i'] = {k: '<redacted device value>' for k in device}
            public.update(run=run, direction='C->S', reliable=True,
                verification_code_in_initial_login=False, response_sent=False,
                private_device_values_redacted=True)
            save('player_login_combat.json', public)
            requests.append(dict(public, order=3))
        frames = [e for e in combat if e['event'] == 'combat_frame'][1:]
        service_names = {339456955: 'RequestCombatServerTime', 994814091: 'CombatPing'}
        for event in frames:
            service = decode(bytes.fromhex(event['frame_hex'])[6:], 'ServiceMessage')
            entity = service['entity_msg']
            index = entity['method']['index']
            if index not in service_names:
                continue
            requests.append(dict(run=run, order=2 if index == 339456955 else 4,
                direction='C->S', method=service_names[index], method_index=index,
                gate_index=4, target_entity_hex=entity['id'].hex(),
                service_type=service['service_id']['service_type'].decode('ascii'),
                service_subid=service['service_id']['service_guid'],
                parameters={} if index == 339456955 else {'time': 'client epoch milliseconds'},
                parameters_omitted='parameters' not in entity, response_sent=False,
                timestamp_utc=event['timestamp_utc'], after_login_boundary=index == 994814091))
        input_stream, parser = CompressedStream(), FrameParser()
        chunks = [e for e in combat if e['event'] == 'combat_tcp_bytes'][1:]
        reconstructed = []
        for chunk in chunks:
            reconstructed.extend(parser.feed(input_stream.decode(bytes.fromhex(chunk['hex']))))
        assert [f.encode().hex() for f in reconstructed] == [e['frame_hex'] for e in frames]
        records = runtime(run + '-final')
        samples = [r for r in records['PHASE7A_JSON '] if r['event'] == 'match_sample']
        reply = [r for r in records['PHASE7B_JSON '] if r['event'] == 'connect_reply_completed' and r['is_combat']]
        checks.append(dict(run=run, first_reply_compressed_and_persistent_output_verified=True,
            persistent_combat_input_verified=bool(reconstructed), combat_input_frames=len(reconstructed),
            runtime_combat_replies=reply,
            both_connected_samples=sum(bool(r.get('hall_gate') and r['hall_gate']['status'] == 5 and
                r.get('combat_gate') and r['combat_gate']['status'] == 5) for r in samples),
            client_states=sorted({str(r.get('status')) for r in samples}),
            hall_responses_after_combat_reply=[dict(request=e['request_name'], timestamp_utc=e['timestamp_utc'])
                for e in events if e['event']=='hall_response' and e['elapsed_ms'] > first['elapsed_ms']]))
        hall_output, hall_input = CompressedStream(), CompressedStream()
        output_frames = input_chunks = 0
        for event in events:
            if event['event'] == 'tcp_bytes' and event['after_reply']:
                hall_input.decode(bytes.fromhex(event['hex']))
                input_chunks += 1
            if event['event'] in ('connect_reply_sent', 'create_entity_sent', 'become_player_sent',
                                  'player_create_sent', 'player_promotion_sent', 'hall_response', 'match_response'):
                assert hall_output.decode(bytes.fromhex(event['hex'])).hex() == event['plain_frame_hex']
                output_frames += 1
        checks[-1].update(independent_hall_output_verified=True, hall_output_frames=output_frames,
                          independent_hall_input_verified=True, hall_compressed_input_chunks=input_chunks)
    requests.sort(key=lambda row: (row['run'], row['order']))
    save('combat_request_catalog.json', requests)
    save('combat_response_catalog.json', responses)
    save('transport_verification.json', checks)
    print('Published redacted catalogs:', len(requests), 'requests,', len(responses), 'responses')
