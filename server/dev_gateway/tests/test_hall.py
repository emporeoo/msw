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

from server.dev_gateway.activities import empty_hall_activities, player_callback, rpc_index
from server.dev_gateway.bootstrap import account_create_frame
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.hall import HallExperiment
from server.dev_gateway.player import PLAYER_ENTITY_ID, player_create_frame, player_profile, player_promote_frame
from server.dev_gateway.promotion import become_player_frame
from server.dev_gateway.protocol import decode
from server.dev_gateway.transport import CompressedStream
from server.dev_gateway.tests.test_promotion import CONNECTED, CREATED, PROMOTED

ROOT = Path(__file__).resolve().parents[3]


def request(name, parameters):
    callback = player_callback(name, parameters)
    return Frame(3, callback.payload)


class HallTests(unittest.TestCase):
    def test_hall_profile_adds_only_source_enum_without_changing_phase5(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, _ = self.flow(directory)
            flow.flow.region = 4
            profile = flow.make_profile()
            self.assertEqual(profile.pop('login_type'), 2)
            self.assertEqual(profile, player_profile(profile['svr_time'], 4))
            self.assertNotIn('login_type', player_profile(1791968400000, 4))

    def test_activity_positional_envelope_and_native_schema(self):
        self.assertEqual(rpc_index('GetHallActs'), 1110560292)
        fields = decode(empty_hall_activities().payload, 'EntityMessage')
        self.assertEqual(fields['id'], PLAYER_ENTITY_ID)
        self.assertEqual(fields['method'], {'index': rpc_index('GetHallActivityCb')})
        self.assertEqual(msgpack.unpackb(fields['parameters'], raw=False), {'_': [[]]})
        self.assertNotIn('reliable', fields)

    def test_persistent_login_and_hall_stream_every_split(self):
        frames = [Frame(2, b'\x10\x01'), account_create_frame(), become_player_frame(),
                  player_create_frame(player_profile(1791968400000, 4)), player_promote_frame(),
                  empty_hall_activities(), player_callback('HallPong', {'time': 12345})]
        stream = CompressedStream()
        wire = b''.join(stream.encode(f.encode()) for f in frames)
        for split in range(len(wire) + 1):
            receiver, parser = CompressedStream(), FrameParser()
            got = parser.feed(receiver.decode(wire[:split])) + parser.feed(receiver.decode(wire[split:]))
            self.assertEqual(got, frames)

    def flow(self, directory, passive=False):
        sent = []
        flow = HallExperiment(Path(directory), lambda name, **v: v, lambda n, v: None,
                              lambda frame: sent.append(frame) or frame.encode(),
                              lambda frames: [f.encode() for f in frames], passive)
        flow.flow.state = 'PLAYER_PROMOTION_SENT'
        return flow, sent

    def test_passive_and_unknown_requests_remain_open_and_unanswered(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, sent = self.flow(directory, True)
            self.assertFalse(flow.request(request('GetHallActs', {})))
            self.assertEqual(sent, [])

    def test_binary_nested_background_parameters_are_capture_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, sent = self.flow(directory)
            flow.request(request('UnimplementedMethod', {b'\xff': [b'\xfe', {b'\xfd': b'\xfc'}]}))
            json.dumps(flow.requests)
            self.assertEqual(sent, [])
            flow.passive = False
            self.assertFalse(flow.request(request('UnimplementedMethod', {})))
            self.assertFalse(flow.request(request('ngpush_RegisterService', {'platform': 'niepush'})))
            self.assertEqual(sent, [])

    def test_responses_require_exact_target_parameters_and_order(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, sent = self.flow(directory)
            self.assertFalse(flow.request(request('GetHallActs', {})))
            self.assertFalse(flow.request(request('HallPing', {'time': 456})))
            fields = decode(sent[-1].payload, 'EntityMessage')
            self.assertEqual(msgpack.unpackb(fields['parameters'], raw=False), {'time': 456})
            for name, args in [('GetHallActs', {'extra': 1}), ('HallPing', {'time': True}),
                               ('HallPing', {}), ('HallPing', {'time': 1, 'extra': 2})]:
                with self.assertRaises(ValueError):
                    flow.request(request(name, args))
            wrong = request('GetHallActs', {})
            wrong = Frame(3, wrong.payload.replace(PLAYER_ENTITY_ID, b'OTHERENTITY1'))
            flow.request(wrong)
            self.assertEqual(len(sent), 2)
            flow.flow.state = 'LOGIN_RECEIVED'
            with self.assertRaises(ValueError):
                flow.request(request('GetHallActs', {}))

    def test_lobby_proof_does_not_close_hall_observation(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, _ = self.flow(directory)
            (Path(directory) / 'lobby-boundary.json').write_text(json.dumps({'player_present': True}))
            self.assertFalse(flow.poll('ACCOUNT_PROMOTED'))
            self.assertEqual(flow.flow.state, 'PLAYER_PROMOTION_SENT')

    def test_periodic_server_time_uses_typed_t_milliseconds(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, sent = self.flow(directory)
            flow.request(request('RequestServerTime', {}))
            fields = decode(sent[0].payload, 'EntityMessage')
            self.assertEqual(fields['method'], {'index': rpc_index('UpdateServerTime')})
            parameters = msgpack.unpackb(fields['parameters'], raw=False)
            self.assertEqual(set(parameters), {'t'})
            self.assertIs(type(parameters['t']), int)
            self.assertGreater(parameters['t'], 1700000000000)
            with self.assertRaises(ValueError):
                flow.request(request('RequestServerTime', {'extra': 1}))

    def test_cli_keeps_unknown_open_and_serves_hall_until_deadline(self):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        out = ROOT / 'analysis/phase6a-hall-bootstrap/validation' / uuid.uuid4().hex
        process = subprocess.Popen([sys.executable, '-m', 'server.dev_gateway.server',
            '--hall-bootstrap', '--bind', '127.0.0.1', '--port', str(port), '--out', str(out),
            '--duration', '10', '--observation', '4', '--traffic-origin', 'synthetic-test'],
            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while not (out / 'events.jsonl').exists() or 'listeners_bound' not in (out / 'events.jsonl').read_text():
                if process.poll() is not None or time.monotonic() > deadline:
                    self.fail(str(process.communicate(timeout=1)))
                time.sleep(.03)
            with socket.create_connection(('127.0.0.1', port), timeout=5) as client:
                receiver, parser, sender = CompressedStream(), FrameParser(), CompressedStream()

                def receive(count):
                    frames = []
                    while len(frames) < count:
                        data = client.recv(65536)
                        self.assertTrue(data, 'gateway ended before the expected frames')
                        frames.extend(parser.feed(receiver.decode(data)))
                    return frames

                def proof(name, value):
                    tmp = out / (name + '.tmp')
                    tmp.write_text(json.dumps(value))
                    tmp.replace(out / (name + '.json'))

                fixture = json.loads((Path(__file__).with_name('fixtures') / 'phase5a_connect_server.json').read_text())
                client.sendall(bytes.fromhex(fixture['frame_hex']))
                self.assertEqual(receive(1), [Frame(2, b'\x10\x01')])
                proof('connected', CONNECTED)
                self.assertEqual(receive(1), [account_create_frame()])
                proof('created', CREATED)
                self.assertEqual(receive(1), [become_player_frame()])
                proof('promoted', PROMOTED)
                from server.dev_gateway.bootstrap import ACCOUNT_ENTITY_ID
                args = dict(auth={}, entry=0, pid='', is_new=False, sauth='', debug_key='',
                            is_audit=False, region=4, hotfix_version=0, intranet_login=False)
                login = request('TryLoginGame', args)
                login = Frame(3, login.payload.replace(PLAYER_ENTITY_ID, ACCOUNT_ENTITY_ID))
                client.sendall(sender.encode(login.encode()))
                creation, promotion = receive(2)
                self.assertEqual(promotion, player_promote_frame())
                profile = msgpack.unpackb(decode(creation.payload, 'EntityInfo')['info'], raw=False)
                self.assertEqual(profile['login_type'], 2)
                batch = [request('UnimplementedMethod', {'_': [b'background']}),
                         request('GetHallActs', {}), request('HallPing', {b'time': 1791970000000}),
                         request('RequestServerTime', {})]
                client.sendall(b''.join(sender.encode(f.encode()) for f in batch))
                activities, pong, clock = receive(3)
                self.assertEqual(activities, empty_hall_activities())
                self.assertEqual(pong, player_callback('HallPong', {'time': 1791970000000}))
                self.assertEqual(decode(clock.payload, 'EntityMessage')['method'], {'index': rpc_index('UpdateServerTime')})
                self.assertEqual(client.recv(1), b'')
            _, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0, stderr)
            run = json.loads((out / 'run.json').read_text())
            self.assertEqual(run['response_count'], 8)
            self.assertEqual(run['stop_reason'], 'hall_observation_complete')
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=5)
