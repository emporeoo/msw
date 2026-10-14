"""Validate and publish the exact two-frame continuous compressed stream."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.bootstrap import ACCOUNT_ENTITY_ID, account_create_frame, validate_account_create
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.transport import CompressedStream

OUT = Path(__file__).resolve().parent
reply = bytes.fromhex('0400000002001001')
frame = account_create_frame()
sender, receiver = CompressedStream(), CompressedStream()
first, second = sender.encode(reply), sender.encode(frame.encode())
assert receiver.decode(first) == reply
assert receiver.decode(second) == frame.encode()
assert FrameParser().feed(frame.encode()) == [frame]
validate_account_create(frame.payload)
assert not receiver.input.eof
record = {'traffic_origin': 'synthetic-test', 'method_index': 3, 'class': 'AccountAvatar',
          'class_index': 1222445948, 'entity_id_hex': ACCOUNT_ENTITY_ID.hex(),
          'entity_id_encoding': '12 raw ObjectId bytes', 'init_dict': {}, 'msgpack_hex': '80',
          'protobuf_hex': frame.payload.hex(), 'plain_frame_hex': frame.encode().hex(),
          'plain_frame_length': len(frame.encode()), 'body_length': len(frame.payload) + 2,
          'preceding_connect_reply_wire_hex': first.hex(), 'compressed_hex': second.hex(),
          'compressed_length': len(second), 'same_compressor': True, 'exact_decompression': True,
          'stream_terminated': receiver.input.eof}
(OUT / 'synthetic_create_entity.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
