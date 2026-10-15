import json
from pathlib import Path
import selectors
import socket
import tempfile
import time
import unittest
from unittest.mock import patch
import zlib

import msgpack

from server.dev_gateway.activities import rpc_index
from server.dev_gateway.allocation import Allocations, CombatEndpoint
from server.dev_gateway.combat_capture import CombatCapture
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.match_experiment import (STAGES, MatchExperiment, combat_game_start, match_success,
                                                 request_match_result)
from server.dev_gateway.matchmaking import MatchRequests, decode_match_request
from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.protocol import bytes_field, decode
from server.dev_gateway.room import MODES, Teams
from server.dev_gateway import server
from server.dev_gateway.tests.test_hall import request
from server.dev_gateway.tests import test_login
from server.dev_gateway.tests.test_persistent_hall import FakeRepository
from server.dev_gateway.transport import CompressedStream
from server.persistence.guests import GuestPlayer, initial_profile, new_credential

GUID = PLAYER_ENTITY_ID.hex()
ARGS = {'version': 'm1', 'combat_setting': {'can_watch': False, 'can_play_local': True}, 'match_setting': {}}
ENDPOINT = CombatEndpoint(1, '127.0.0.1', 22105)


def params(frame):
    return msgpack.unpackb(decode(frame.payload, 'EntityMessage')['parameters'], raw=False)


def method(frame):
    return decode(frame.payload, 'EntityMessage')['method']['index']


def player():
    return GuestPlayer(23, 41, 4, initial_profile())


class MatchDecodingTests(unittest.TestCase):
    def test_source_rpc_indices(self):
        expected = {'team_CreateTeam': 1200695837, 'team_EnterTeamResult': 1576973610,
                    'RequestMatch': 336729417, 'RequestMatchResult': 1228862504, 'MatchSuccess': 1680144567,
                    'ConfirmMatch': 254487820, 'ConfirmMatchResult': 185209989, 'CombatGameStart': 2032088632,
                    'CancelMatch': 1648225356, 'CancelMatchResult': 100285952}
        self.assertEqual({n: rpc_index(n) for n in expected}, expected)

    def test_request_match_binary_keys_from_active_client(self):
        frame = request('RequestMatch', {b'match_id': 6, b'match_args': {b'version': b'm1',
                        b'combat_setting': {b'can_watch': False, b'can_play_local': True}, b'match_setting': {}}})
        self.assertEqual(decode_match_request(frame), ('RequestMatch', {'match_id': 6, 'match_args': ARGS}))

    def test_create_confirm_cancel_leave_shapes(self):
        self.assertEqual(decode_match_request(request('team_CreateTeam', {'mode_id': 121, 'invite_list': []})),
                         ('team_CreateTeam', {'mode_id': 121, 'invite_list': []}))
        self.assertEqual(decode_match_request(request('ConfirmMatch', {'map': 'abc'})), ('ConfirmMatch', {'map': 'abc'}))
        self.assertEqual(decode_match_request(request('CancelMatch', {})), ('CancelMatch', {}))
        self.assertEqual(decode_match_request(request('team_LeaveTeam', {'group_guid': 'g'})),
                         ('team_LeaveTeam', {'group_guid': 'g'}))

    def test_malformed_requests_are_rejected(self):
        bad = [('RequestMatch', {'match_id': 6}), ('RequestMatch', {'match_id': '6', 'match_args': ARGS}),
               ('RequestMatch', {'match_id': 6, 'match_args': {}}), ('team_CreateTeam', {'mode_id': 121}),
               ('team_CreateTeam', {'mode_id': '121', 'invite_list': []}), ('ConfirmMatch', {'map': 7}),
               ('CancelMatch', {'x': 1}), ('RequestMatch', [6])]
        for name, values in bad:
            with self.subTest(name=name, values=values), self.assertRaises(ValueError):
                decode_match_request(request(name, values))

    def test_other_targets_and_methods_are_not_match_requests(self):
        frame = request('RequestMatch', {'match_id': 6, 'match_args': ARGS})
        self.assertIsNone(decode_match_request(Frame(5, frame.payload)))
        self.assertIsNone(decode_match_request(Frame(3, frame.payload.replace(PLAYER_ENTITY_ID, b'OTHERPLAYER1'))))
        self.assertIsNone(decode_match_request(request('StartLocalGame', {})))


