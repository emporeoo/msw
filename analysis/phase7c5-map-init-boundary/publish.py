"""Verify private wire/runtime evidence and publish only bounded nonsecret facts."""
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

spec = importlib.util.spec_from_file_location('prior_publish', OUT.parent / 'phase7c3-hero-confirm/publish.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def plain(value):
    if isinstance(value, bytes):
        return value.decode()
    if isinstance(value, msgpack.ExtType):
        return dict(extension=value.code, guid=value.data.decode())
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {plain(k): plain(v) for k, v in value.items()}
    return value


def notification(frame_hex):
    return msgpack.unpackb(decode(bytes.fromhex(frame_hex)[6:], 'NotifyMessage')['message'],
                           raw=False, strict_map_key=False)


def verify(run):
    folder = OUT / 'private' / run
    events = json.loads((folder / 'combat_capture.json').read_text())['records']
    transport = prior.verify_streams(events)
    hall = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    responses = [e for e in hall if 'plain_frame_hex' in e and 'hex' in e]
    parser = FrameParser()
    frames = parser.feed(zlib.decompressobj().decompress(b''.join(bytes.fromhex(e['hex']) for e in responses)))
    parser.finish()
    assert [f.encode().hex() for f in frames] == [e['plain_frame_hex'] for e in responses]
    started = next(e['timestamp_utc'] for e in events if e['event'] == 'loading_started')
    ended = next(e['timestamp_utc'] for e in events if e['event'] == 'combat_disconnected'
                 and e['timestamp_utc'] >= started)
    pongs = [e['timestamp_utc'] for e in hall if e['event'] == 'hall_response'
             and e['request_name'] == 'HallPing' and started <= e['timestamp_utc'] <= ended]
    assert pongs
    transport.update(hall_outbound_verified=True, independent_zlib_streams=True,
                     hall_pongs_during_loading=pongs)
    order, sent = [], []
    for event in events:
        if event['event'] == 'combat_response' and event['gate_index'] == 8:
            values = notification(event['plain_frame_hex'])
            row = dict(direction='S->C', gate_index=8, method=event['method'], opcode=values[-1],
                       parameters=plain(values[:-1]), timestamp_utc=event['timestamp_utc'])
            sent.append(values[-1])
            order.append(row)
        elif event['event'] == 'combat_frame' and event['method_index'] == 7:
            values = notification(event['frame_hex'])
            order.append(dict(direction='C->S', gate_index=7, opcode=values[-1],
                              parameters=plain(values[:-1]), timestamp_utc=event['timestamp_utc']))
    assert not set(sent) & {222, 228, 235, 409}
    progress = [r for r in order if r['direction'] == 'C->S' and r['opcode'] == 486]
    updates = [r for r in order if r['direction'] == 'S->C' and r['opcode'] == 227]
    completions = [r for r in order if r['direction'] == 'C->S' and r['opcode'] == 487]
    assert len(completions) == 1 and len(progress) == len(updates)
    assert [r['parameters'] for r in progress] == [r['parameters'] for r in updates]
    assert progress[-1]['parameters'][1] == 100
    assert progress[-1]['timestamp_utc'] <= completions[0]['timestamp_utc']
    assert all(r['timestamp_utc'] <= completions[0]['timestamp_utc'] for r in updates)
    log = (folder / 'boundary-runtime.txt').read_text(errors='replace')
    assert 'Traceback' not in log
    rows = prior.runtime_records(log, 'PHASE7B_JSON ')
    gates = sorted({r['tick']: r for r in prior.runtime_records(log, 'PHASE7A_JSON ')
                    if r['event'] == 'match_sample'}.values(), key=lambda r: r['tick'])
    ticks = [r['tick'] for r in gates]

    def connected(row):
        index = bisect_right(ticks, row['tick']) - 1
        return index >= 0 and row['tick'] - ticks[index] <= 1100 and all(
            (gates[index].get(k) or {}).get('status') == 5 for k in ('hall_gate', 'combat_gate'))

    samples = list({r['tick']: r for r in rows if r['event'] == 'bootstrap_sample' and connected(r)}.values())
    waiting = [r for r in samples if r['client_step'] == 5 and r['game_status'] == 3]
    assert waiting
    received = [r for r in rows if r['event'] == 'bootstrap_notify_enter' and r['opcode'] == 227]
    completed = [r for r in rows if r['event'] == 'bootstrap_notify_completed' and r.get('opcode') == 227]
    assert len(received) == len(completed) == len(updates)
    human100 = [r for r in waiting if any(m['type'] == 1 and m['load_progress'] == 100 for m in r['roster'])]
    assert human100
    ui_updates = [r for r in rows if r['event'] == 'loading_ui_updated'
                  and r['player_guid'] == '4d53574c4f47494e30303031']
    assert any(r['progress'] == 100 for r in ui_updates)
    state = json.loads((folder / 'loading.json').read_text())
    expected = 100 if run.startswith('complete') else 99
    assert state['progress']['4d53574c4f47494e30303031'] == expected
    boundary = json.loads((folder / 'map_init_boundary.json').read_text())
    assert boundary['all_required_loaded'] == (expected == 100)
    selection = next(e for e in events if e['event'] == 'selection_completed')
    prepare_ms = (datetime.fromisoformat(started) - datetime.fromisoformat(selection['timestamp_utc'])).total_seconds() * 1000
    assert prepare_ms >= 20000
    return dict(transport=transport, order=order, evidence=dict(
        percentages=[r['parameters'][1] for r in progress], broadcasts=len(updates),
        progress_receiver_entered=len(received), progress_receiver_completed=len(completed),
        observed99=any(r['parameters'][1] == 99 for r in progress), genuine487=completions[0],
        completion_applied=expected == 100, server_human_progress=expected,
        server_ai_progress=sorted(v for k, v in state['progress'].items() if k.startswith('ai_fill_')),
        all_required_loaded=boundary['all_required_loaded'], created_players=state['created_players'],
        healthy_waiting_samples=len(waiting), healthy_human100_samples=len(human100),
        first_waiting_tick=waiting[0]['tick'], last_waiting_tick=waiting[-1]['tick'],
        client_step=5, client_game_status=3, runtime_tracebacks=0, full_prepare_ms=prepare_ms,
        map_init_sent=False, gameplay_start_sent=False, tick_sync_sent=False, actor_creation_sent=False))


if __name__ == '__main__':
    runs = {name: verify(name) for name in ('progress-05', 'complete-07')}
    save('transport_verification.json', {k: v['transport'] for k, v in runs.items()})
    save('message_order.json', {k: v['order'] for k, v in runs.items()})
    save('live_state_evidence.json', {k: v['evidence'] for k, v in runs.items()})
    for name in ('loading_progress_contract.json', 'loading_complete_contract.json'):
        value = json.loads((OUT / name).read_text())
        value['classification'] = 'CONFIRMED active source and live progress-05/complete-07'
        save(name, value)
    save('loading_progress_sequence.json', {k: v['evidence']['percentages'] for k, v in runs.items()})
    print('Both loading runs verified: independent streams, exact227, genuine487, healthy WAITING5, no235/222/409/228')
