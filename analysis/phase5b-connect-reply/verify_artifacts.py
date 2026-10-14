"""Validate project-owned protocol evidence without executing recovered modules."""
import hashlib
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.protocol import BINARY_SHA256, decode, parse_connect_server, validate_fresh_request
from server.dev_gateway.transport import CompressedStream


def main():
    original = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    assert hashlib.sha256(original).hexdigest() == BINARY_SHA256
    inventory = json.loads((OUT / 'arm64_inventory.json').read_text())
    for descriptor in inventory['descriptors']:
        offset = int(descriptor['file_offset'], 16)
        data = original[offset:offset + descriptor['size']]
        assert hashlib.sha256(data).hexdigest() == descriptor['sha256']
        assert data == (OUT / 'native' / (descriptor['name'] + '.descriptor.bin')).read_bytes()
        assert data == (ROOT / 'analysis/protocol-login/native' / (descriptor['name'] + '.descriptor.bin')).read_bytes()
    schema = json.loads((OUT / 'connect_reply_schema.json').read_text())
    assert schema['equal_phase4_native'] and schema['equal_recovered_python']
    assert schema['method_index'] == 2
    packet = json.loads((OUT / 'synthetic_connect_reply.json').read_text())
    raw = bytes.fromhex(packet['frame_hex'])
    frame = FrameParser().feed(raw)[0]
    assert decode(frame.payload, 'ConnectServerReply') == {'type': 1}
    assert raw.hex() == '0400000002001001'
    assert CompressedStream().decode(bytes.fromhex(packet['wire_hex'])) == raw
    assert packet['frame_length'] == 8 and packet['body_length'] == 4 and packet['wire_length'] == 16
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['exit_code'] == 0 and tests['tests_run'] == tests['tests_passed']
    result = {'matched_binary_sha256': BINARY_SHA256, 'native_descriptors_match': True,
              'schema_matches_phase4_and_python': True, 'synthetic_packet_valid': True,
              'recorded_unit_and_socket_tests': tests,
              'zlib_runtime_version': zlib.ZLIB_RUNTIME_VERSION, 'recovered_game_python_executed': False}
    if (OUT / 'live_request.json').exists():
        request = json.loads((OUT / 'live_request.json').read_text())
        f = FrameParser().feed(bytes.fromhex(request['frame_hex']))[0]
        validate_fresh_request(parse_connect_server(f))
        response = json.loads((OUT / 'live_response.json').read_text())
        assert response['hex'] == packet['wire_hex']
        assert CompressedStream().decode(bytes.fromhex(response['hex'])) == raw
        result['live_request_and_response_valid'] = True
    (OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