class MatchStateTests(unittest.TestCase):
    def test_team_is_one_human_vs_computer_only(self):
        teams = Teams()
        team = teams.create(player(), GUID, 121, [])
        self.assertEqual((team.match_id, team.faction_count, team.faction_size, team.is_room), (6, 1, 5, False))
        packed = team.pack()
        self.assertEqual(packed['leader_guid'], GUID)
        self.assertEqual([(m['guid'], m['slot'], m['is_robot'], m['role_guid']) for m in packed['member_list']],
                         [(GUID, 0, False, 41)])
        self.assertIs(teams.create(player(), GUID, 121, []), team)
        for mode, invites in ((110, []), (131, []), (121, ['friend'])):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                Teams().create(player(), GUID, mode, invites)
        with self.assertRaises(ValueError):
            teams.create(player(), 'other', 121, [])
        self.assertEqual(set(MODES), {121, 122, 123})

    def test_request_idempotency_mode_validation_and_cancel(self):
        team = Teams().create(player(), GUID, 121, [])
        requests = MatchRequests()
        with self.assertRaises(ValueError):
            requests.request(team, GUID, 13, ARGS)
        with self.assertRaises(ValueError):
            requests.request(None, GUID, 6, ARGS)
        first, new = requests.request(team, GUID, 6, ARGS)
        again, repeated = requests.request(team, GUID, 6, ARGS)
        self.assertTrue(new)
        self.assertFalse(repeated)
        self.assertIs(first, again)
        self.assertEqual(requests.cancel(GUID).state, 'CANCELLED')
        self.assertIsNone(requests.cancel(GUID))
        second, new = requests.request(team, GUID, 6, ARGS)
        self.assertTrue(new)
        self.assertEqual(second.request_id, 2)

    def test_allocation_membership_confirm_and_handoff(self):
        team = Teams().create(player(), GUID, 121, [])
        requests = MatchRequests()
        requests.request(team, GUID, 6, ARGS)
        allocations = Allocations(ENDPOINT)
        allocation = allocations.allocate(requests.matched(), team)
        self.assertEqual(allocation.humans, [GUID])
        info = allocation.confirm_info()
        self.assertEqual(info[1], [])
        self.assertEqual(set(info[0][0]), {'guid', 'group_guid', 'icon', 'frame', 'is_robot', 'confirmed', 'confirm_delay'})
        with self.assertRaises(ValueError):
            allocations.handed_off()
        with self.assertRaises(ValueError):
            allocation.confirm(GUID, 'wrong-map')
        with self.assertRaises(ValueError):
            allocation.confirm('other', allocation.map_guid)
        self.assertTrue(allocation.confirm(GUID, allocation.map_guid))
        self.assertEqual(allocations.handed_off().state, 'HANDED_OFF')
        with self.assertRaises(ValueError):
            allocations.allocate(requests.current, team)

    def test_endpoint_validation_and_combat_info(self):
        self.assertEqual(ENDPOINT.combat_info(), {'subid': 1, 'gate_ip': '127.0.0.1', 'gate_port': 22105})
        self.assertEqual(ENDPOINT.combat_name, 'game_1')
        for args in ((0, '127.0.0.1', 1), (1, 'host', 1), (1, '127.0.0.1', 0), ('1', '127.0.0.1', 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                CombatEndpoint(*args)


class MatchEncodingTests(unittest.TestCase):
    def test_typed_client_stub_parameters(self):
        team = Teams().create(player(), GUID, 121, [])
        requests = MatchRequests()
        request_state, _ = requests.request(team, GUID, 6, ARGS)
        frame = request_match_result(request_state)
        self.assertEqual(frame.method_index, 5)
        self.assertEqual(method(frame), rpc_index('RequestMatchResult'))
        self.assertEqual(params(frame), {'ret': 0, 'match_id': 6, 'leader_guid': GUID, 'err_msg': '',
            'estimated_time': 0, 'need_match': True, 'need_confirm': True, 'params': {}})
        allocation = Allocations(ENDPOINT).allocate(requests.matched(), team)
        success = params(match_success(allocation))
        self.assertEqual(set(success), {'map_guid', 'start_tick', 'confirm_info'})
        self.assertEqual(success['confirm_info'][0][0]['guid'], GUID)
        start = combat_game_start(allocation)
        self.assertEqual(method(start), rpc_index('CombatGameStart'))
        raw = decode(start.payload, 'EntityMessage')['parameters']
        # Client unpack(encoding='utf-8'): keys are msgpack str -> unicode; gate_ip is bin -> Python 2 str.
        self.assertEqual(msgpack.unpackb(raw, raw=False), {'combat_info': {'subid': 1, 'gate_ip': b'127.0.0.1', 'gate_port': 22105}})
        self.assertIn(b'\xc4\x09127.0.0.1', raw)
        self.assertNotIn(b'\xc4', raw.replace(b'\xc4\x09127.0.0.1', b''))
        self.assertEqual(Frame(5, start.payload).encode(), start.encode())
        # Every other match callback keeps the proven msgpack str encoding.
        self.assertNotIn(b'\xc4', decode(match_success(allocation).payload, 'EntityMessage')['parameters'])


class MatchFlowTests(unittest.TestCase):
    def experiment(self, path, stage='handoff'):
        sent, events, saved = [], [], {}
        klass = type('Configured', (MatchExperiment,), dict(stage=stage, endpoint=ENDPOINT))
        flow = klass(Path(path), lambda event, **v: events.append((event, v)) or v,
                     lambda name, value: saved.update({name: value}),
                     lambda f: sent.append(f) or f.encode(),
                     lambda frames: [sent.append(f) or f.encode() for f in frames], FakeRepository(), new_credential())
        login = test_login.LoginTests()
        login.setUp()
        flow.request(login.frame())
        flow.poll('ACCOUNT_PROMOTED')
        sent.clear()
        return flow, sent, events, saved

    def run_flow(self, flow):
        flow.request(request('team_CreateTeam', {'mode_id': 121, 'invite_list': []}))
        flow.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
        map_guid = flow.allocations.current.map_guid if flow.allocations.current else 'none'
        flow.request(request('ConfirmMatch', {'map': map_guid}))

    def test_full_handoff_order(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, _, saved = self.experiment(path)
            self.run_flow(flow)
            names = ['team_EnterTeamResult', 'RequestMatchResult', 'MatchSuccess', 'ConfirmMatchResult', 'CombatGameStart']
            self.assertEqual([method(f) for f in sent], [rpc_index(n) for n in names])
            self.assertEqual(saved['match_state.json']['allocation']['state'], 'HANDED_OFF')
            self.assertFalse(saved['match_state.json']['persisted'])
            flow.close()
            self.assertIsNone(flow.teams.current)
            self.assertIsNone(flow.allocations.current)

    def test_each_stage_limits_responses(self):
        counts = dict(passive=0, team=1, request=2, confirm=4, handoff=5)
        for stage in STAGES:
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as path:
                flow, sent, _, _ = self.experiment(path, stage)
                if stage == 'request':
                    flow.request(request('team_CreateTeam', {'mode_id': 121, 'invite_list': []}))
                    flow.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
                else:
                    self.run_flow(flow)
                self.assertEqual(len(sent), counts[stage])

    def test_duplicate_request_cancel_and_leave(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, _, _ = self.experiment(path, 'request')
            flow.request(request('team_CreateTeam', {'mode_id': 121, 'invite_list': []}))
            flow.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
            flow.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
            flow.request(request('CancelMatch', {}))
            group = flow.teams.current.guid
            flow.request(request('team_LeaveTeam', {'group_guid': group}))
            self.assertEqual([method(f) for f in sent], [rpc_index(n) for n in (
                'team_EnterTeamResult', 'RequestMatchResult', 'RequestMatchResult', 'CancelMatchResult',
                'team_LeaveTeamResult')])
            self.assertIsNone(flow.teams.current)

    def test_hall_responses_continue_and_share_zlib_stream(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, _, _ = self.experiment(path)
            flow.request(request('HallPing', {'time': 5}))
            self.run_flow(flow)
            flow.request(request('RequestServerTime', {}))
            self.assertEqual(len(sent), 7)
            writer = CompressedStream()
            wire = b''.join(writer.encode(f.encode()) for f in sent)
            for split in range(0, len(wire) + 1, 7):
                reader, parser = CompressedStream(), FrameParser()
                received = parser.feed(reader.decode(wire[:split])) + parser.feed(reader.decode(wire[split:]))
                self.assertEqual(received, sent)

    def test_profile_and_persistence_are_not_changed_by_match(self):
        with tempfile.TemporaryDirectory() as path:
            flow, _, _, _ = self.experiment(path)
            before = json.dumps(flow.player.profile, sort_keys=True)
            self.run_flow(flow)
            self.assertEqual(json.dumps(flow.player.profile, sort_keys=True), before)


class CombatCaptureTests(unittest.TestCase):
    def test_passive_capture_records_probe_and_first_frame_without_reply(self):
        events, saved = [], {}
        capture = CombatCapture('127.0.0.1', 0, lambda e, **v: events.append(e) or dict(event=e, **v),
                                lambda name, value: saved.update({name: value}))
        selector = selectors.DefaultSelector()
        capture.open(selector)
        port_tcp = capture.tcp.getsockname()[1]
        port_udp = capture.udp.getsockname()[1]
        # ConnectServerRequest: type=2 NEW_CONNECTION, deviceid=3, entityid=4, authmsg=5, dstn=6.
        connect = b'\x10\x00' + bytes_field(3, b'a' * 24) + \
            bytes_field(4, PLAYER_ENTITY_ID) + bytes_field(5, b'udid') + bytes_field(6, b'game_1')
        frame = Frame(2, connect)
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.sendto(b'\x01' + bytes(21), ('127.0.0.1', port_udp))
        tcp = socket.create_connection(('127.0.0.1', port_tcp))
        compressor = zlib.compressobj(level=-1, wbits=12, memLevel=5)
        tcp.sendall(frame.encode() + compressor.compress(Frame(3, b'\x1a\x00').encode()) + compressor.flush(zlib.Z_SYNC_FLUSH))
        parsed, deadline = False, time.monotonic() + 5
        while time.monotonic() < deadline and len([e for e in events if e == 'combat_frame']) < 2:
            for key, _ in selector.select(0.1):
                parsed = capture.handle(selector, key.fileobj, key.data) or parsed
        tcp.settimeout(0.2)
        with self.assertRaises(socket.timeout):
            tcp.recv(1)
        self.assertTrue(parsed)
        self.assertEqual(saved['first_combat_packet.json']['event'], 'combat_udp_packet')
        self.assertTrue(saved['first_combat_packet.json']['expected_kcp_probe'])
        decoded = saved['first_combat_frame.json']['decoded']
        self.assertEqual(decoded['dstn'], {'hex': b'game_1'.hex()})
        self.assertEqual(decoded['entityid'], {'hex': PLAYER_ENTITY_ID.hex()})
        frames = [r for r in saved['combat_capture.json']['records'] if r['event'] == 'combat_frame']
        self.assertEqual([f['method_index'] for f in frames], [2, 3])
        self.assertEqual(saved['combat_capture.json']['replies_sent'], 0)
        udp.close()
        tcp.close()
        capture.close()
        selector.close()


class MatchCliTests(unittest.TestCase):
    def cli(self, *extra):
        return ['gateway', '--bind', '127.0.0.1', '--project-guest-device', '127.0.0.1:16384',
                '--out', str(server.ROOT / 'analysis/phase7a-match-handoff/private/test-cli'), *extra]

    def test_match_stage_selects_practice_profile_and_combat_port(self):
        with patch('server.persistence.db.database_url', return_value='test-dsn'), \
                patch('server.persistence.db.migrate'), patch('server.dev_gateway.guest_bridge.GuestBridge'), \
                patch.object(server, 'run', return_value=0) as run, \
                patch('sys.argv', self.cli('--match-stage', 'handoff', '--observation', '900')):
            self.assertEqual(server.main(), 0)
        self.assertTrue(run.call_args.args[-1])
        self.assertEqual(run.call_args.args[4], 900)
        self.assertEqual(run.call_args.kwargs['match'], ('handoff', 22105))

    def test_combat_port_must_differ_and_out_root_is_phase7a(self):
        with patch('sys.argv', self.cli('--match-stage', 'team', '--combat-port', '22104')), \
                self.assertRaises(SystemExit):
            server.main()
        bad = ['gateway', '--bind', '127.0.0.1', '--project-guest-device', 'x', '--match-stage', 'team',
               '--out', str(server.ROOT / 'analysis/phase6c-practice/private/test-cli')]
        with patch('server.persistence.db.database_url', return_value='test-dsn'), \
                patch('server.persistence.db.migrate'), patch('server.dev_gateway.guest_bridge.GuestBridge'), \
                patch.object(server, 'run') as run, patch('sys.argv', bad), self.assertRaises(SystemExit):
            server.main()
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
