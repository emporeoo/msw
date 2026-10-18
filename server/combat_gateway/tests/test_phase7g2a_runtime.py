"""Phase 7G-2A: one match runtime, owner lanes, journal and send isolation.

New tests only. Accepted historical test files are not edited.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier, Event, Lock, Thread, get_ident
import importlib.util
import json
from pathlib import Path
import time
import unittest
from unittest.mock import patch

import msgpack

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.match_runtime import ALL, FACTION, RECIPIENT, MatchRuntime
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_movement import intent, moving_session
from server.combat_gateway.tests.test_phase7f2_attack import attack, request
from server.combat_gateway.tests.test_phase7g1_paired_end import drain, paired_gameplay
from server.combat_gateway.tests.test_selection_accept import unpack

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2a-match-runtime'


def clock(ms):
    return patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=ms * 1000000)


def paired():
    """Two real paired gateways that record exact frame bytes per recipient."""
    with patch('time.time_ns', return_value=1700000000000000000), \
            patch('time.time', return_value=1700000000):
        shared, gateways, queues, _ = paired_gameplay()
    logs = []
    for gateway in gateways:
        log = []
        gateway.send_local = (lambda name, frame, log=log:
                              log.append((name, frame.encode().hex(), unpack(frame))))
        logs.append(log)
    return shared, gateways, queues, logs


def runtime_of(gateway):
    return gateway.sessions.current.gameplay.runtime


class SchedulerTests(unittest.TestCase):
    def test_single_driver_uses_the_15hz_integer_grid(self):
        start, startup, session, hall = moving_session()
        runtime = start.runtime
        for now, frame, total in ((66, 1, 66), (133, 2, 133), (200, 3, 200), (1000, 15, 1000)):
            start.update(session, hall, now)
            self.assertEqual((runtime.loop.frame_index, runtime.total_tick), (frame, total))
            self.assertEqual((startup.current_tick, startup.total_tick), (total, total))

    def test_second_driver_at_the_same_timestamp_runs_no_second_frame(self):
        shared, gateways, _, _ = paired()
        first, second = gateways
        with clock(1000):
            first.update_gameplay()
        runtime = runtime_of(first)
        frames = runtime.frames_advanced
        journal = len(runtime.journal)
        counts = dict(runtime.phase_counts)
        with clock(1000):
            second.update_gameplay()
        self.assertIs(runtime_of(second), runtime)
        self.assertEqual(runtime.frames_advanced, frames)
        self.assertEqual(len(runtime.journal), journal)
        self.assertEqual(runtime.phase_counts, counts)
        self.assertEqual(counts['p1000'], 1)

    def test_stale_timestamp_is_a_noop_and_before_origin_is_rejected(self):
        runtime = MatchRuntime(None, 100, gold_rows=[[11, 30000, 30000, 0, 0]])
        runtime.advance_to(1100)
        self.assertEqual(runtime.advance_to(1100), 0)
        self.assertEqual(runtime.advance_to(1099), 0)
        self.assertEqual(runtime.total_tick, 1000)
        for bad in (99, -1, 100.0, True, '100'):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                runtime.advance_to(bad)

    def test_zero_one_three_and_many_due_frames(self):
        runtime = MatchRuntime(None, 0, gold_rows=[[11, 30000, 30000, 0, 0]])
        self.assertEqual(runtime.advance_to(0), 0)
        self.assertEqual(runtime.advance_to(66), 1)
        self.assertEqual(runtime.advance_to(200), 2)
        self.assertEqual(runtime.advance_to(1000), 5)
        self.assertEqual(runtime.total_tick, 1000)
        self.assertEqual(runtime.loop.dropped_frames, 7)

    def test_60s_stall_replays_five_frames_and_emits_one_sync(self):
        runtime = MatchRuntime(None, 0, gold_rows=[[11, 30000, 30000, 0, 0]])
        runtime.advance_to(66)
        replayed = runtime.advance_to(60000)
        self.assertEqual(replayed, 5)
        self.assertEqual(runtime.total_tick, 60000)
        self.assertEqual(runtime.loop.frame_index, 900)
        self.assertEqual(runtime.loop.dropped_frames, 894)
        self.assertEqual(runtime.phase_counts['p1000'], 1)
        self.assertEqual(sum(1 for _, _, name, _ in runtime.journal if name == 'NotifyTickTimeSync'), 1)
        self.assertEqual(runtime.advance_to(60000), 0)

    def test_exact_500_and_1000ms_phase_boundaries(self):
        runtime = MatchRuntime(None, 0, gold_rows=[[11, 30000, 30000, 0, 0]])
        observed = {}
        for frame in range(1, 16):
            runtime.advance_to(frame * 1000 // 15)
            observed[frame] = dict(runtime.phase_counts)
        self.assertEqual(observed[11]['p500_3'], 0)
        self.assertEqual(observed[12]['p500_3'], 1)
        self.assertEqual(observed[14]['p1000'], 0)
        self.assertEqual(observed[15]['p1000'], 1)
        self.assertEqual(runtime.lag_ms, 0)

    def test_close_is_idempotent_and_leaves_advance_inert(self):
        runtime = MatchRuntime(None, 0, gold_rows=[[11, 30000, 30000, 0, 0]])
        runtime.advance_to(1000)
        cursor, frames = runtime.drain(0)
        self.assertTrue(frames)
        runtime.close()
        runtime.close()
        self.assertTrue(runtime.closed)
        self.assertEqual(runtime.advance_to(2000), 0)
        self.assertEqual(runtime.total_tick, 1000)
        for bad in (cursor, 0, -1, 'x'):
            with self.subTest(cursor=bad), self.assertRaises(ValueError):
                runtime.drain(bad)

    def test_requeue_creates_a_fresh_runtime_lanes_and_journal(self):
        first, _, session, hall = moving_session()
        old = first.runtime
        first.update(session, hall, 1000)
        self.assertTrue(old.journal)
        session.close()
        self.assertTrue(old.closed)
        second, _, fresh_session, fresh_hall = moving_session()
        self.assertIsNot(second.runtime, old)
        self.assertIsNot(second.runtime.loop, old.loop)
        self.assertEqual(set(second.runtime.lanes), {11})
        self.assertEqual(second.runtime.journal, [])
        self.assertEqual((second.journal_cursor, second.runtime.lifecycle_cursor,
                          second.runtime.combat_cursor, second.runtime.match_end_cursor), (0, 0, 0, 0))
        second.update(fresh_session, fresh_hall, 1000)
        self.assertEqual(second.runtime.total_tick, 1000)


class JournalTests(unittest.TestCase):
    def test_scopes_do_not_duplicate_or_leak(self):
        runtime = MatchRuntime(None, 0, gold_rows=[[11, 30000, 30000, 0, 0]])
        runtime._append(ALL, 'all', None)
        runtime._append(FACTION(1), 'f1', None)
        runtime._append(FACTION(2), 'f2', None)
        runtime._append(RECIPIENT(11), 'r11', None)
        runtime._append(RECIPIENT(16), 'r16', None)
        cursor, one = runtime.drain(0, 1, 11)
        self.assertEqual([name for name, _ in one], ['all', 'f1', 'r11'])
        _, two = runtime.drain(0, 2, 16)
        self.assertEqual([name for name, _ in two], ['all', 'f2', 'r16'])
        _, anonymous = runtime.drain(0)
        self.assertEqual([name for name, _ in anonymous], ['all'])
        self.assertEqual(runtime.drain(cursor, 1, 11)[1], [])
        with self.assertRaises(ValueError):
            runtime.drain(cursor + 1, 1, 11)

    def test_single_session_frames_match_the_sealed_prechange_bytes(self):
        module = load_golden()
        sealed = json.loads((PHASE / 'checkpoints/prechange/traces.json').read_text())
        for name in ('single_intro', 'single_movement_collision', 'single_lifecycle',
                     'single_damage', 'single_attack_kill', 'single_surrender_shutdown',
                     'single_stall_catchup', 'single_timer_boundaries'):
            with self.subTest(scenario=name):
                if name in ('single_surrender_shutdown', 'single_stall_catchup'):
                    from .economy_oracle import assert_scenario
                    assert_scenario(self, name, sealed['scenarios'][name]['sessions'])
                    continue
                sessions = replay(module, name)
                expected = sealed['scenarios'][name]['sessions'][0]['frames']
                self.assertTrue(expected)
                self.assertEqual(sessions[0]['frames'], expected)

    def test_paired_frames_match_the_sealed_prechange_bytes(self):
        module = load_golden()
        sealed = json.loads((PHASE / 'checkpoints/prechange/traces.json').read_text())
        for name in ('paired_movement_order_forward', 'paired_movement_order_reverse',
                     'paired_concurrent_drivers', 'paired_lost_hall_shutdown'):
            with self.subTest(scenario=name):
                if name == 'paired_lost_hall_shutdown':
                    from .economy_oracle import assert_scenario
                    assert_scenario(self, name, sealed['scenarios'][name]['sessions'])
                    continue
                sessions = replay(module, name)
                for index, expected in enumerate(sealed['scenarios'][name]['sessions']):
                    self.assertTrue(expected['frames'])
                    self.assertEqual(sessions[index]['frames'], expected['frames'])


def load_golden():
    spec = importlib.util.spec_from_file_location('phase7g2a_golden', PHASE / 'golden_replay.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replay(module, name):
    scenario = dict(module.SCENARIOS)[name]
    recorder = module.Recorder()
    times = module.frozen_time()
    with times[0], times[1], times[2]:
        scenario(recorder)
    return recorder.sessions


class OverTests(unittest.TestCase):
    def test_over_freezes_lanes_lifecycle_phases_and_sync(self):
        start, startup, session, hall = moving_session()
        start.update(session, hall, 428000)
        start.receive(request(11, 1, 511), session, hall)
        start.update(session, hall, 434000)
        runtime = start.runtime
        self.assertEqual((runtime.over_tick, runtime.total_tick), (434000, 434000))
        position = (start.movement.x, start.movement.z)
        counts = dict(runtime.phase_counts)
        calls = []
        with patch.object(startup.world.combat, 'advance', wraps=startup.world.combat.advance) as advance, \
                patch.object(startup.world.lifecycle, 'advance',
                             wraps=startup.world.lifecycle.advance) as lifecycle:
            frames = start.update(session, hall, 436000)
            self.assertFalse(advance.call_args_list)
            self.assertFalse(lifecycle.call_args_list)
        self.assertFalse(frames)
        self.assertEqual((start.movement.x, start.movement.z), position)
        self.assertEqual(runtime.total_tick, 434000)
        self.assertEqual(runtime.phase_counts, counts)
        self.assertEqual(session.state, 'OVER')

    def test_shutdown_deadline_completes_after_the_socket_closes(self):
        start, startup, session, hall = moving_session()
        hall.player_entity_id = session.entity_id
        hall.reply = lambda *a, **kw: None
        from server.dev_gateway.match_results import MatchResults
        hall.match_results = MatchResults(hall)
        hall.match_results.loaded(session.allocation)
        from server.combat_gateway.gateway import CombatGateway
        gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                lambda *a: None, stage='move')
        gateway.sessions.current = session
        gateway.stop_reason = 'gameplay_active'
        gateway.send_local = lambda *a: None
        runtime = start.runtime
        start.match_end.advance(428000)
        start.receive(request(11, 1, 511), session, hall)
        with clock(434000):
            gateway.update_gameplay()
        end = gateway.ending
        gateway.disconnect('client_closed')
        self.assertTrue(runtime.closed)
        self.assertFalse(end.closed)
        with clock(437000):
            gateway.poll()
        self.assertTrue(end.closed)
        self.assertEqual(end.shutdown_count, 1)
        self.assertEqual(hall.match_results.state, 'FINISHED')


class OwnershipTests(unittest.TestCase):
    def test_lanes_are_keyed_by_unit_guid_and_stepped_in_order(self):
        start, startup, session, hall = moving_session()
        runtime = start.runtime
        self.assertEqual(list(runtime.lanes), [11])
        other = Movement(16, 6, 0., 0., 36)
        other.receive(intent(unit=unit_ref(16), data=[0, 0]), 0)
        runtime.register_lane(other, 2, wall_origin=0)
        self.assertEqual(sorted(runtime.lanes), [11, 16])
        start.movement.receive(intent(data=[0, 0]), 0)
        start.update(session, hall, 1000)
        self.assertGreater(start.movement.x, -495.)
        self.assertGreater(other.x, 0.)
        self.assertEqual(runtime.lanes[16].faction, 2)

    def test_recipient_scope_is_not_shared_between_two_humans(self):
        shared, gateways, _, logs = paired()
        first, second = gateways
        with clock(1000):
            first.update_gameplay()
        with clock(1000):
            second.update_gameplay()
        first_layers = [values for name, _, values in logs[0] if name == 'NotifySetParentTile']
        second_layers = [values for name, _, values in logs[1] if name == 'NotifySetParentTile']
        self.assertEqual(first_layers, [])
        self.assertEqual(second_layers, [])
        runtime = runtime_of(first)
        _, mine = runtime.drain(0, 1, 11)
        _, theirs = runtime.drain(0, 1, 12)
        self.assertTrue(mine)
        self.assertEqual([n for n, _ in mine], [n for n, _ in theirs])
        # Only match-global output and this unit's own lane output may reach it.
        self.assertTrue(all(name in ('NotifyTickTimeSync', 'NotifyPosToAllList')
                            for name, _ in mine))
        _, other = runtime.drain(0, 2, 16)
        self.assertEqual([n for n, _ in other], ['NotifyTickTimeSync'])

    def test_disconnected_peer_lane_is_gone_and_survivor_keeps_advancing(self):
        shared, gateways, _, _ = paired()
        first, second = gateways
        runtime = runtime_of(first)
        self.assertEqual(sorted(runtime.lanes), [11, 12])
        shared.disconnect_gateway(first, first.sessions.current)
        self.assertEqual(sorted(runtime.lanes), [12])
        with clock(1000):
            second.update_gameplay()
        self.assertEqual(runtime.total_tick, 1000)
        self.assertEqual(runtime.phase_counts['p1000'], 1)
        self.assertFalse(runtime.closed)

    def test_layer_frame_carries_the_match_frame_position(self):
        """A lane's layer notification carries its position at the match frame.

        The old code fired each session's layer transition from that session's
        own poll, so a position written between the two polls appeared in the
        peer's frame. With one match clock the transition happens at the match
        frame; a later out-of-band write cannot change an already-generated
        frame. This is the one deliberate, documented paired difference.
        """
        from server.combat_gateway.tests.test_peer_layers import playing_pair
        from server.combat_gateway.tests.test_selection_accept import unpack as values
        shared, gateways = playing_pair()
        first, second = gateways
        first_movement = first.sessions.current.gameplay.movement
        second_movement = second.sessions.current.gameplay.movement
        first_movement.x = first_movement.mapper.x = -469.
        first_movement.z = first_movement.mapper.z = -490.
        at_match_frame = (second_movement.x, second_movement.z)
        first.sessions.current.gameplay.update(first.sessions.current, first.hall, 1000)
        second_movement.x = second_movement.mapper.x = -459.
        second_movement.z = second_movement.mapper.z = -485.
        frames = second.sessions.current.gameplay.update(second.sessions.current, second.hall, 1000)
        own = next(frame for name, frame in frames if name == 'NotifySetParentTile'
                   and values(frame)[0] == msgpack.ExtType(43, b'12'))
        self.assertEqual(values(own)[2:4], list(at_match_frame))
        self.assertEqual(values(own)[1], 3)

    def test_generated_frame_bytes_cannot_change_after_a_position_update(self):
        """A frame already in the journal is immutable (owner condition 3)."""
        from server.combat_gateway.tests.test_peer_layers import playing_pair
        shared, gateways = playing_pair()
        first = gateways[0]
        session = first.sessions.current
        runtime = session.gameplay.runtime
        session.gameplay.update(session, first.hall, 1000)
        journal = [(index, scope, name, frame.encode().hex())
                   for index, scope, name, frame in runtime.journal]
        self.assertTrue(any(name == 'NotifySetParentTile' for _, _, name, _ in journal))
        cursor, drained = runtime.drain(0, 1, 11)
        self.assertTrue(drained)
        for gateway in gateways:
            movement = gateway.sessions.current.gameplay.movement
            movement.x = movement.mapper.x = 123.0
            movement.z = movement.mapper.z = -456.0
        self.assertEqual([(index, scope, name, frame.encode().hex())
                          for index, scope, name, frame in runtime.journal], journal)
        self.assertEqual(runtime.drain(cursor, 1, 11), (cursor, []))
        _, replay = runtime.drain(0, 1, 11)
        self.assertEqual([frame.encode().hex() for _, frame in replay],
                         [frame.encode().hex() for _, frame in drained])
        session.gameplay.update(session, first.hall, 2000)
        later = [(index, scope, name, frame.encode().hex())
                 for index, scope, name, frame in runtime.journal]
        self.assertEqual(later[:len(journal)], journal)

    def test_frame_path_does_not_use_the_legacy_lifecycle_helper(self):
        shared, gateways, _, _ = paired()
        def forbidden(*args, **kwargs):
            raise AssertionError('frame path used PairedMatch.update_lifecycle')
        shared.update_lifecycle = forbidden
        with clock(1000):
            gateways[0].update_gameplay()
        self.assertEqual(runtime_of(gateways[0]).total_tick, 1000)

    def test_legacy_lifecycle_helper_still_advances_a_direct_caller(self):
        shared, gateways, _, _ = paired()
        engine = shared.combat
        tick = engine.tick
        shared.update_lifecycle(tick + 66, [dict(h) for h in gateways[0].sessions.current.startup.world.heroes])
        self.assertEqual(engine.tick, tick + 66)


class SendIsolationTests(unittest.TestCase):
    def test_flush_sends_outside_the_paired_lock(self):
        shared, gateways, _, _ = paired()
        first, second = gateways
        observed = []

        def send(name, frame):
            observed.append((shared.lock._is_owned(), name))
        second.send_local = send
        from server.combat_gateway.hero_select import notify_frame
        shared.sent(first, 'NotifyPosToAllList', notify_frame([[11, 0, [0, 0, 1], 1, 0]], 12))
        shared.flush(second)
        self.assertEqual(observed, [(False, 'NotifyPosToAllList')])

    def test_blocking_send_holds_no_simulation_lock(self):
        shared, gateways, _, _ = paired()
        first, second = gateways
        runtime = runtime_of(first)
        entered, release = Event(), Event()

        def blocking(name, frame):
            entered.set()
            self.assertFalse(shared.lock._is_owned())
            self.assertFalse(runtime.lock._is_owned())
            release.wait(5)
        second.send_local = blocking
        from server.combat_gateway.hero_select import notify_frame
        shared.sent(first, 'NotifyPosToAllList', notify_frame([[11, 0, [0, 0, 1], 1, 0]], 12))
        result = {}

        def probe():
            result['paired'] = shared.lock.acquire(timeout=2)
            if result['paired']:
                shared.lock.release()
            result['runtime'] = runtime.lock.acquire(timeout=2)
            if result['runtime']:
                runtime.lock.release()
        sender = Thread(target=lambda: shared.flush(second))
        sender.start()
        self.assertTrue(entered.wait(5))
        thread = Thread(target=probe)
        thread.start()
        thread.join(5)
        release.set()
        sender.join(10)
        self.assertEqual(result, dict(paired=True, runtime=True))

    def test_update_sends_after_releasing_every_lock(self):
        shared, gateways, _, _ = paired()
        first = gateways[0]
        runtime = runtime_of(first)
        observed = []

        def send(name, frame):
            observed.append((shared.lock._is_owned(), runtime.lock._is_owned()))
        first.send_local = send
        with clock(1000):
            first.update_gameplay()
        self.assertTrue(observed)
        self.assertTrue(all(not paired and not match for paired, match in observed))

    def test_flush_preserves_order_and_the_backlog_policy(self):
        shared, gateways, _, logs = paired()
        first, second = gateways
        second.sessions.current.gameplay = type('Gameplay', (), dict(loop=object()))()
        from server.combat_gateway.hero_select import notify_frame
        for index in range(3):
            shared.sent(first, 'NotifyPosToAllList', notify_frame([[11, index, [0, 0, 1], index, 0]], 12))
        shared.flush(second)
        self.assertEqual([values[0][0][1] for _, _, values in logs[1]], [0, 1, 2])
        for _ in range(257):
            shared.sent(first, 'NotifyPosToAllList', notify_frame([[11, 0, [0, 0, 1], 0, 0]], 12))
        self.assertIn(second.hall.player_entity_id, shared.failed)
        with self.assertRaises(ValueError):
            shared.flush(second)

    def test_match_end_ending_is_written_by_the_owner_inbox(self):
        shared, gateways, queues, _ = paired()
        first, second = gateways
        for gateway in gateways:
            with clock(428000):
                gateway.update_gameplay()
        session = first.sessions.current
        session.gameplay.receive(request(11, 1, 511), session, first.hall)
        session2 = second.sessions.current
        session2.gameplay.receive(request(12, True, 512), session2, second.hall)
        with clock(435000):
            first.update_gameplay()
        end = first.ending
        self.assertTrue(end.is_gameover)
        self.assertIsNone(second.ending)
        drain(queues)
        self.assertIs(second.ending, end)

    def test_movement_input_is_applied_under_the_match_lock(self):
        start, startup, session, hall = moving_session()
        combat = startup.world.combat
        movement = start.movement
        original = movement.receive
        seen = []

        def guarded(frame, now_ms):
            seen.append(combat.lock._is_owned())
            return original(frame, now_ms)
        movement.receive = guarded
        start.receive(intent(data=[0, 0]), session, hall)
        self.assertEqual(seen, [True])


class RaceTests(unittest.TestCase):
    def journal(self, runtime):
        return [(index, scope, name, frame.encode().hex())
                for index, scope, name, frame in runtime.journal]

    def test_concurrent_drivers_reproduce_the_single_driver_journal(self):
        shared_a, gateways_a, _, _ = paired()
        with clock(1000):
            for gateway in gateways_a:
                gateway.update_gameplay()
        expected = self.journal(runtime_of(gateways_a[0]))

        shared_b, gateways_b, _, _ = paired()
        barrier = Barrier(2)

        def drive(gateway):
            barrier.wait()
            with clock(1000):
                gateway.update_gameplay()
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(drive, gateways_b))
        self.assertEqual(self.journal(runtime_of(gateways_b[0])), expected)

    def test_two_clients_poll_while_input_and_teardown_race(self):
        shared, gateways, queues, _ = paired()
        first, second = gateways
        runtime = runtime_of(first)
        guard = Lock()
        errors = []

        def drive(gateway):
            try:
                for now in range(66, 2000, 66):
                    with clock(now):
                        gateway.update_gameplay()
            except Exception as error:  # pragma: no cover - reported below
                with guard:
                    errors.append(error)

        def input_loop():
            session = first.sessions.current
            try:
                for index in range(20):
                    session.gameplay.receive(
                        intent(unit=unit_ref(11), data=[index * 100, 0]), session, first.hall)
            except Exception as error:  # pragma: no cover - reported below
                with guard:
                    errors.append(error)

        threads = [Thread(target=drive, args=(gateway,)) for gateway in gateways]
        threads.append(Thread(target=input_loop))
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(20)
        self.assertFalse(errors)
        self.assertEqual(runtime.frames_advanced, 29)
        self.assertEqual(runtime.total_tick, 1933)
        drain(queues)

    def test_departed_hall_callbacks_are_exactly_once_and_never_awaited(self):
        shared, gateways, queues, _ = paired()
        first, second = gateways
        for gateway in gateways:
            with clock(428000):
                gateway.update_gameplay()
        shared.disconnect_hall(first.hall)
        first.close()
        queues[0].clear()
        session = second.sessions.current
        session.gameplay.receive(request(12, 1, 511), session, second.hall)
        releases = []
        original = shared.release_ended_match

        def release():
            releases.append(1)
            return original()
        shared.release_ended_match = release
        for now in (434000, 437000):
            with clock(now):
                second.update_gameplay()
            drain(queues)
        self.assertEqual(len(releases), 1)
        self.assertFalse(shared.combat or shared.building_entities)
        self.assertFalse(shared.post(first.hall.player_entity_id, lambda: None))


if __name__ == '__main__':
    unittest.main()
