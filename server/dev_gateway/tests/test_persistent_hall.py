import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from server.dev_gateway.accounts import PersistentHallExperiment
from server.dev_gateway.guest_bridge import GuestBridge, MARKER
from server.dev_gateway.protocol import decode
from server.dev_gateway.tests.test_hall import request
from server.dev_gateway.tests import test_login
from server.persistence.db import PersistenceError
from server.persistence.guests import GuestPlayer, credential_hash, initial_profile, new_credential


class FakeRepository:
    def resolve(self, credential, region):
        credential_hash(credential)
        return GuestPlayer(23, 41, region, initial_profile()), 'LOAD'


class PersistentHallTests(unittest.TestCase):
    def flow(self, directory, repository=None):
        sent = []
        flow = PersistentHallExperiment(Path(directory), lambda name, **v: v, lambda n, v: None,
            lambda frame: sent.append(frame) or frame.encode(),
            lambda frames: [sent.append(f) or f.encode() for f in frames],
            repository or FakeRepository(), new_credential())
        login = test_login.LoginTests()
        login.setUp()
        flow.request(login.frame())
        return flow, sent

    def test_original_login_and_ordered_player_pair_use_persisted_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, sent = self.flow(directory)
            self.assertFalse(flow.poll('ACCOUNT_PROMOTED'))
            self.assertEqual([f.method_index for f in sent], [3, 5])
            profile = flow.make_profile()
            self.assertEqual(profile['base_comp']['aid'], 23)
            self.assertEqual(profile['base_comp']['role_guid'], 41)
            self.assertEqual(profile['base_comp']['account'], 'msw-guest-23')
            self.assertEqual(profile['login_type'], 2)
            self.assertEqual(flow.flow.state, 'PLAYER_PROMOTION_SENT')
            self.assertEqual(flow.flow.compatibility_aid, 23)

    def test_existing_hall_callbacks_preserved_in_persistent_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            flow, sent = self.flow(directory)
            flow.poll('ACCOUNT_PROMOTED')
            for name, args in [('GetHallActs', {}), ('HallPing', {'time': 789}), ('RequestServerTime', {})]:
                self.assertFalse(flow.request(request(name, args)))
            self.assertEqual(len(sent), 5)
            self.assertEqual(decode(sent[3].payload, 'EntityMessage')['parameters'], b'\x81\xa4time\xcd\x03\x15')

    def test_database_failure_does_not_send_fixture_player(self):
        class FailedRepository:
            def resolve(self, *args):
                raise PersistenceError('database unavailable')
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(PersistenceError):
            self.flow(directory, FailedRepository())

    def test_project_association_requires_same_transport_and_hash(self):
        bridge = GuestBridge.__new__(GuestBridge)
        bridge.credential = new_credential()
        bridge.digest = credential_hash(bridge.credential)
        record = dict(deviceid='a' * 24, guest_hash=bridge.digest.hex())
        good = subprocess.CompletedProcess([], 0, (MARKER + json.dumps(record)).encode())
        with patch.object(bridge, 'adb', return_value=good):
            bridge.verify(b'a' * 24)
            with self.assertRaises(PersistenceError):
                bridge.verify(b'b' * 24)
        bad = subprocess.CompletedProcess([], 0, (MARKER + json.dumps({**record, 'guest_hash': '0' * 64})).encode())
        with patch.object(bridge, 'adb', return_value=bad), self.assertRaises(PersistenceError):
            bridge.verify(b'a' * 24)

    def test_make_profile_before_guest_resolution_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            flow = PersistentHallExperiment(Path(directory), None, None, None, None, FakeRepository(), new_credential())
            with self.assertRaises(PersistenceError):
                flow.make_profile()
