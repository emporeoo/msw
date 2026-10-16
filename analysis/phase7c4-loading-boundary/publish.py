"""Verify private captures and publish bounded protocol/runtime evidence."""
from bisect import bisect_right
from datetime import datetime
import hashlib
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

spec = importlib.util.spec_from_file_location('prior_publish', OUT.parent / 'phase7c3-hero-confirm/publish.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def plain(value):
    if isinstance(value, msgpack.ExtType):
        return dict(extension=value.code, guid=value.data.decode())
    if isinstance(value, bytes):
        return value.decode()
    if isinstance(value, dict):
        return {plain(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


def records(log, marker):
    return prior.runtime_records(log, marker)


if __name__ == '__main__':
    transport, evidence = {}, {}
    for run, logname in [('lock-01', 'lock01-confirmed'), ('loading-02', 'loading02-boundary')]:
        folder = OUT / 'private' / run
        events = json.loads((folder / 'combat_capture.json').read_text())['records']
        transport[run] = prior.verify_streams(events)
        hall = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
        responses = [e for e in hall if 'plain_frame_hex' in e and 'hex' in e]
        parser = FrameParser()
        frames = parser.feed(zlib.decompressobj().decompress(b''.join(bytes.fromhex(e['hex']) for e in responses)))
        parser.finish()
        assert [f.encode().hex() for f in frames] == [e['plain_frame_hex'] for e in responses]
        begin = next(e['timestamp_utc'] for e in events if e['event'] == 'selection_period_activated')
        end = next(e['timestamp_utc'] for e in events if e['event'] == 'combat_disconnected')
        pongs = [e['timestamp_utc'] for e in hall if e['event'] == 'hall_response'
                 and e['request_name'] == 'HallPing' and begin <= e['timestamp_utc'] <= end]
        assert pongs
        transport[run].update(hall_outbound_verified=True, hall_response_frames=len(frames),
                              independent_zlib_streams=True, hall_pongs_during_selection=pongs)
        log = (OUT / 'private' / (logname + '-runtime.txt')).read_text(errors='replace')
        rows = records(log, 'PHASE7B_JSON ')
        gates = sorted({r['tick']: r for r in records(log, 'PHASE7A_JSON ')
                        if r['event'] == 'match_sample'}.values(), key=lambda r: r['tick'])
        ticks = [r['tick'] for r in gates]

        def connected(row):
            index = bisect_right(ticks, row['tick']) - 1
            return index >= 0 and row['tick'] - ticks[index] <= 1100 and all(
                (gates[index].get(k) or {}).get('status') == 5 for k in ('hall_gate', 'combat_gate'))

        samples = list({r['tick']: r for r in rows if r['event'] == 'bootstrap_sample' and connected(r)}.values())
        locked = [r for r in samples if r.get('roster') and any(
            m['type'] == 1 and m['hero'] == 1001 and m['status'] == 2 for m in r['roster'])]
        assert locked and all(len(r['roster']) == 10 for r in locked)
        loading = [r for r in samples if r['client_step'] == 4 and r['game_status'] == 3]
        assert 'Traceback' not in log
        evidence[run] = dict(healthy_authoritative_locked_samples=len(locked),
            first_locked_sample=locked[0], last_locked_sample=locked[-1], tracebacks=0,
            healthy_loading_samples=len(loading), only_connected_samples=True,
            first_loading_sample=loading[0] if loading else None,
            loading_steps=list({r.get('step') for r in rows if r['event'] == 'loading_sample'}),
            visible_evidence='private/' + logname + '-screen.png')
        if run == 'lock-01':
            assert not loading
            continue
        assert loading
        order = []
        for event in events:
            if event['event'] not in ('combat_response', 'combat_frame'):
                continue
            response = event['event'] == 'combat_response'
            gate = event['gate_index'] if response else event['method_index']
            row = dict(direction='S->C' if response else 'C->S', gate_index=gate,
                       timestamp_utc=event['timestamp_utc'])
            if response:
                row['method'] = event['method']
            if gate in (7, 8):
                frame_hex = event['plain_frame_hex'] if response else event['frame_hex']
                values = prior.notification(frame_hex)
                row.update(opcode=values[-1], parameters=plain(values[:-1]))
                if not response:
                    row['method'] = {1452: 'NotifyPlayerSelectHero', 1453: 'NotifyPlayerConfirmSelectHero',
                        1455: 'NotifyPlayerSelectHeroInfo', 1800: 'NotifyUploadVoiceState',
                        486: 'NotifyPlayerLoadingPercent', 487: 'NotifyPlayerFinishLoading',
                        574: 'NotifyServerShoppingStatus'}.get(values[-1], 'unclassified')
            elif not response:
                row['parameters'] = '<private device/session/service data omitted>'
                if gate == 4:
                    row['method_index'] = decode(bytes.fromhex(event['frame_hex'])[6:], 'ServiceMessage')['entity_msg']['method']['index']
            order.append(row)
        save('message_order.json', order)
        outgoing = [r for r in order if r['direction'] == 'S->C' and r['gate_index'] == 8]
        assert len([r for r in outgoing if r['opcode'] == 1405]) == 10
        assert len([r for r in outgoing if r['opcode'] == 1406]) == 10
        assert not any(r['opcode'] in (409, 228) for r in outgoing)
        assert [r['opcode'] for r in outgoing][-3:] == [1402, 225, 1402]
        prepare = next(r for r in outgoing if r['opcode'] == 1402 and r['parameters'][0] == 4)
        start = next(r for r in outgoing if r['opcode'] == 225)
        duration = (datetime.fromisoformat(start['timestamp_utc']) - datetime.fromisoformat(prepare['timestamp_utc'])).total_seconds()
        assert duration >= 20
        first = next(r for r in order if r.get('opcode') in (486, 487))
        assert first['opcode'] == 486
        assert not any(r['direction'] == 'S->C' and r['timestamp_utc'] > first['timestamp_utc'] for r in order)
        request = json.loads((folder / 'first_loading_request.json').read_text())
        request.update(timestamp_utc=first['timestamp_utc'], wire_parameters=first['parameters'],
            wire_types=['BIN', 'INT 0', 'INT 486'], expected_response='one-way NotifyLoadingPercent227 broadcast, not implemented',
            exact_stop='before replying to486, before409/228/entities/synchronization')
        save('first_loading_request.json', request)
        state = json.loads((folder / 'hero_selection.json').read_text())
        assert state['select_period'] == 5 and all(m['status'] == 2 and m['hero'] for m in state['members'])
        save('final_selection_state.json', state)
        save('ai_picks.json', [m for m in state['members'] if m['type'] == 2])
        evidence[run].update(final_prepare_seconds=duration, first_loading_request_unanswered=True,
                             no_409_or_228=True, first_request_to225_ms=(datetime.fromisoformat(first['timestamp_utc']) - datetime.fromisoformat(start['timestamp_utc'])).total_seconds() * 1000)
        contract = json.loads((OUT / 'loading_contract.json').read_text())
        contract['classification'] = 'CONFIRMED source and loading-02 live'
        contract['plain_frame_hex'] = next(e['plain_frame_hex'] for e in events if e['event'] == 'combat_response' and e['method'] == 'NotifyStartLoading')
        save('loading_contract.json', contract)
    save('transport_verification.json', transport)
    save('live_state_evidence.json', evidence)
    historical = json.loads((OUT / 'historical_test_hashes.json').read_text())
    assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest for name, digest in historical.items())
    before, after = (json.loads((OUT / (n + '-db.json')).read_text()) for n in ('before', 'after'))
    assert all(before[k] == after[k] for k in ('accounts', 'players', 'migrations', 'account_count', 'player_count'))
    print('Verified authoritative lock, loading, first486, independent streams and database integrity')
