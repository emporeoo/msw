"""Codex continuation tooling guards; these tests never contact a device."""
import importlib.util
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Event
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
CONT = PHASE / 'continuation'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def temporary():
    parent = PHASE / 'private/continuation'
    parent.mkdir(exist_ok=True)
    folder = TemporaryDirectory(dir=parent)
    assert Path(folder.name).resolve().is_relative_to(parent.resolve())
    return folder


class SupersessionGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = temporary()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.runner = load('rescoped_runner_test', PHASE / 'run_tests_rescoped.py')
        record = json.loads((CONT / 'test_supersession.json').read_text())
        paths = ['analysis/phase7g2b-economy-leveling/continuation/owner_approval.json',
                 'analysis/phase7g2b-economy-leveling/continuation/test_supersession.json',
                 'analysis/phase7g2b-economy-leveling/RESCOPE.md',
                 'analysis/phase7g2b-economy-leveling/LOGIN_UNBLOCK_PLAN.md']
        paths += list(record['targets'])
        paths += [row['original_path'] for row in record['targets'].values()]
        for name in paths:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def test_exact_approved_pair_is_accepted(self):
        self.assertEqual(set(self.runner.phase_targets(self.root)), self.runner.TARGETS)

    def test_extra_declared_target_is_rejected_even_with_a_plausible_hash(self):
        path = self.root / 'analysis/phase7g2b-economy-leveling/continuation/test_supersession.json'
        record = json.loads(path.read_text())
        record['targets']['server/combat_gateway/tests/test_sync.py'] = next(iter(record['targets'].values()))
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, 'pinned record changed'):
            self.runner.phase_targets(self.root)

    def test_original_test_tampering_is_rejected(self):
        path = self.root / 'analysis/phase7g2b-economy-leveling/historical/test_phase7g1_match_end_pre_rescope.py'
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'historical test original changed'):
            self.runner.phase_targets(self.root)

    def test_current_test_tampering_is_rejected(self):
        path = self.root / 'server/combat_gateway/tests/test_phase7g2a_runtime.py'
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'approved current test changed'):
            self.runner.phase_targets(self.root)

    def test_missing_decision_record_fails_closed(self):
        (self.root / 'analysis/phase7g2b-economy-leveling/continuation/test_supersession.json').unlink()
        with self.assertRaises(FileNotFoundError):
            self.runner.phase_targets(self.root)

    def test_runner_restores_a_documented_inherited_mock_only_after_its_test(self):
        original = time.monotonic_ns
        with patch.object(time, 'monotonic_ns', return_value=1716000000):
            self.assertTrue(self.runner.restore_fixture_clock(next(iter(self.runner.KNOWN_CLOCK_LEAKS)), original))
            self.assertIs(time.monotonic_ns, original)

    def test_unexpected_clock_mutation_is_not_silently_allowed(self):
        original = time.monotonic_ns
        with patch.object(time, 'monotonic_ns', return_value=0):
            with self.assertRaisesRegex(ValueError, 'unexpected process-global clock mutation'):
                self.runner.restore_fixture_clock('unapproved.test', original)


class GuestProofGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = temporary()
        self.addCleanup(self.temp.cleanup)
        self.private = Path(self.temp.name)
        self.run = self.private / 'fresh-run'
        self.run.mkdir()
        (self.run / 'live_response.json').write_text('{}')
        self.module = load('guest_proofs_test', CONT / 'guest_proofs.py')
        self.guard = patch.object(self.module, 'PRIVATE', self.private)
        self.guard.start()
        self.addCleanup(self.guard.stop)
        self.epoch = 'a' * 32
        installed = dict(event='observer_installed', run_tag='PHASE5D_20261014_A',
                         become_player_index=1487976255, recv_salt='0')
        self.log = '\n'.join(['PHASE7G2B_EPOCH ' + self.epoch,
            "PHASE5C_BUILD class='AccountAvatar' class_index=1222445948 recv_salt='0' registry=[] init_code=8f000006",
            'PHASE5D_JSON ' + json.dumps(installed),
            'PHASE5C_STATE after_connect_reply status=5 con_type=1 compressor=True encrypted=False received_seq=0 registry=[] account_present=False player_present=False login_step=3 stage=0',
            "PHASE5C_CONNECTED class_index=1222445948 class_name='AccountAvatar' registry_empty=True received_seq=0"])

    def test_fresh_connected_runtime_proof_can_release_only_the_connected_step(self):
        result = self.module.derive(self.run, self.log, self.epoch)
        self.assertEqual(set(result), {'connected'})
        self.assertEqual(result['connected']['received_seq'], 0)

    def test_player_creation_does_not_replace_the_account_creation_proof(self):
        (self.run / 'live_create_entity.json').write_text('{}')
        (self.run / 'live_become_player.json').write_text('{}')
        rows = [dict(event='account_created', class_name='AccountAvatar', registry=[self.module.ACCOUNT]),
                dict(event='login_enter', account_is_entity=True, received_seq=2, entity_id='account'),
                dict(event='original_callback_completed', entity_id='account'),
                dict(event='login_inputs', sdk_uid_empty=True, sdk_uin_empty=True, sdk_session_empty=True,
                     auth_uid_empty=True, auth_token_empty=True),
                dict(event='account_created', class_name='PlayerAvatar', registry=[self.module.ACCOUNT, 'player'])]
        log = self.log + '\n' + '\n'.join('PHASE5D_JSON ' + json.dumps(dict(
            row, run_tag='PHASE5D_20261014_A')) for row in rows)
        log += '\nPHASE5_LOGIN_SUCCESS_JSON ' + json.dumps(dict(event='event_player_login_completed',
            online=True, player_present=True, auth_uid_present=False))
        log += '\nPHASE5_LOGIN_SUCCESS_JSON ' + json.dumps(dict(event='hall_start_completed'))
        result = self.module.derive(self.run, log, self.epoch)
        self.assertEqual(set(result), {'connected', 'created', 'promoted', 'guest-online'})
        self.assertEqual(result['created']['class_name'], 'AccountAvatar')

    def test_invalid_account_registry_still_fails_after_player_filter(self):
        (self.run / 'live_create_entity.json').write_text('{}')
        row = dict(event='account_created', class_name='AccountAvatar', registry=['unexpected'],
                   run_tag='PHASE5D_20261014_A')
        with self.assertRaisesRegex(ValueError, 'unexpected created account registry'):
            self.module.derive(self.run, self.log + '\nPHASE5D_JSON ' + json.dumps(row), self.epoch)

    def test_stale_epoch_and_newer_different_epoch_are_rejected(self):
        self.assertEqual(self.module.derive(self.run, self.log, 'b' * 32), {})
        self.assertEqual(self.module.derive(self.run, self.log + '\nPHASE7G2B_EPOCH ' + 'c' * 32,
                                           self.epoch), {})

    def test_wrong_root_and_stopped_gateway_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'proof root'):
            self.module.derive(self.private.parent / 'wrong-run', self.log, self.epoch)
        (self.run / 'run.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'gateway already stopped'):
            self.module.derive(self.run, self.log, self.epoch)

    def test_no_reply_or_missing_runtime_marker_does_not_release_creation(self):
        (self.run / 'live_response.json').unlink()
        self.assertEqual(self.module.derive(self.run, self.log, self.epoch), {})
        (self.run / 'live_response.json').write_text('{}')
        self.assertEqual(self.module.derive(self.run, self.log.replace('registry_empty=True',
                                                                    'registry_empty=False'), self.epoch), {})

    def test_present_sdk_identity_stops_instead_of_selecting_or_injecting_one(self):
        row = dict(event='login_inputs', run_tag='PHASE5D_20261014_A', sdk_uid_empty=False,
                   sdk_uin_empty=True, sdk_session_empty=True, auth_uid_empty=True, auth_token_empty=True)
        with self.assertRaisesRegex(ValueError, 'identity is present'):
            self.module.derive(self.run, self.log + '\nPHASE5D_JSON ' + json.dumps(row), self.epoch)


class CaptureIsolationTests(unittest.TestCase):
    def test_blocked_adb_capture_does_not_block_gateway_poll_or_match_advancement(self):
        module = load('live_driver_test', CONT / 'live_driver.py')
        from server.combat_gateway.tests.test_phase7g2b_economy import economy_session, drive
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 38000)
        entered, release = Event(), Event()

        def blocked(folder, label):
            entered.set()
            if not release.wait(5):
                raise ValueError('test capture release timeout')

        with temporary() as folder:
            worker = module.CaptureWorker(Path(folder), blocked)
            gateway = module.ProofGateway('127.0.0.1', 0, hall, lambda *a, **k: None,
                lambda *a, **k: None, 'move', mode='economy', folder=Path(folder),
                worker=worker, watcher=None)
            gateway.sessions.current = session
            try:
                with patch.object(module.CombatGateway, 'poll', return_value=None):
                    gateway.poll()
                    self.assertTrue(entered.wait(2))
                    start.update(session, hall, 39000)
                    gateway.poll()
                    self.assertEqual(combat.heroes[11].gold, 303)
                    self.assertEqual(gateway.milestones, ['before-salary', 'first-salary'])
                    self.assertFalse(release.is_set())
            finally:
                release.set()
                worker.close()
            self.assertTrue(all(result['captured'] for result in worker.results))


if __name__ == '__main__':
    unittest.main()
