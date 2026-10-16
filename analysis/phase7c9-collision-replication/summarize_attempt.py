"""Publish numerical movement evidence while keeping wire captures private."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

import msgpack

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.mapper import MapperAssets
from server.dev_gateway.protocol import decode


def packet(event):
    raw = bytes.fromhex(event['plain_frame_hex'])
    return msgpack.unpackb(decode(raw[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)


def summarize(name, capture):
    run = OUT / 'private' / name
    path = run / 'events.jsonl'
    events = [json.loads(line) for line in path.read_text().splitlines() if line.endswith('}')]
    responses = [r for r in events if r['event'] == 'combat_response']
    positions = [(r, packet(r)[0][0]) for r in responses if r['method'] == 'NotifyPosToAllList']
    state = json.loads((run / 'gameplay.json').read_text())
    runtime_path = OUT / 'private' / (capture + '-runtime.txt')
    text = runtime_path.read_text(errors='replace')
    rows = []
    for line in text.splitlines():
        if 'PHASE7B_JSON ' in line:
            try:
                rows.append(json.loads(line.split('PHASE7B_JSON ', 1)[1]))
            except ValueError:
                pass
    disconnects = [r for r in events if r['event'] == 'combat_disconnected']
    until = (datetime.fromisoformat(disconnects[0]['timestamp_utc']).timestamp() * 1000
             if disconnects else float('inf'))
    samples = [r for r in rows if r['event'] == 'gameplay_sample' and r['tick'] < until]
    entered = Counter(r['opcode'] for r in rows if r['event'] == 'bootstrap_notify_enter')
    completed = Counter(r['opcode'] for r in rows if r['event'] == 'bootstrap_notify_completed')
    deltas = [b[1][3] - a[1][3] for a, b in zip(positions, positions[1:])]
    motion = []
    current = None
    held_stop = longest_stop = 0
    for event, row in positions:
        key = row[1] is not None
        if current is None or current['moving'] != key:
            current = dict(moving=key, first=list(row[2][:2]), last=list(row[2][:2]),
                           start_wall_ms=row[3], end_wall_ms=row[3], snapshots=0)
            motion.append(current)
        if key and current['last'] == row[2][:2]:
            held_stop += 1
            longest_stop = max(longest_stop, held_stop)
        else:
            held_stop = 0
        current.update(last=list(row[2][:2]), end_wall_ms=row[3], snapshots=current['snapshots'] + 1)
    grid = MapperAssets(OUT / 'private/maps').grid(1, 0)
    progress = [r for r in events if r['event'] == 'gameplay_frame_progress'
                and r.get('movement', {}).get('layer') == 0]
    last = samples[-1] if samples else None
    movement = state['movement']
    age = [r['tick'] - r['last_back_pong'] for r in samples if r.get('last_back_pong')]
    result = dict(name=name, transport='ordered compressed TCP', real_humans=1,
        capture_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        runtime_sha256=hashlib.sha256(runtime_path.read_bytes()).hexdigest(),
        enabled_collision=movement['collision_implemented'], total_tick=state['total_tick'],
        dropped_frames=state.get('dropped_frames',0), dropped_ms=state.get('dropped_ms',0),
        snapshots=len(positions), movement_inputs=movement['input_count'],
        sent=Counter(r['method'] for r in responses), motion_segments=motion,
        monotonic_snapshot_timestamps=all(d > 0 for d in deltas),
        timestamp_steps_ms=sorted(set(deltas)), longest_held_stationary_snapshots=longest_stop,
        root_progress_points=len(progress),
        all_root_progress_points_walkable=all(grid.clear(r['movement']['x'], r['movement']['z']) for r in progress),
        server_final=[movement['x'], movement['z']],
        client_final=[last['x'], last['z']] if last else None,
        final_reconciliation_error=math.hypot(last['x']-movement['x'], last['z']-movement['z']) if last else None,
        stopped=movement['direction'] is None, gameplay_samples=len(samples),
        client_speeds=sorted(set(r['speed'] for r in samples)),
        runtime_tracebacks=text.count('Traceback (most recent call last)'),
        all_entered_receivers_completed=entered == completed,
        pong_age_ms=dict(median=statistics.median(age), maximum=max(age),
            p95=sorted(age)[int((len(age)-1)*.95)]) if age else None,
        errors=[{k:r[k] for k in ('event','reason','error') if k in r} for r in events
                if r['event'] in ('combat_disconnected','combat_protocol_or_transport_error')],
        other_client_visibility='UNTESTED', persisted=False)
    (OUT / (name + '.json')).write_text(json.dumps(result, indent=2) + '\n')
    (run / 'positions.json').write_text(json.dumps([v for _,v in positions]) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    summarize(*sys.argv[1:])
