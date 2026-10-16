"""Print only nonsecret live protocol/state summaries from private evidence."""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import msgpack

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode

OUT = Path(__file__).resolve().parent
run = OUT / 'private' / sys.argv[1]
for attempt in range(10):
    try:
        events = json.loads((run / 'combat_capture.json').read_text())['records']
        break
    except json.JSONDecodeError:
        time.sleep(.1)
sent = [e for e in events if e['event'] == 'combat_response']
received = []
for event in events:
    if event['event'] != 'combat_frame' or event['method_index'] != 7:
        continue
    frame = bytes.fromhex(event['frame_hex'])
    values = msgpack.unpackb(decode(frame[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)
    received.append(values)
print(json.dumps(dict(events=len(events), sent=Counter(e['method'] for e in sent),
    received_opcodes=Counter(v[-1] for v in received),
    last_events=[e['event'] for e in events[-5:]],
    stopped=(run / 'run.json').exists())))
runtime = OUT / 'private' / (sys.argv[2] + '-runtime.txt') if len(sys.argv) > 2 else None
if runtime and runtime.exists():
    rows = []
    for line in runtime.read_text(errors='replace').splitlines():
        if 'PHASE7B_JSON ' in line:
            try:
                rows.append(json.loads(line.split('PHASE7B_JSON ', 1)[1]))
            except ValueError:
                pass
    samples = [r for r in rows if r['event'] == 'bootstrap_sample']
    print(json.dumps(dict(receiver_enter=Counter(r['opcode'] for r in rows if r['event']=='bootstrap_notify_enter'),
        receiver_completed=Counter(r['opcode'] for r in rows if r['event']=='bootstrap_notify_completed'),
        states=[{k:r.get(k) for k in ('tick','client_step','game_status','visual_tick','combat_ui','visual_sync')}
                for r in samples[-4:]],
        tracebacks=runtime.read_text(errors='replace').count('Traceback (most recent call last)'))))
    print(json.dumps(dict(gameplay_samples=[r for r in rows if r['event'] == 'gameplay_sample'][-4:])))
