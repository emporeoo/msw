"""Verify live framing, compression, callbacks and input integrity without game execution."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.dev_gateway.framing import FrameParser
from server.dev_gateway.protocol import decode
from server.dev_gateway.success_proof import verify_success
from server.dev_gateway.transport import CompressedStream


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def main():
    run = OUT / 'private/live-1'
    records = json.loads((OUT / 'private/success-runtime-final.json').read_text())
    proof = verify_success(records)
    save('success_runtime.json', records)
    save('login_success.json', {'status': 'CONFIRMED_LIVE', **proof,
                              'sdk_authenticated': False, 'local_account_saved': False})
    events = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
    sends = [e for e in events if e['event'] in ('connect_reply_sent', 'create_entity_sent',
             'become_player_sent', 'player_create_sent', 'player_promotion_sent')]
    assert len(sends) == 5 and sends[-2]['same_tcp_write'] and sends[-1]['same_tcp_write']
    receiver, parser = CompressedStream(), FrameParser()
    outgoing = []
    for event in sends:
        outgoing.extend(parser.feed(receiver.decode(bytes.fromhex(event['hex']))))
    assert [frame.encode().hex() for frame in outgoing] == [e['plain_frame_hex'] for e in sends]
    assert outgoing[-1].encode().hex() == '180000000500120c4d53574c4f47494e303030311a0610fedc858b0b'
    promotion = decode(outgoing[-1].payload, 'EntityMessage')
    assert promotion == {'id': b'MSWLOGIN0001', 'method': {'index': 1487976255}}
    capture = json.loads((run / 'post_reply_capture.json').read_text())
    receiver, parser = CompressedStream(), FrameParser()
    wire = bytes.fromhex(''.join(c['hex'] for c in capture['chunks_after_reply']))
    incoming = parser.feed(receiver.decode(wire))
    assert [f.encode().hex() for f in incoming] == [f['frame_hex'] for f in capture['frames']]
    assert len(incoming) == 2
    first = decode(incoming[1].payload, 'EntityMessage')
    assert first['id'] == b'MSWLOGIN0001' and first['method'] == {'index': 457666973}
    save('promotion_packet.json', {'status': 'CONFIRMED_LIVE', **sends[-1],
        'direction': 'server-to-client', 'service': 'IGateClient', 'method': 'entity_message',
        'protobuf': 'mobile.server.EntityMessage', 'entity_method': 'become_player',
        'entity_method_index': 1487976255, 'parameters': 'omitted -> {}',
        'reliable': 'omitted -> true', 'sequence': [3, 4], 'pair_wire_length': sends[-2]['length'] + sends[-1]['length']})
    entry = next(r for r in records if r['event'] == 'hall_start_enter')
    complete = next(r for r in records if r['event'] == 'hall_start_completed')
    save('first_lobby_boundary.json', {'status': 'CONFIRMED_LIVE', 'kind': 'original hall_main.Start',
        'entry_device_time': '17:39:01.237', 'ui_exit_device_time': '17:39:03.133',
        'hall_completed_device_time': '17:39:03.348', 'entry': entry, 'completed': complete,
        'first_post_promotion_rpc': {'gate_method_index': 3, 'protobuf': 'EntityMessage',
            'entity_method': 'ngpush_RegisterService', 'entity_method_index': 457666973,
            'direction': 'client-to-server', 'parameters': ['device_token', 'platform'],
            'platform': 'niepush', 'full_private_capture': 'private/live-1/post_reply_capture.json',
            'source_classification': 'original login-side SDK push reporting before hall_main.Start'},
        'get_hall_acts_answered': False, 'lobby_responses_sent': 0,
        'boundary_screen': 'private/boundary-screen.png'})
    sources = json.loads((OUT / 'source_evidence.json').read_text())
    for row in sources:
        assert hashlib.sha256((ROOT / row['source_path']).read_bytes()).hexdigest() == row['source_sha256']
    prior = json.loads((ROOT / 'analysis/login-completion/tests.json').read_text())['existing_phase5b_phase5c_test_sources']
    for name, sha in prior.items():
        assert hashlib.sha256((ROOT / 'server/dev_gateway/tests' / name).read_bytes()).hexdigest() == sha
    save('validation.json', {'success_proof_verified': True, 'incoming_frames': len(incoming),
        'outgoing_frames': len(outgoing), 'server_application_bytes': sum(s['length'] for s in sends),
        'persistent_zlib_both_directions': True, 'selected_source_hashes_valid': len(sources),
        'prior_test_sources_hashes_match': True, 'get_hall_acts_responses': 0,
        'lobby_responses_sent': 0, 'recovered_game_python_executed': False,
        'native_patch': False, 'live_attempts': 1})
    print('Five-frame wire stream and original login/hall UI success verified; no lobby response.')


if __name__ == '__main__':
    main()
