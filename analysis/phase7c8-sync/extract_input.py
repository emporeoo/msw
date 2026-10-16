"""Publish only gameplay-input packets, excluding private session/device traffic."""
import json
from pathlib import Path
import sys

import msgpack

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode

OUT = Path(__file__).resolve().parent
events = json.loads((OUT / 'private' / sys.argv[1] / 'combat_capture.json').read_text())['records']
records = []
for event in events:
    if event['event'] != 'combat_frame' or event['method_index'] != 7:
        continue
    frame = bytes.fromhex(event['frame_hex'])
    values = msgpack.unpackb(decode(frame[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)
    if values[-1] != 489:
        continue
    records.append(dict(timestamp_utc=event['timestamp_utc'], values=values, plain_frame_hex=frame.hex()))


def clean(value):
    if isinstance(value, msgpack.ExtType):
        return dict(extension=value.code, data_ascii=value.data.decode('ascii'))
    if isinstance(value, bytes):
        return value.decode('ascii')
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, dict):
        return {k:clean(v) for k,v in value.items()}
    return value


record = dict(attempt=sys.argv[1], direction='C->S', gate=7, opcode=489,
              method='NotifySetInputAction', packets=clean(records), genuine_original_ui_input=True,
              fabricated=False)
(OUT / 'first_gameplay_input.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(dict(count=len(records), first=clean(records[:2]), last=clean(records[-2:]))))
