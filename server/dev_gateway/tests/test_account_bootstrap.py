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

from server.dev_gateway.bootstrap import (ACCOUNT_CLASS_INDEX, ACCOUNT_ENTITY_ID, account_create_frame,
                                          validate_account_create, validate_entity_id)
from server.dev_gateway.entity_payload import decode_account_init, encode_account_init
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.protocol import SCHEMA, bytes_field, decode, serialize_entity_info
from server.dev_gateway.transport import CompressedStream

ROOT = Path(__file__).resolve().parents[3]
PLAIN = bytes.fromhex('1b0000000300120610f8ade88d091a0c4d5357354341434330303031220180')
WIRE = bytes.fromhex('9206d2cc0c426c023fd6bee8e594e2f10d0e37757674763630303054626c00000000ffff')
REPLY = bytes.fromhex('0400000002001001')
PROOF = {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
         'class_index': ACCOUNT_CLASS_INDEX, 'class_name': 'AccountAvatar',
         'received_seq': 0, 'registry_empty': True}


class AccountBootstrapTests(unittest.TestCase):
    def test_matched_schema(self):
        message = SCHEMA['messages']['EntityInfo']
        self.assertEqual([(f['name'], f['number'], f['type'], f['label']) for f in message['fields']],
                         [('routes', 1, 12, 1), ('type', 2, 11, 1), ('id', 3, 12, 1), ('info', 4, 12, 1)])
        self.assertEqual(decode(b'', 'EntityInfo'), {})
        identifier = SCHEMA['messages']['Md5OrIndex']['fields']
        self.assertEqual([(f['number'], f['type'], f['label']) for f in identifier], [(1, 12, 1), (2, 17, 1)])
        self.assertEqual(identifier[1]['default'], '-1')

    def test_class_index_and_zigzag(self):
        index = int.from_bytes(hashlib.md5(b'AccountAvatar0').digest()[-4:], 'big') & 0x7fffffff
        self.assertEqual(index, ACCOUNT_CLASS_INDEX)
        self.assertEqual(decode(bytes.fromhex('10f8ade88d09'), 'Md5OrIndex'), {'index': index})
        self.assertEqual(decode(bytes.fromhex('1001'), 'Md5OrIndex'), {'index': -1})

    def test_id_encoding(self):
        self.assertEqual(ACCOUNT_ENTITY_ID.hex(), '4d5357354341434330303031')
        self.assertEqual(len(ACCOUNT_ENTITY_ID), 12)
        for bad in (None, 1, ACCOUNT_ENTITY_ID.decode(), b'', bytes(11), bytes(13), b'0' * 24):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                validate_entity_id(bad)

    def test_messagepack_empty_map(self):
        self.assertEqual(encode_account_init({}), b'\x80')
        self.assertEqual(decode_account_init(b'\x80'), {})
        for bad in ([], None, {'uid': ''}):
            with self.assertRaises(ValueError):
                encode_account_init(bad)
        for bad in (b'', b'\xc0', b'\x90', b'\x81', b'\x80\x80', b'\xde\x00\x00'):
            with self.assertRaises(ValueError):
                decode_account_init(bad)

    def test_exact_frame(self):
        frame = account_create_frame()
        self.assertEqual(frame.method_index, 3)
        self.assertEqual(frame.encode(), PLAIN)
        self.assertEqual(FrameParser().feed(PLAIN), [frame])
        self.assertEqual(validate_account_create(frame.payload),
                         {'type': {'index': ACCOUNT_CLASS_INDEX}, 'id': ACCOUNT_ENTITY_ID, 'info': b'\x80'})

    def test_application_required_fields(self):
        fields = [bytes_field(2, bytes.fromhex('10f8ade88d09')),
                  bytes_field(3, ACCOUNT_ENTITY_ID), bytes_field(4, b'\x80')]
        for i in range(3):
            payload = b''.join(v for n, v in enumerate(fields) if n != i)
            with self.assertRaises(ValueError):
                validate_account_create(payload)

    def test_malformed_creation_rejected(self):
        payload = PLAIN[6:]
        bad = [payload[:-1], payload + b'\x22\x01\x80', bytes_field(1, b'') + payload,
               serialize_entity_info(1, ACCOUNT_ENTITY_ID, b'\x80'),
               serialize_entity_info(ACCOUNT_CLASS_INDEX, b'x', b'\x80'),
               serialize_entity_info(ACCOUNT_CLASS_INDEX, ACCOUNT_ENTITY_ID, b''),
               serialize_entity_info(ACCOUNT_CLASS_INDEX, ACCOUNT_ENTITY_ID, b'\xc0'),
               b'\x12\x01\x10', b'\x10\x00', b'\x12\x06\x10\xff\xff\xff\xff\x1f']
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_account_create(value)

    def test_continuation_and_exact_decompression(self):
        sender = CompressedStream()
        first = sender.encode(REPLY)
        second = sender.encode(PLAIN)
        self.assertEqual(second, WIRE)
        receiver = CompressedStream()
        self.assertEqual(receiver.decode(first), REPLY)
        self.assertEqual(b''.join(receiver.decode(bytes([b])) for b in second), PLAIN)
        self.assertFalse(receiver.input.eof)
        with self.assertRaises(zlib.error):
            CompressedStream().decode(second)
        reset = CompressedStream().encode(PLAIN)
        with self.assertRaises((ValueError, zlib.error)):
            receiver.decode(reset)


