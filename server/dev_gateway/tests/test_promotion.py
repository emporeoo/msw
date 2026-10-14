import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
import uuid
import zlib

from server.dev_gateway.bootstrap import ACCOUNT_ENTITY_ID, account_create_frame
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.protocol import SCHEMA, bytes_field, decode, serialize_connect_reply
from server.dev_gateway.promotion import (BECOME_PLAYER_INDEX, ENTITY_MESSAGE_INDEX, PromotionOrder,
                                          become_player_frame, validate_promotion)
from server.dev_gateway.transport import CompressedStream

ROOT = Path(__file__).resolve().parents[3]
PLAIN = bytes.fromhex('180000000500120c4d53573543414343303030311a0610fedc858b0b')
WIRE = bytes.fromhex('92004ab33208a1084bb109fcbbd3dacd0d000000ffff')
CONNECTED = {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
             'class_index': 1222445948, 'class_name': 'AccountAvatar',
             'received_seq': 0, 'registry_empty': True}
CREATED = {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
           'received_seq': 1, 'entity_id': ACCOUNT_ENTITY_ID.hex(), 'class_name': 'AccountAvatar',
           'proxy_owner_matches': True, 'proxy_stub_matches': True,
           'account_present': False, 'player_present': False,
           'become_player_index': BECOME_PLAYER_INDEX, 'recv_salt': '0'}
PROMOTED = {'entity_id': ACCOUNT_ENTITY_ID.hex(), 'received_seq': 2,
            'account_is_entity_at_login': True, 'original_callback_completed': True,
            'login_routine_entered': True}


