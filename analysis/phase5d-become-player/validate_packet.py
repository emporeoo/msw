"""Build and inflate all three frames without loading recovered modules."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.bootstrap import ACCOUNT_ENTITY_ID, account_create_frame
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import serialize_connect_reply
from server.dev_gateway.promotion import become_player_frame, validate_promotion
from server.dev_gateway.transport import CompressedStream

frames = [Frame(2, serialize_connect_reply()), account_create_frame(), become_player_frame()]
sender, receiver = CompressedStream(), CompressedStream()
sequence = []
for frame in frames:
    plain = frame.encode()
    wire = sender.encode(plain)
    assert receiver.decode(wire) == plain and not receiver.input.eof
    sequence.append({'method_index': frame.method_index, 'protobuf_hex': frame.payload.hex(),
                     'plain_frame_hex': plain.hex(), 'compressed_hex': wire.hex(), 'length': len(wire)})
assert sequence[0]['compressed_hex'] == '4889626160606062106004000000ffff'
assert sequence[1]['compressed_hex'] == '9206d2cc0c426c023fd6bee8e594e2f10d0e37757674763630303054626c00000000ffff'
validate_promotion(frames[2])
result = {'traffic_origin': 'synthetic-test', 'target_id_hex': ACCOUNT_ENTITY_ID.hex(),
          'gate_index': 5, 'entity_method_index': 1487976255, 'parameters_omitted': True,
          'parameters_dispatch': {}, 'reliable_default': True, 'received_seq_before': 1,
          'received_seq_after': 2, 'persistent_stream_validated': True, 'sequence': sequence,
          **sequence[2]}
(Path(__file__).resolve().parent / 'synthetic_become_player.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