class AccountSocketTests(unittest.TestCase):
    def exercise(self, proof):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        out = ROOT / 'analysis/phase5c-account-avatar/validation' / uuid.uuid4().hex
        process = subprocess.Popen([sys.executable, '-m', 'server.dev_gateway.server', '--account-avatar',
            '--bind', '127.0.0.1', '--port', str(port), '--out', str(out),
            '--duration', '10', '--observation', '2', '--traffic-origin', 'synthetic-test'],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while not (out / 'events.jsonl').exists() or 'listeners_bound' not in (out / 'events.jsonl').read_text():
                if process.poll() is not None or time.monotonic() > deadline:
                    self.fail(str(process.communicate(timeout=1)))
                time.sleep(.03)
            fixture = json.loads((Path(__file__).with_name('fixtures') / 'phase5a_connect_server.json').read_text())
            with socket.create_connection(('127.0.0.1', port), timeout=2) as client:
                client.sendall(bytes.fromhex(fixture['frame_hex']))
                wire = b''
                while len(wire) < 16:
                    wire += client.recv(16 - len(wire))
                receiver = CompressedStream()
                self.assertEqual(receiver.decode(wire), REPLY)
                client.settimeout(.1)
                with self.assertRaises(socket.timeout):
                    client.recv(1)
                temporary = out / 'connected.tmp'
                temporary.write_text(json.dumps(proof))
                temporary.replace(out / 'connected.json')
                client.settimeout(3)
                remaining = b''
                while len(remaining) < len(WIRE):
                    chunk = client.recv(len(WIRE) - len(remaining))
                    if not chunk:
                        break
                    remaining += chunk
                if proof == PROOF:
                    self.assertEqual(remaining, WIRE)
                    self.assertEqual(receiver.decode(remaining), PLAIN)
                    self.assertEqual(client.recv(1), b'')
                else:
                    self.assertEqual(remaining, b'')
            stdout, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0 if proof == PROOF else 1, stdout + stderr)
            run = json.loads((out / 'run.json').read_text())
            self.assertEqual(run['response_count'], 2 if proof == PROOF else 1)
            self.assertEqual(run['application_bytes_sent'], 16 + len(WIRE) if proof == PROOF else 16)
            self.assertEqual(run['stop_reason'], 'post_create_observation_complete' if proof == PROOF else 'protocol_or_transport_error')
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)

    def test_one_creation_after_connected_proof(self):
        self.exercise(PROOF)

    def test_changed_runtime_proof_receives_no_creation(self):
        self.exercise({**PROOF, 'encrypted': True})


if __name__ == '__main__':
    unittest.main()
