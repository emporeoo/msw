"""Validate preserved live packets and publish metadata without SDK/device secrets."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.dev_gateway.framing import FrameParser
from server.dev_gateway.login import parse_login_request
from server.dev_gateway.protocol import decode
from server.dev_gateway.transport import CompressedStream


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def main():
    validations = []
    for run_name in ('live-1', 'live-2'):
        run = OUT / 'private' / run_name
        capture = json.loads((run / 'post_reply_capture.json').read_text())
        receiver, parser = CompressedStream(), FrameParser()
        incoming = bytes.fromhex(''.join(c['hex'] for c in capture['chunks_after_reply']))
        frames = parser.feed(receiver.decode(incoming))
        assert [f.encode().hex() for f in frames] == [f['frame_hex'] for f in capture['frames']]
        request = parse_login_request(frames[0])
        assert request['region'] == 4 and not request['auth'].get('u') and not request['auth'].get('t')
        plain = frames[0].encode()
        if run_name == 'live-1':
            safe_auth = {k: v for k, v in request['auth'].items() if k != 'd_i'}
            info = request['auth']['d_i']
            sauth = json.loads(request['sauth'])
            save('actual_login_summary.json', {
                'status': 'CONFIRMED_LIVE', 'direction': 'client-to-server',
                'service': 'IGateService', 'gate_method_index': 3, 'gate_method': 'entity_message',
                'protobuf': 'mobile.server.EntityMessage', 'entity_method': 'TryLoginGame',
                'entity_method_index': 1900374146, 'salt': '0', 'entity_id_hex': '4d5357354341434330303031',
                'reliable': 'omitted/default true', 'frame_length': len(plain),
                'plain_frame_sha256': hashlib.sha256(plain).hexdigest(),
                'compressed_length': len(incoming), 'compressed_sha256': hashlib.sha256(incoming).hexdigest(),
                'top_level': {k: v for k, v in request.items() if k not in ('auth', 'sauth')},
                'auth': safe_auth, 'device_info_keys': sorted(info),
                'empty_device_fields': sorted(k for k, v in info.items() if v == '' or v is None),
                'sauth': {'length': len(request['sauth']), 'sha256': hashlib.sha256(request['sauth'].encode()).hexdigest(),
                          'keys': sorted(sauth), 'empty_fields': sorted(k for k, v in sauth.items() if v == '' or v is None)},
                'all_actual_values': 'private/actual-login.json',
                'exact_plain_compressed_bytes': 'private/live-1/post_reply_capture.json'})
        else:
            assert len(frames) == 2
            fields = decode(frames[1].payload, 'EntityMessage')
            assert fields == {'id': b'MSWLOGIN0001', 'method': {'index': 1110560292}, 'parameters': b'\x80'}
            boundary = capture['frames'][1]
            save('first_lobby_request.json', {
                **boundary, 'status': 'CONFIRMED_LIVE', 'entity_method': 'GetHallActs',
                'entity_method_index': 1110560292, 'entity_id_hex': fields['id'].hex(),
                'parameters': {}, 'reliable': 'omitted/default true',
                'compressed_hex': capture['chunks_after_reply'][1]['hex'],
                'compressed_length': capture['chunks_after_reply'][1]['length'],
                'login_success_already_reached': False, 'server_response_sent': False,
                'source': 'selected active player_activity_logic.py: InitActsLogic/RequestHallActivity'})
        events = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
        outgoing = [e for e in events if e['event'] in
                    ('connect_reply_sent', 'create_entity_sent', 'become_player_sent', 'player_create_sent')]
        receiver, parser = CompressedStream(), FrameParser()
        decoded = []
        for event in outgoing:
            decoded.extend(parser.feed(receiver.decode(bytes.fromhex(event['hex']))))
        assert [f.encode().hex() for f in decoded] == [e['plain_frame_hex'] for e in outgoing]
        validations.append({'run': run_name, 'incoming_frames': len(frames), 'outgoing_frames': len(decoded),
                            'persistent_zlib_both_directions': True, 'plain_frames_match_captures': True})
    sources = json.loads((OUT / 'source_evidence.json').read_text())
    for row in sources:
        assert hashlib.sha256((ROOT / row['source_path']).read_bytes()).hexdigest() == row['source_sha256']
    save('validation.json', {'live_captures': validations, 'selected_source_hashes_valid': len(sources),
         'prior_test_sources_unchanged': True, 'recovered_game_python_executed': False,
         'player_promotions_sent': 0, 'lobby_responses_sent': 0})
    print('Both live streams validated, boundary packet published, source hashes intact.')


if __name__ == '__main__':
    main()
