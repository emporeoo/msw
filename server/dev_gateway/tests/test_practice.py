import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import msgpack

from server.dev_gateway.activities import rpc_index
from server.dev_gateway.bootstrap import account_create_frame
from server.dev_gateway.framing import Frame, FrameParser
from server.dev_gateway.player import PLAYER_ENTITY_ID, player_create_frame, player_promote_frame
from server.dev_gateway.practice import CATALOGUE, PracticeExperiment, PracticeSessions, decode_practice_request
from server.dev_gateway import server
from server.dev_gateway.promotion import become_player_frame
from server.dev_gateway.protocol import decode
from server.dev_gateway.tests.test_hall import request
from server.dev_gateway.tests import test_login
from server.dev_gateway.tests.test_persistent_hall import FakeRepository
from server.dev_gateway.transport import CompressedStream
from server.persistence.db import PersistenceError
from server.persistence.guests import GuestPlayer, initial_profile, new_credential


class PracticeTests(unittest.TestCase):
    def experiment(self, path):
        sent, events, saved = [], [], {}
        flow = PracticeExperiment(Path(path), lambda event, **v: events.append((event, v)) or v,
            lambda name, value: saved.update({name: value}),
            lambda f: sent.append(f) or f.encode(),
            lambda frames: [sent.append(f) or f.encode() for f in frames], FakeRepository(), new_credential())
        login = test_login.LoginTests()
        login.setUp()
        flow.request(login.frame())
        flow.poll('ACCOUNT_PROMOTED')
        return flow, sent, events, saved

    def test_exact_request_indices_and_schema(self):
        self.assertEqual(rpc_index('StartLocalGame'), 351309359)
        self.assertEqual(rpc_index('LeaveCombatGame'), 1376388969)
        frame = request('StartLocalGame', {})
        self.assertEqual(frame.method_index, 3)
        fields = decode(frame.payload, 'EntityMessage')
        self.assertEqual(fields['id'], PLAYER_ENTITY_ID)
        self.assertEqual(fields['parameters'], b'\x80')
        self.assertEqual(decode_practice_request(frame), ('StartLocalGame', {}))

    def test_binary_parameter_keys_from_active_client(self):
        self.assertEqual(decode_practice_request(request('LeaveCombatGame', {b'is_play_again': False})),
                         ('LeaveCombatGame', {'is_play_again': False}))

    def test_wrong_gate_target_and_unknown_method_are_unanswered(self):
        frame = request('StartLocalGame', {})
        self.assertIsNone(decode_practice_request(Frame(5, frame.payload)))
        self.assertIsNone(decode_practice_request(Frame(3, frame.payload.replace(PLAYER_ENTITY_ID, b'OTHERPLAYER1'))))
        self.assertIsNone(decode_practice_request(request('RequestMatch', {})))

    def test_unreported_mode_is_rejected_instead_of_assumed(self):
        for values in ({'match_id': 301}, {'match_id': 999}, {'_': []}, []):
            with self.subTest(values=values), self.assertRaises(ValueError):
                decode_practice_request(request('StartLocalGame', values))

    def test_invalid_teardown_parameters(self):
        for values in ({}, {'is_play_again': 0}, {'is_play_again': 'false'}, {'is_play_again': False, 'mode': 301}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                decode_practice_request(request('LeaveCombatGame', values))

    def test_source_catalogue_is_unique_and_not_ownership(self):
        self.assertEqual(len(CATALOGUE['open_heroes']), 91)
        self.assertEqual(len(set(CATALOGUE['open_heroes'])), 91)
        self.assertTrue(all(type(n) is int for n in CATALOGUE['open_heroes']))
        self.assertFalse(CATALOGUE['ownership_granted'])

    def test_profile_uses_persisted_identity_without_mutation(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, _, _ = self.experiment(path)
            original = copy.deepcopy(flow.player.profile)
            profile = flow.make_profile()
            self.assertEqual(profile['base_comp']['aid'], 23)
            self.assertEqual(profile['base_comp']['role_guid'], 41)
            self.assertEqual(profile['base_comp']['region'], 4)
            self.assertEqual(profile['hero_comp'], {})
            self.assertEqual(profile['open_heroes'], CATALOGUE['open_heroes'])
            profile['open_heroes'].clear()
            self.assertEqual(flow.player.profile, original)
            self.assertEqual(len(CATALOGUE['open_heroes']), 91)
            fields = decode(sent[0].payload, 'EntityInfo')
            accepted = msgpack.unpackb(fields['info'], raw=False)
            self.assertEqual(accepted['hero_comp'], {})
            self.assertEqual(accepted['open_heroes'], CATALOGUE['open_heroes'])

    def test_notification_creates_ephemeral_session_without_response(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, events, saved = self.experiment(path)
            count = len(sent)
            flow.request(request('StartLocalGame', {}))
            self.assertEqual(len(sent), count)
            self.assertEqual(flow.practice.current.role_guid, 41)
            self.assertEqual(flow.practice.current.state, 'LOCAL_REPORTED')
            self.assertFalse(saved['practice_session.json']['mode_reported_by_rpc'])
            self.assertFalse(events[-1][1]['response_sent'])
            self.assertEqual(flow.player.profile, initial_profile())

    def test_duplicate_start_preserves_session_id(self):
        sessions = PracticeSessions()
        player = GuestPlayer(2, 2, 4, initial_profile())
        first = sessions.start(player)
        self.assertIs(sessions.start(player), first)
        self.assertEqual(sessions.generation, 1)

    def test_player_membership_is_enforced(self):
        sessions = PracticeSessions()
        sessions.start(GuestPlayer(2, 2, 4, initial_profile()))
        other = GuestPlayer(3, 3, 4, initial_profile())
        with self.assertRaises(ValueError):
            sessions.start(other)
        with self.assertRaises(ValueError):
            sessions.leave(other)
        self.assertEqual(sessions.current.role_guid, 2)

    def test_leave_is_idempotent_and_restart_is_new_generation(self):
        sessions = PracticeSessions()
        player = GuestPlayer(2, 2, 4, initial_profile())
        first = sessions.start(player)
        sessions.leave(player)
        sessions.leave(player)
        second = sessions.start(player)
        self.assertEqual(second.session_id, first.session_id + 1)

    def test_teardown_and_disconnect_clear_session(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, _, saved = self.experiment(path)
            flow.request(request('StartLocalGame', {}))
            flow.request(request('LeaveCombatGame', {'is_play_again': False}))
            self.assertIsNone(flow.practice.current)
            self.assertEqual(len(sent), 2)
            flow.request(request('StartLocalGame', {}))
            flow.close()
            self.assertIsNone(flow.practice.current)
            self.assertEqual(saved['practice_session.json']['cleanup'], 'connection_closed')

    def test_hall_responses_remain_coherent_during_local_practice(self):
        with tempfile.TemporaryDirectory() as path:
            flow, sent, _, _ = self.experiment(path)
            flow.request(request('StartLocalGame', {}))
            for name, params in [('HallPing', {'time': 123}), ('GetHallActs', {}), ('RequestServerTime', {})]:
                flow.request(request(name, params))
            self.assertEqual(len(sent), 5)
            self.assertEqual(flow.practice.current.role_guid, 41)

    def test_bootstrap_and_hall_preserve_one_zlib_stream(self):
        with tempfile.TemporaryDirectory() as path:
            flow, _, _, _ = self.experiment(path)
            frames = [Frame(2, b'\x10\x01'), account_create_frame(), become_player_frame(),
                      player_create_frame(flow.make_profile()), player_promote_frame()]
            writer = CompressedStream()
            wire = b''.join(writer.encode(f.encode()) for f in frames)
            for split in range(len(wire) + 1):
                reader, parser = CompressedStream(), FrameParser()
                received = parser.feed(reader.decode(wire[:split])) + parser.feed(reader.decode(wire[split:]))
                self.assertEqual(received, frames)

    def test_unresolved_guest_cannot_supply_practice_profile(self):
        with tempfile.TemporaryDirectory() as path:
            flow = PracticeExperiment(Path(path), None, None, None, None, FakeRepository(), new_credential())
            with self.assertRaises(PersistenceError):
                flow.make_profile()

    def cli(self, observation):
        return ['gateway', '--bind', '127.0.0.1', '--practice', '--project-guest-device', 'test-device',
                '--observation', str(observation), '--out',
                str(server.ROOT / 'analysis/phase6c-practice/private/test-cli')]

    def test_practice_requires_persisted_guest(self):
        with patch('sys.argv', ['gateway', '--bind', '127.0.0.1', '--out', 'unused', '--practice']), \
                self.assertRaises(SystemExit) as error:
            server.main()
        self.assertEqual(error.exception.code, 2)

    def test_longer_practice_window_remains_bounded(self):
        with patch('server.persistence.db.database_url', return_value='test-dsn'), \
                patch('server.persistence.db.migrate'), patch('server.dev_gateway.guest_bridge.GuestBridge'), \
                patch.object(server, 'run', return_value=0) as run, patch('sys.argv', self.cli(900)):
            self.assertEqual(server.main(), 0)
            self.assertEqual(run.call_args.args[4], 900)
            self.assertTrue(run.call_args.args[-1])

    def test_excessive_practice_window_is_rejected(self):
        with patch('server.persistence.db.database_url', return_value='test-dsn'), \
                patch('server.persistence.db.migrate'), patch('server.dev_gateway.guest_bridge.GuestBridge'), \
                patch.object(server, 'run') as run, patch('sys.argv', self.cli(901)), \
                self.assertRaises(SystemExit) as error:
            server.main()
        self.assertEqual(error.exception.code, 2)
        run.assert_not_called()