class PromotionTests(unittest.TestCase):
    def test_matched_method_and_schema(self):
        method = SCHEMA['services']['IGateClient'][ENTITY_MESSAGE_INDEX]
        self.assertEqual((method['name'], method['input']), ('entity_message', '.mobile.server.EntityMessage'))
        self.assertEqual(BECOME_PLAYER_INDEX,
            int.from_bytes(hashlib.md5(b'become_player0').digest()[-4:], 'big') & 0x7fffffff)
        fields = SCHEMA['messages']['EntityMessage']['fields']
        self.assertEqual([(f['name'], f['number'], f['label'], f['type']) for f in fields],
            [('routes', 1, 1, 12), ('id', 2, 1, 12), ('method', 3, 2, 11),
             ('parameters', 4, 1, 12), ('reliable', 5, 1, 8)])
        self.assertEqual(fields[-1]['default'], 'true')

    def test_exact_minimum_packet_and_routing(self):
        frame = become_player_frame()
        self.assertEqual(frame.encode(), PLAIN)
        self.assertEqual(validate_promotion(frame), {'id': ACCOUNT_ENTITY_ID, 'method': {'index': BECOME_PLAYER_INDEX}})
        self.assertEqual(FrameParser().feed(PLAIN), [frame])

    def test_omitted_parameters_and_boolean_schema(self):
        fields = decode(become_player_frame().payload, 'EntityMessage')
        self.assertNotIn('parameters', fields)
        self.assertNotIn('reliable', fields)
        self.assertEqual(decode(become_player_frame().payload + b'\x28\x01', 'EntityMessage')['reliable'], True)
        with self.assertRaises(ValueError):
            decode(become_player_frame().payload + b'\x28\x02', 'EntityMessage')
        with self.assertRaises(ValueError):
            decode(bytes_field(2, ACCOUNT_ENTITY_ID), 'EntityMessage')

    def test_malformed_wrong_entity_and_method_rejected(self):
        identifier = become_player_frame().payload[14:]
        bad = [Frame(3, PLAIN[6:]), Frame(5, PLAIN[6:-1]), Frame(5, b''),
               Frame(5, bytes_field(2, b'MSW5CACC0002') + identifier),
               Frame(5, bytes_field(2, b'channel') + identifier),
               Frame(5, bytes_field(2, ACCOUNT_ENTITY_ID) + bytes_field(3, b'\x10\x02')),
               Frame(5, PLAIN[6:] + bytes_field(4, b'\x80')),
               Frame(5, bytes_field(2, ACCOUNT_ENTITY_ID) + bytes_field(3, b''))]
        for frame in bad:
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                validate_promotion(frame)

    def test_persistent_three_frame_compression(self):
        sender = CompressedStream()
        frames = [Frame(2, serialize_connect_reply()).encode(), account_create_frame().encode(), PLAIN]
        wires = [sender.encode(f) for f in frames]
        self.assertEqual(wires[2], WIRE)
        receiver, parser = CompressedStream(), FrameParser()
        decoded = []
        for byte in b''.join(wires):
            decoded.extend(parser.feed(receiver.decode(bytes([byte]))))
        self.assertEqual([f.encode() for f in decoded], frames)
        self.assertFalse(receiver.input.eof)
        with self.assertRaises(zlib.error):
            CompressedStream().decode(WIRE)
        with self.assertRaises((ValueError, zlib.error)):
            receiver.decode(CompressedStream().encode(PLAIN))

    def test_order_and_runtime_proofs(self):
        flow = PromotionOrder()
        with self.assertRaises(ValueError):
            flow.confirm_created(CREATED)
        with self.assertRaises(ValueError):
            flow.promotion_sent()
        flow.connected()
        flow.creation_sent()
        for key, bad in [('entity_id', '0' * 24), ('received_seq', 0), ('proxy_stub_matches', False),
                         ('account_present', True), ('become_player_index', 0), ('recv_salt', '1')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                flow.confirm_created({**CREATED, key: bad})
        flow.confirm_created(CREATED)
        flow.promotion_sent()
        with self.assertRaises(ValueError):
            flow.promotion_sent()
        with self.assertRaises(ValueError):
            flow.confirm_promoted({**PROMOTED, 'account_is_entity_at_login': False})
        flow.confirm_promoted(PROMOTED)
        self.assertEqual(flow.state, 'ACCOUNT_PROMOTED')


class PromotionSocketTests(unittest.TestCase):
    def exercise(self, proof=CREATED, close=False):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        out = ROOT / 'analysis/phase5d-become-player/validation' / uuid.uuid4().hex
        process = subprocess.Popen([sys.executable, '-m', 'server.dev_gateway.server', '--become-player',
            '--bind', '127.0.0.1', '--port', str(port), '--out', str(out), '--duration', '10',
            '--observation', '2', '--traffic-origin', 'synthetic-test'], cwd=ROOT,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while not (out / 'events.jsonl').exists() or 'listeners_bound' not in (out / 'events.jsonl').read_text():
                if process.poll() is not None or time.monotonic() > deadline:
                    self.fail(str(process.communicate(timeout=1)))
                time.sleep(.03)
            fixture = json.loads((Path(__file__).with_name('fixtures') / 'phase5a_connect_server.json').read_text())
            with socket.create_connection(('127.0.0.1', port), timeout=3) as client:
                receiver = CompressedStream()

                def receive(size):
                    data = b''
                    while len(data) < size:
                        chunk = client.recv(size - len(data))
                        if not chunk:
                            break
                        data += chunk
                    return data

                def save(name, value):
                    tmp = out / (name + '.tmp')
                    tmp.write_text(json.dumps(value))
                    tmp.replace(out / (name + '.json'))

                client.sendall(bytes.fromhex(fixture['frame_hex']))
                self.assertEqual(receiver.decode(receive(16)), Frame(2, serialize_connect_reply()).encode())
                save('connected', CONNECTED)
                self.assertEqual(receiver.decode(receive(36)), account_create_frame().encode())
                client.settimeout(.1)
                with self.assertRaises(socket.timeout):
                    client.recv(1)
                save('created', proof)
                client.settimeout(3)
                wire = receive(22)
                if proof != CREATED:
                    self.assertEqual(wire, b'')
                else:
                    self.assertEqual(wire, WIRE)
                    self.assertEqual(receiver.decode(wire), PLAIN)
                    save('promoted', PROMOTED)
                    if close:
                        client.shutdown(socket.SHUT_WR)
                        self.assertEqual(client.recv(1), b'')
                    else:
                        client.sendall(CompressedStream().encode(Frame(3, b'unknown-login-boundary').encode()))
                        self.assertEqual(client.recv(1), b'')
            stdout, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0 if proof == CREATED else 1, stderr)
            run = json.loads((out / 'run.json').read_text())
            self.assertEqual(run['response_count'], 3 if proof == CREATED else 2)
            self.assertEqual(run['application_bytes_sent'], 74 if proof == CREATED else 52)
            if proof == CREATED:
                post = json.loads((out / 'post_promotion_capture.json').read_text())
                self.assertEqual(len(post['frames']), 0 if close else 1)
                self.assertEqual(run['stop_reason'], 'client_closed' if close else 'next_rpc_captured')
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)

    def test_one_promotion_then_unknown_request_unanswered(self):
        self.exercise()

    def test_wrong_created_entity_gets_no_promotion(self):
        self.exercise({**CREATED, 'entity_id': '0' * 24})

    def test_original_client_exit_preserves_promotion_proof(self):
        self.exercise(close=True)


if __name__ == '__main__':
    unittest.main()
