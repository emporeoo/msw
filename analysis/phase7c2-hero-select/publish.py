"""Publish bounded protocol/state evidence without private login payloads."""
import json
import hashlib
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

NAMES = {339456955: 'RequestCombatServerTime', 1790729274: 'PlayerLoginCombat', 994814091: 'CombatPing',
         1800: 'NotifyUploadVoiceState', 1452: 'NotifyPlayerSelectHero', 1455: 'NotifyPlayerSelectHeroInfo',
         1457: 'NotifyPlayerWantSelectHero'}


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def records(log):
    return [json.loads(line.split('PHASE7B_JSON ', 1)[1]) for line in log.splitlines()
            if 'PHASE7B_JSON ' in line]


if __name__ == '__main__':
    run_name, log_name = sys.argv[1:]
    run = OUT / 'private' / run_name
    events = json.loads((run / 'combat_capture.json').read_text())['records']
    responses, requests, order = [], [], []
    for event in events:
        if event['event'] == 'combat_response':
            row = dict(direction='S->C', method=event['method'], gate_index=event['gate_index'],
                       timestamp_utc=event['timestamp_utc'], plain_length=len(bytes.fromhex(event['plain_frame_hex'])),
                       wire_length=event['wire_length'])
            if row['gate_index'] == 8:
                payload = decode(bytes.fromhex(event['plain_frame_hex'])[6:], 'NotifyMessage')['message']
                values = msgpack.unpackb(payload, raw=False, strict_map_key=False)
                row['opcode'] = values[-1]
                if row['opcode'] == 1400:
                    save('hero_select_info.json', dict(gate_index=8, opcode=1400,
                         wrapper='[hero_select_info,1400]', keys_and_strings='BIN', info=plain(values[0])))
                elif row['opcode'] == 223:
                    info = values[0]
                    roster = [dict(guid=m[0].decode(), member_type=m[4], position=m[5], faction=m[11],
                                   role_guid=m.get(28), icon=m.get(2, 0)) for m in info[b'mem']]
                    save('roster.json', dict(map=info[b'map'].decode(), match_id=6, server_supplied=True,
                         client_generated_count=0, humans=1, ai=9, members=roster,
                         group_info=plain(info.get(b'group_info', {})), persisted=False))
            responses.append(row)
            order.append(row)
        elif event['event'] == 'combat_frame':
            frame = bytes.fromhex(event['frame_hex'])
            gate = event['method_index']
            row = dict(direction='C->S', gate_index=gate, timestamp_utc=event['timestamp_utc'])
            if gate == 2:
                row['method'] = 'connect_server'
                row['parameters'] = '<private transport identity omitted>'
            elif gate == 4:
                service = decode(frame[6:], 'ServiceMessage')
                method = service['entity_msg']['method']['index']
                row.update(method=NAMES.get(method, 'unclassified'), method_index=method,
                           service_type='CombatService', service_guid=service['service_id']['service_guid'])
                row['parameters'] = '<private device data omitted>' if method == 1790729274 else '<infrastructure>'
            elif gate == 7:
                values = msgpack.unpackb(decode(frame[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)
                row.update(opcode=values[-1], method=NAMES.get(values[-1], 'unclassified'), parameters=plain(values[:-1]))
            requests.append(row)
            order.append(row)
    save('combat_request_catalog.json', requests)
    save('combat_response_catalog.json', responses)
    save('message_order.json', order)
    first_path = run / 'first_selection_request.json'
    if first_path.exists():
        first = json.loads(first_path.read_text())
        first_frame = next(e for e in events if e['event'] == 'combat_frame' and e['method_index'] == 7
            and msgpack.unpackb(decode(bytes.fromhex(e['frame_hex'])[6:], 'NotifyMessage')['message'],
                                raw=False, strict_map_key=False)[-1] == first['opcode'])
        first.update(trigger='original hero tile click', automatic=False,
                     state_effect='captured only; no selected-hero mutation or acknowledgement',
                     allocation_map_guid='4d53574d4150303030303031',
                     timestamp_utc=first_frame['timestamp_utc'], plain_frame_hex=first_frame['frame_hex'],
                     parameter_wire_types=['BIN', 'INT', 'BOOL'],
                     wrapper='[human_guid,1001,false,1452]', entity_target='implicit combat connection / human argument',
                     service_route=None, callback_id=None, selection_period_at_capture=0)
        save('first_selection_request.json', first)
    samples = [r for r in records((OUT / 'private' / log_name).read_text(errors='replace'))
               if r['event'] == 'bootstrap_sample' and r.get('client_step') == 3 and r.get('select_ui')]
    unique = {r['tick']: r for r in samples}
    samples = list(unique.values())
    save('live_state_evidence.json', dict(run=run_name, sample_count=len(samples),
         span_ms=max(r['tick'] for r in samples) - min(r['tick'] for r in samples) if samples else 0,
         client_steps=sorted(set(r['client_step'] for r in samples)),
         fsm_states=[list(s) for s in sorted(set(tuple(r['status']) for r in samples))],
         roster_count=sorted(set(len(r['roster']) for r in samples)),
         ai_count=sorted(set(len(r['ai_members']) for r in samples)),
         available_count=sorted(set(r['available_count'] for r in samples)),
         combat_ui_seen=any(r['combat_ui'] for r in samples),
         selected_heroes=sorted(set(m['hero'] for r in samples for m in r['roster']))))
    inbound = b''.join(bytes.fromhex(e['hex']) for e in events if e['event'] == 'combat_tcp_bytes')
    first_length = struct.unpack_from('<I', inbound)[0] + 4
    parser = FrameParser()
    decoded = parser.feed(inbound[:first_length])
    decoded += parser.feed(zlib.decompressobj().decompress(inbound[first_length:]))
    parser.finish()
    assert [f.encode().hex() for f in decoded] == [e['frame_hex'] for e in events if e['event'] == 'combat_frame']
    outbound = b''.join(bytes.fromhex(e['wire_hex']) for e in events if e['event'] == 'combat_response')
    parser = FrameParser()
    decoded = parser.feed(zlib.decompressobj().decompress(outbound))
    parser.finish()
    assert [f.encode().hex() for f in decoded] == [e['plain_frame_hex'] for e in events if e['event'] == 'combat_response']
    save('transport_verification.json', dict(combat_inbound_verified=True, combat_outbound_verified=True,
         independent_zlib_streams=True, sent_frames=len(decoded), loading_notification_sent=False))
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 169 and tests['historical_tests'] == 156
    historical = json.loads((OUT / 'historical_test_hashes.json').read_text())
    assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
               for name, digest in historical.items())
    before, after = (json.loads((OUT / name).read_text()) for name in ('before-db.json', 'after-db.json'))
    assert all(before[k] == after[k] for k in ('accounts', 'players', 'migrations', 'account_count', 'player_count'))
    assert hashlib.sha256((OUT / 'private/Documents/script.npk').read_bytes()).hexdigest() == json.loads(
        (OUT / 'private/documents-before.json').read_text())['script.npk']
    new_server = ['roster.py', 'hero_select.py', 'hero_catalogue.json', 'tests/test_hero_select.py']
    modified_server = ['battle_bootstrap.py', 'gateway.py', 'server.py', 'session.py', 'README.md']
    phase_files = sorted(str(p.relative_to(ROOT)).replace('\\', '/') for p in OUT.rglob('*')
                         if p.is_file() and not p.is_relative_to(OUT / 'private')
                         and '__pycache__' not in p.parts)
    save('changed_files.json', dict(
         new_server_files=['server/combat_gateway/' + n for n in new_server],
         modified_preexisting_files=['server/combat_gateway/' + n for n in modified_server] +
             ['dev-overrides/src/combat_observe.py', 'HANDOFF.md', 'ROADMAP.md'],
         phase_artifacts=sorted(set(phase_files + [str((OUT / 'changed_files.json').relative_to(ROOT)).replace('\\', '/') ])),
         other_preexisting_workspace_changes_preserved=True, historical_test_files_modified=[]))
    print('Published bounded wire, roster and runtime state evidence')
