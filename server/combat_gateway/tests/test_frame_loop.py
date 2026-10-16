from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, get_ident
import unittest
from unittest.mock import patch

from server.combat_gateway.frame_loop import FrameLoop
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_movement import moving_session
from server.dev_gateway.capture import EvidenceWriter
from server.dev_gateway import server as hall_server


class FrameLoopTests(unittest.TestCase):
    def test_capture_snapshot_cost_is_bounded_without_losing_events(self):
        saves, emitted = [], []
        def emit(name, **values):
            event = dict(event=name, **values)
            emitted.append(event)
            return event
        gateway = CombatGateway('127.0.0.1', 0, None, emit,
                                lambda name, value: saves.append(deepcopy(value)))
        gateway.stop_reason = 'gameplay_active'
        with patch('server.combat_gateway.gateway.time.monotonic', side_effect=(i / 1000 for i in range(100001))):
            for i in range(100001):
                gateway.event('combat_response', index=i)
        gateway.event('combat_protocol_or_transport_error', error='debug context')
        gateway.close()
        self.assertEqual(len(emitted), 100002)
        self.assertEqual(len(gateway.records), 256)
        self.assertEqual(len(saves), 13)
        self.assertTrue(all(len(s['records']) <= 256 for s in saves))
        self.assertEqual(saves[-1]['event_count'], 100002)
        self.assertEqual(saves[-1]['records'][-1]['error'], 'debug context')
        self.assertEqual(saves[-1]['complete_event_log'], 'events.jsonl')

    def test_gameplay_snapshot_cadence_and_frames_independent_of_capture_history(self):
        outputs = []
        for prior_events in (0, 10000):
            start, _, session, hall = moving_session()
            saves, frames = [], []
            gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                    lambda name, value: saves.append((name, deepcopy(value))))
            gateway.sessions.current = session
            gateway.stop_reason = 'gameplay_active'
            with patch('server.combat_gateway.gateway.time.monotonic', return_value=0):
                for _ in range(prior_events):
                    gateway.event('old_capture')
            start.wall_start_ms = 123000
            gateway.send = lambda name, frame: frames.append((name, frame.encode()))
            for tick in range(10, 5010, 10):
                with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=tick * 1000000), \
                        patch('server.combat_gateway.gateway.time.monotonic', return_value=tick / 1000):
                    gateway.update_gameplay()
            states = [v for n, v in saves if n == 'gameplay.json']
            self.assertEqual(len(states), 5)
            self.assertTrue(all(b['total_tick'] - a['total_tick'] >= 1000 for a, b in zip(states, states[1:])))
            gateway.disconnect('test_cleanup')
            self.assertEqual(saves[-1][1]['total_tick'], 5000)
            self.assertEqual(len(frames), 6)
            outputs.append(frames)
        self.assertEqual(outputs[0], outputs[1])

    def test_evidence_worker_preserves_order_values_and_flushes_on_close(self):
        caller = get_ident()
        serialization_threads = []
        dumps = json.dumps
        def serialize(*args, **kwargs):
            serialization_threads.append(get_ident())
            return dumps(*args, **kwargs)
        with TemporaryDirectory() as folder, patch('server.dev_gateway.capture.print'), \
                patch('server.dev_gateway.capture.json.dumps', side_effect=serialize):
            writer = EvidenceWriter(Path(folder))
            for i in range(2000):
                writer.event(dict(index=i))
            value = dict(position=[1, 2])
            writer.save('gameplay.json', value)
            value['position'][0] = 999
            writer.event(dict(event='crash_context'))
            writer.close()
            records = [json.loads(line) for line in (Path(folder) / 'events.jsonl').read_text().splitlines()]
            self.assertEqual([r['index'] for r in records[:-1]], list(range(2000)))
            self.assertEqual(records[-1], dict(event='crash_context'))
            self.assertEqual(json.loads((Path(folder) / 'gameplay.json').read_text()), dict(position=[1, 2]))
            self.assertFalse(writer.worker.is_alive())
            self.assertTrue(serialization_threads)
            self.assertNotIn(caller, serialization_threads)

    def test_slow_evidence_worker_has_bounded_backlog_without_blocking_frames(self):
        entered, release = Event(), Event()
        dumps = json.dumps
        def serialize(*args, **kwargs):
            entered.set()
            if not release.wait(5):
                raise TimeoutError('test did not release writer')
            return dumps(*args, **kwargs)
        with TemporaryDirectory() as folder, patch('server.dev_gateway.capture.print'), \
                patch('server.dev_gateway.capture.json.dumps', side_effect=serialize):
            writer = EvidenceWriter(Path(folder))
            try:
                writer.event(dict(index=0))
                self.assertTrue(entered.wait(2))
                for i in range(4096):
                    writer.event(dict(index=i + 1))
                with self.assertRaisesRegex(RuntimeError, 'backlog'):
                    writer.event(dict(index=4097))
                self.assertEqual(FrameLoop(0).advance(1000), [67, 67, 66, 67, 67])
            finally:
                release.set()
                writer.close()

    def test_evidence_write_failure_reported_on_shutdown(self):
        with TemporaryDirectory() as folder, patch('server.dev_gateway.capture.json.dumps', side_effect=OSError('disk full')):
            writer = EvidenceWriter(Path(folder))
            writer.event(dict(event='failure'))
            with self.assertRaisesRegex(RuntimeError, 'writer failed'):
                writer.close()
            self.assertFalse(writer.worker.is_alive())

    def test_gateway_flushes_worker_and_closes_listeners_even_if_capture_fails(self):
        for fail in (False, True):
            with self.subTest(fail=fail), TemporaryDirectory() as folder, patch('server.dev_gateway.capture.print'):
                writers, gateways = [], []
                def writer(out):
                    value = EvidenceWriter(out)
                    writers.append(value)
                    return value
                def factory(hall, emit, save):
                    value = CombatGateway('127.0.0.1', 0, hall, emit, save)
                    gateways.append(value)
                    return value
                dumps = json.dumps
                with patch('server.dev_gateway.server.EvidenceWriter', side_effect=writer), \
                        patch('server.dev_gateway.capture.json.dumps', side_effect=OSError('disk full') if fail else dumps):
                    args = ('127.0.0.1', 0, Path(folder) / 'run', .01, 1, 'synthetic-test')
                    if fail:
                        with self.assertRaisesRegex(RuntimeError, 'writer failed'):
                            hall_server.run(*args, combat_factory=factory)
                    else:
                        hall_server.run(*args, combat_factory=factory)
                self.assertFalse(writers[0].worker.is_alive())
                self.assertIsNone(gateways[0].tcp)
                if not fail:
                    out = Path(folder) / 'run'
                    records = [json.loads(line) for line in (out / 'events.jsonl').read_text().splitlines()]
                    self.assertEqual(records[-1]['event'], 'stopped')
                    self.assertEqual(json.loads((out / 'run.json').read_text())['stop_reason'], 'duration_expired')

    def test_default_15hz_ms_cadence_without_drift(self):
        loop = FrameLoop(10000)
        self.assertEqual(loop.advance(10065), [])
        self.assertEqual(loop.advance(10066), [66])
        self.assertEqual(loop.advance(10133), [67])
        self.assertEqual(sum(loop.advance(11000)), 334)
        self.assertEqual((loop.frame_index, loop.total_tick), (15, 1000))
        self.assertEqual(loop.dropped_frames, 8)
        self.assertEqual(loop.advance(11000), [])
        self.assertEqual(sum(loop.advance(70000)), 334)
        self.assertEqual((loop.frame_index, loop.total_tick), (900, 60000))
        self.assertEqual(loop.dropped_frames, 888)

    def test_clock_regression_rejected(self):
        loop = FrameLoop(100)
        for now in (99, 100.0, True):
            with self.assertRaises(ValueError): loop.advance(now)
        loop.advance(1000)
        with self.assertRaises(ValueError): loop.advance(999)

    def test_playing_ticks_and_recurring_sync_after_post_start_only(self):
        _, _, startup, session, hall = pregame_session()
        session.gameplay = start = GameplayStart()
        with self.assertRaises(ValueError): start.start_loop(session, hall, 100)
        start.release(session, hall)
        start.post_start(session, hall)
        start.loaded(session, hall)
        start.start_loop(session, hall, 100)
        self.assertEqual(start.update(session, hall, 165), [])
        self.assertEqual(len(start.update(session, hall, 1100)), 1)
        self.assertEqual((startup.current_tick, startup.total_tick), (1000, 1000))
        self.assertEqual(len(startup.world.heroes), 10)
        with self.assertRaises(ValueError): start.start_loop(session, hall, 1100)
        session.close()
        self.assertIsNone(start.loop)
