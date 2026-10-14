import json
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time
import unittest
import uuid
import zlib

from server.dev_gateway.framing import Frame, FrameParser, MAX_BODY
from server.dev_gateway.protocol import (decode, parse_connect_server, read_varint,
                                        serialize_connect_reply, validate_fresh_request)
from server.dev_gateway.transport import CompressedStream

FIXTURE = Path(__file__).with_name('fixtures') / 'phase5a_connect_server.json'
CAPTURE = json.loads(FIXTURE.read_text())
REQUEST = bytes.fromhex(CAPTURE['frame_hex'])
REPLY = bytes.fromhex('0400000002001001')
WIRE_REPLY = bytes.fromhex('4889626160606062106004000000ffff')
ROOT = Path(__file__).resolve().parents[3]


class FramingTests(unittest.TestCase):
    def test_all_split_points(self):
        for split in range(len(REQUEST) + 1):
            parser = FrameParser()
            frames = parser.feed(REQUEST[:split]) + parser.feed(REQUEST[split:])
            self.assertEqual(frames, [Frame(2, REQUEST[6:])])
            parser.finish()

    def test_bytewise_and_coalesced(self):
        parser = FrameParser()
        frames = []
        for byte in REQUEST + REPLY:
            frames += parser.feed(bytes([byte]))
        self.assertEqual([f.encode() for f in frames], [REQUEST, REPLY])
        self.assertEqual(FrameParser().feed(REQUEST + REPLY), frames)

    def test_roundtrip_length_and_index(self):
        for payload in (b'', b'x', bytes(range(256))):
            for index in (0, 2, 65535):
                frame = Frame(index, payload)
                encoded = frame.encode()
                self.assertEqual(struct.unpack_from('<I', encoded)[0], len(payload) + 2)
                self.assertEqual(len(encoded), len(payload) + 6)
                self.assertEqual(FrameParser().feed(encoded), [frame])

    def test_bad_lengths_and_indices(self):
        for length in (0, 1, MAX_BODY + 1, 0xffffffff):
            with self.assertRaises(ValueError):
                FrameParser().feed(struct.pack('<I', length))
        for frame in (Frame(-1, b''), Frame(65536, b''), Frame(2, bytes(MAX_BODY))):
            with self.assertRaises(ValueError):
                frame.encode()

    def test_incomplete_eof(self):
        for size in range(1, len(REQUEST)):
            parser = FrameParser()
            self.assertEqual(parser.feed(REQUEST[:size]), [])
            with self.assertRaises(ValueError):
                parser.finish()


