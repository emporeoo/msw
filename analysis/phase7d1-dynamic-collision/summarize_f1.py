"""Check current-position layer fanout and publish bounded two-client evidence."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sys

import msgpack

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode


def packet(event):
    return msgpack.unpackb(decode(bytes.fromhex(event['plain_frame_hex'])[6:],
        'NotifyMessage')['message'], raw=False, strict_map_key=False)


def stamp(row):
    return datetime.fromisoformat(row['timestamp_utc']).timestamp() * 1000


def summarize():
    run = OUT / 'private/f1-pair-02'
    results, tile_lists = [], []
    events = [[json.loads(line) for line in (run / ('client%d' % i) / 'events.jsonl').read_text().splitlines()]
              for i in (0, 1)]
    for index, rows in enumerate(events):
        folder = run / ('client%d' % index)
        state = json.loads((folder / 'gameplay.json').read_text())
        movement = state['movement']
        text = (OUT / ('client%d' % index) / 'private/f1-final-runtime.txt').read_text(errors='replace')
        observed = [json.loads(line.split('PHASE7B_JSON ', 1)[1]) for line in text.splitlines()
                    if 'PHASE7B_JSON ' in line]
        sends = [row for row in rows if row['event'] == 'combat_response']
        tiles = [packet(row) for row in sends if row['method'] == 'NotifySetParentTile']
        tile_lists.append(tiles)
        counts = Counter((int(value[0].data), value[1]) for value in tiles)
        assert counts == Counter({(guid, layer): 1 for guid in range(11, 21) for layer in (3, 0)})
        enter = next(row for row in sends if row['method'] == 'NotifyStartGameGo')
        inputs = [row for row in rows if row['event'] == 'gameplay_request'
                  and row.get('request', {}).get('opcode') == 489 and row['request'].get('applied')]
        first_input_ms = stamp(inputs[0]) - stamp(enter) if inputs else None
        samples = [row for row in observed if row['event'] == 'gameplay_sample']
        own = samples[-1]
        residual = math.hypot(own['x'] - movement['x'], own['z'] - movement['z'])
        entered = Counter(row['opcode'] for row in observed if row['event'] == 'bootstrap_notify_enter')
        completed = Counter(row['opcode'] for row in observed if row['event'] == 'bootstrap_notify_completed')
        assert entered == completed
        assert 'Traceback (most recent call last)' not in text
        assert not any(row['event'] == 'combat_protocol_or_transport_error' for row in rows)
        assert all({unit['guid'] for unit in row['human_units']} == {11, 12} for row in samples)
        assert movement['input_count'] > 0
        results.append(dict(client=index, owned_unit=movement['unit_guid'],
            layer_packets=len(tiles), unique_unit_layer_pairs=len(counts),
            own_layer_arguments=[value[1:4] for value in tiles if int(value[0].data) == movement['unit_guid']],
            first_applied_input_after_228_ms=first_input_ms,
            inputs=movement['input_count'], total_tick=state['total_tick'],
            dropped_frames=state['dropped_frames'], server_final=[movement['x'], movement['z']],
            client_final=[own['x'], own['z']], final_reconciliation_error=residual,
            snapshots_by_unit=dict(Counter(packet(row)[0][0][0] for row in sends
                                           if row['method'] == 'NotifyPosToAllList')),
            both_human_models_observed=all(all(unit['model'] for unit in row['human_units']) for row in samples),
            receiver_tracebacks=0, all_receivers_completed=True,
            event_sha256=hashlib.sha256((folder / 'events.jsonl').read_bytes()).hexdigest()))
    for guid in (11, 12):
        own = [value[1:] for value in tile_lists[guid - 11] if int(value[0].data) == guid]
        peer = [value[1:] for value in tile_lists[12 - guid] if int(value[0].data) == guid]
        assert own == peer, 'peer did not receive the authoritative owner layer packet'
    disconnect = next(row for row in events[1] if row['event'] == 'combat_disconnected')
    after = [row for row in events[0] if stamp(row) > stamp(disconnect)]
    after_methods = Counter(row['method'] for row in after if row['event'] == 'combat_response')
    assert all(after_methods[name] for name in ('NotifyPosToAllList', 'NotifyTickTimeSync', 'NotifyPong'))
    result = dict(status='PASSED', attempt='f1-pair-02', live_attempt_count=2,
        setup_only_rejected_attempts=['f1-pair-01: primary privacy overlay covered Accept'],
        real_clients=2, authoritative_human_tile_fanout_identical=True,
        duplicate_ai_layer_packets=0, clients=results, peer_disconnect_isolated=True,
        survivor_responses_after_disconnect=dict(after_methods),
        early_movement_disabled=False, transport='bounded healthy compressed TCP')
    (OUT / 'f1_live_validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    summarize()
