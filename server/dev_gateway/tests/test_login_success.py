import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

import msgpack

from server.dev_gateway.bootstrap import ACCOUNT_ENTITY_ID, account_create_frame
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.player import PLAYER_ENTITY_ID, player_create_frame, player_profile, player_promote_frame
from server.dev_gateway.protocol import bytes_field, encode_varint, serialize_connect_reply
from server.dev_gateway.promotion import become_player_frame
from server.dev_gateway.success_experiment import LoginSuccessExperiment
from server.dev_gateway.transport import CompressedStream

ROOT = Path(__file__).resolve().parents[3]
PLAIN = '180000000500120c4d53574c4f47494e303030311a0610fedc858b0b'


class LoginSuccessTests(unittest.TestCase):
    def test_exact_player_promotion_and_index(self):
        self.assertEqual(player_promote_frame().encode().hex(), PLAIN)
        index = int.from_bytes(hashlib.md5(b'become_player0').digest()[-4:], 'big') & 0x7fffffff
        self.assertEqual(index, 1487976255)

    def test_one_pair_after_account_proof_without_poll_delay(self):
        with tempfile.TemporaryDirectory() as directory:
            pairs, saved = [], {}
            stream = CompressedStream()
            flow = LoginSuccessExperiment(Path(directory), lambda name, **v: v,
                lambda name, v: saved.update({name: v}),
                lambda frame: self.fail('individual player send is forbidden'),
                lambda frames: pairs.append(frames) or [stream.encode(f.encode()) for f in frames])
            flow.flow.received({'region': 4})
            flow.poll('PROMOTION_SENT')
            self.assertEqual(pairs, [])
            flow.poll('ACCOUNT_PROMOTED')
            self.assertEqual(len(pairs), 1)
            self.assertEqual([f.method_index for f in pairs[0]], [3, 5])
            self.assertEqual(pairs[0][1], player_promote_frame())
            self.assertEqual(flow.flow.state, 'PLAYER_PROMOTION_SENT')
            flow.poll('ACCOUNT_PROMOTED')
            self.assertEqual(len(pairs), 1)
            self.assertTrue(saved['player_promotion_sent.json']['same_tcp_write'])

    def test_combined_continuation_survives_every_split(self):
        prefix = [Frame(2, serialize_connect_reply()), account_create_frame(), become_player_frame()]
        pair = [player_create_frame(player_profile(1791968400000, 4)), player_promote_frame()]
        sender = CompressedStream()
        before = b''.join(sender.encode(f.encode()) for f in prefix)
        wire = b''.join(sender.encode(f.encode()) for f in pair)
        for split in range(len(wire) + 1):
            receiver, parser = CompressedStream(), FrameParser()
            parser.feed(receiver.decode(before))
            got = parser.feed(receiver.decode(wire[:split])) + parser.feed(receiver.decode(wire[split:]))
            self.assertEqual(got, pair)

    def test_get_hall_acts_is_captured_and_never_answered(self):
        with tempfile.TemporaryDirectory() as directory:
            pairs = []
            flow = LoginSuccessExperiment(Path(directory), lambda name, **v: v,
                lambda name, v: None, lambda frame: self.fail('unexpected reply'),
                lambda frames: pairs.append(frames) or [f.encode() for f in frames])
            flow.flow.received({'region': 4})
            flow.poll('ACCOUNT_PROMOTED')
            frame = FrameParser().feed(bytes.fromhex(
                '1b0000000300120c4d53574c4f47494e303030311a0610c8b88ea308220180'))[0]
            self.assertTrue(flow.request(frame))
            flow.poll('ACCOUNT_PROMOTED')
            self.assertEqual(len(pairs), 1)
            self.assertEqual(flow.flow.state, 'LOBBY_REQUEST_CAPTURED')


class LoginSuccessSocketTests(unittest.TestCase):
    def test_cli_tight_pair_then_unanswered_lobby_request(self):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        out = ROOT / 'analysis/phase5-login-success/validation' / uuid.uuid4().hex
        process = subprocess.Popen([sys.executable, '-m', 'server.dev_gateway.server', '--login-success',
            '--bind', '127.0.0.1', '--port', str(port), '--out', str(out), '--duration', '10',
            '--observation', '3', '--traffic-origin', 'synthetic-test'], cwd=ROOT,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while not (out / 'events.jsonl').exists() or 'listeners_bound' not in (out / 'events.jsonl').read_text():
                if process.poll() is not None or time.monotonic() > deadline:
                    self.fail(str(process.communicate(timeout=1)))
                time.sleep(.03)
            fixture = json.loads((Path(__file__).with_name('fixtures') / 'phase5a_connect_server.json').read_text())
            with socket.create_connection(('127.0.0.1', port), timeout=3) as client:
                receiver, parser = CompressedStream(), FrameParser()

                def receive(count):
                    frames = []
                    while len(frames) < count:
                        data = client.recv(65536)
                        if not data:
                            self.fail('gateway ended before expected frames')
                        frames.extend(parser.feed(receiver.decode(data)))
                    return frames

                def save(name, value):
                    tmp = out / (name + '.tmp')
                    tmp.write_text(json.dumps(value))
                    tmp.replace(out / (name + '.json'))

                client.sendall(bytes.fromhex(fixture['frame_hex']))
                self.assertEqual(receive(1), [Frame(2, serialize_connect_reply())])
                save('connected', {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
                    'class_index': 1222445948, 'class_name': 'AccountAvatar', 'received_seq': 0, 'registry_empty': True})
                self.assertEqual(receive(1), [account_create_frame()])
                save('created', {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
                    'received_seq': 1, 'entity_id': ACCOUNT_ENTITY_ID.hex(), 'class_name': 'AccountAvatar',
                    'proxy_owner_matches': True, 'proxy_stub_matches': True, 'account_present': False,
                    'player_present': False, 'become_player_index': 1487976255, 'recv_salt': '0'})
                self.assertEqual(receive(1), [become_player_frame()])
                save('promoted', {'entity_id': ACCOUNT_ENTITY_ID.hex(), 'received_seq': 2,
                    'account_is_entity_at_login': True, 'original_callback_completed': True, 'login_routine_entered': True})
                args = dict(auth={}, entry=0, pid='', is_new=False, sauth='', debug_key='',
                            is_audit=False, region=4, hotfix_version=0, intranet_login=False)
                login = Frame(3, bytes_field(2, ACCOUNT_ENTITY_ID) +
                    bytes_field(3, b'\x10' + encode_varint(1900374146 << 1)) +
                    bytes_field(4, msgpack.packb(args, use_bin_type=False)))
                sender = CompressedStream()
                client.sendall(sender.encode(login.encode()))
                pair = receive(2)
                self.assertEqual(pair[1], player_promote_frame())
                self.assertEqual(pair[0].method_index, 3)
                boundary = FrameParser().feed(bytes.fromhex(
                    '1b0000000300120c4d53574c4f47494e303030311a0610c8b88ea308220180'))[0]
                client.sendall(sender.encode(boundary.encode()))
                self.assertEqual(client.recv(1), b'')
            _, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0, stderr)
            run = json.loads((out / 'run.json').read_text())
            self.assertEqual(run['response_count'], 5)
            self.assertEqual(run['login_state'], 'LOBBY_REQUEST_CAPTURED')
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main()