class ProtocolTests(unittest.TestCase):
    def test_live_fixture(self):
        request = parse_connect_server(FrameParser().feed(REQUEST)[0])
        self.assertEqual(request['type'], 0)
        self.assertEqual(request['deviceid'], b'6acef493421aa9b1c71bcae0')
        self.assertEqual([request[f] for f in ('entityid', 'authmsg', 'dstn')], [b'', b'', b''])
        validate_fresh_request(request)

    def test_minimal_reply(self):
        payload = serialize_connect_reply()
        self.assertEqual(payload.hex(), '1001')
        self.assertEqual(decode(payload, 'ConnectServerReply'), {'type': 1})
        self.assertEqual(Frame(2, payload).encode(), REPLY)
        self.assertEqual(struct.unpack('<IH', REPLY[:6]), (4, 2))
        self.assertEqual(len(REPLY), 8)

    def test_optional_reply_bytes(self):
        reply = decode(b'\x10\x01\x1a\x00\x22\x00', 'ConnectServerReply')
        self.assertEqual(reply, {'type': 1, 'entityid': b'', 'extramsg': b''})

    def test_required_and_malformed_protobuf(self):
        for payload in (b'', b'\x10\x80', b'\x1a\x05x', b'\x00', b'\x12\x00',
                        b'\x10\x07', b'\x10\x01\x10\x01', b'\x28\x00', b'\x13'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                decode(payload, 'ConnectServerReply')
        with self.assertRaises(ValueError):
            read_varint(b'\xff' * 9 + b'\x02', 0)

    def test_reply_gate_rejects_changed_request(self):
        good = parse_connect_server(FrameParser().feed(REQUEST)[0])
        for changed in ({**good, 'type': 1}, {**good, 'entityid': b'x'},
                        {**good, 'routes': b''}, {**good, 'deviceid': b'bad'}):
            with self.assertRaises(ValueError):
                validate_fresh_request(changed)
        with self.assertRaises(ValueError):
            parse_connect_server(Frame(0, b''))


class CompressionTests(unittest.TestCase):
    def test_exact_reply_and_fragmented_input(self):
        stream = CompressedStream()
        self.assertEqual(stream.encode(REPLY), WIRE_REPLY)
        self.assertEqual(b''.join(stream.decode(bytes([b])) for b in WIRE_REPLY), REPLY)

    def test_multiple_sync_flushes_share_one_stream(self):
        sender, receiver = CompressedStream(), CompressedStream()
        first, second = sender.encode(REPLY), sender.encode(REQUEST)
        self.assertEqual(receiver.decode(first), REPLY)
        self.assertEqual(receiver.decode(second), REQUEST)
        self.assertFalse(receiver.input.eof)

    def test_invalid_or_finished_stream(self):
        with self.assertRaises(zlib.error):
            CompressedStream().decode(b'not-zlib')
        with self.assertRaises(ValueError):
            CompressedStream().decode(zlib.compress(REPLY))


class SocketTests(unittest.TestCase):
    def exercise(self, initial, expect_reply):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        out = ROOT / 'analysis/phase5b-connect-reply/validation' / uuid.uuid4().hex
        process = subprocess.Popen([sys.executable, '-m', 'server.dev_gateway.server',
            '--bind', '127.0.0.1', '--port', str(port), '--out', str(out),
            '--duration', '10', '--observation', '3', '--traffic-origin', 'synthetic-test'],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while not (out / 'events.jsonl').exists() or 'listeners_bound' not in (out / 'events.jsonl').read_text():
                if process.poll() is not None or time.monotonic() > deadline:
                    self.fail('gateway did not start: ' + str(process.communicate(timeout=1)))
                time.sleep(.03)
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                udp.settimeout(.15)
                udp.sendto(b'\x01' + bytes(21), ('127.0.0.1', port))
                with self.assertRaises(socket.timeout):
                    udp.recvfrom(65535)
            with socket.create_connection(('127.0.0.1', port), timeout=2) as client:
                for part in (initial[:1], initial[1:5], initial[5:]):
                    client.sendall(part)
                    time.sleep(.02)
                received = b''
                while len(received) < len(WIRE_REPLY):
                    part = client.recv(len(WIRE_REPLY) - len(received))
                    if not part:
                        break
                    received += part
                if expect_reply:
                    self.assertEqual(received, WIRE_REPLY)
                    self.assertEqual(CompressedStream().decode(received), REPLY)
                    client.sendall(CompressedStream().encode(Frame(3, b'unknown-next-request').encode()))
                    self.assertEqual(client.recv(1), b'')
                else:
                    self.assertEqual(received, b'')
            stdout, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0 if expect_reply else 1, stdout + stderr)
            run = json.loads((out / 'run.json').read_text())
            self.assertEqual(run['response_count'], int(expect_reply))
            self.assertEqual(run['application_bytes_sent'], len(WIRE_REPLY) if expect_reply else 0)
            if expect_reply:
                post = json.loads((out / 'post_reply_capture.json').read_text())
                self.assertEqual(post['frames'][0]['method_index'], 3)
                self.assertEqual(post['stop_reason'], 'next_rpc_captured')
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)

    def test_exactly_one_response_and_unknown_next_capture(self):
        self.exercise(REQUEST, True)

    def test_wrong_first_method_receives_nothing(self):
        self.exercise(Frame(0, b'').encode(), False)


if __name__ == '__main__':
    unittest.main()
