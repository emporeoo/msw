import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import msgpack

from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_loading_boundary import progress
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.framing import Frame

MAIN = msgpack.ExtType(43, b'11')


def intent(action=1, data=None, unit=MAIN, auto_cast=False, custom=None, private=None):
    return progress([unit, action, [3448, 0] if data is None and action == 1 else data,
                     auto_cast, custom, True, private, 489])


def moving_session():
    _, _, startup, session, hall = pregame_session()
    session.gameplay = start = GameplayStart()
    start.release(session, hall)
    start.post_start(session, hall)
    start.loaded(session, hall)
    start.start_loop(session, hall, 0, movement=True)
    return start, startup, session, hall


class MovementTests(unittest.TestCase):
    def test_elapsed_frames_are_drained_before_new_input(self):
        start, _, session, hall = moving_session()
        gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                lambda *args: None, stage='move')
        gateway.sessions.current = session
        gateway.stop_reason = 'gameplay_active'
        gateway.transport = SimpleNamespace(feed=lambda data: [intent(data=[0, 0])])
        sent = []
        gateway.send = lambda name, frame: sent.append((name, unpack(frame)))
        sock = SimpleNamespace(recv=lambda size: b'input')
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=1000000000):
            gateway.handle(None, sock, 'combat_client')
        positions = [v[0][0][2] for name, v in sent if name == 'NotifyPosToAllList']
        self.assertEqual(positions, [[-4950, -5190, 1]])
        self.assertEqual(start.loop.dropped_frames, 10)
        self.assertEqual(start.movement.input_count, 1)
        self.assertEqual(start.movement.x, -495.0)
        start.update(session, hall, 1100)
        self.assertAlmostEqual(start.movement.x, -492.624)

    def test_real_captured_input_decodes_without_positions_ticks_or_sequence(self):
        root = Path(__file__).resolve().parents[3]
        record = json.loads((root / 'analysis/phase7c8-sync/first_gameplay_input.json').read_text())
        _, _, _, session, _ = pregame_session()
        movement = Movement.create(session)
        self.assertEqual((movement.unit_guid, movement.actor_guid, movement.speed), (11, 1, 36.0))
        for i, packet in enumerate(record['packets']):
            raw = bytes.fromhex(packet['plain_frame_hex'])
            result = movement.receive(Frame(int.from_bytes(raw[4:6], 'little'), raw[6:]), i * 33)
            self.assertEqual(result['unit_guid'], 11)
            self.assertIsNone(result['wire_sequence'])
        self.assertEqual(movement.input_count, 14)
        self.assertIsNone(movement.direction)
        self.assertEqual((movement.x, movement.z), (-495.0, -519.0))

    def test_server_owned_speed_and_full_snapshot_encoding(self):
        movement = Movement(11, 1, -495, -519, 36)
        movement.receive(intent(data=[0, 0]), 0)
        frame = movement.update(1000, 1000, 1234000)
        self.assertEqual(unpack(frame), [[[11, 0, [-4590, -5190, 1], 1234000, 0]], 12])
        self.assertEqual((movement.x, movement.z), (-459.0, -519.0))
        movement.receive(intent(action=2), 1001)
        self.assertIsNone(unpack(movement.update(66, 1067, 1234066))[0][0][1])
        self.assertEqual(movement.x, -459.0)

    def test_duplicate_and_repeated_hold_do_not_apply_extra_distance(self):
        movement = Movement(11, 1, 0, 0, 36)
        first = movement.receive(intent(data=[0, 0]), 0)
        second = movement.receive(intent(data=[0, 0]), 0)
        self.assertFalse(first['repeated_intent'])
        self.assertTrue(second['repeated_intent'])
        self.assertEqual((movement.x, movement.z), (0, 0))
        movement.update(100, 100, 100)
        self.assertAlmostEqual(movement.x, 3.6)
        movement.receive(intent(action=2), 101)
        self.assertTrue(movement.receive(intent(action=2), 101)['repeated_intent'])

    def test_lost_release_safety_timeout(self):
        movement = Movement(11, 1, 0, 0, 36)
        movement.receive(intent(data=[0, 0]), 0)
        movement.update(100, 2000, 2000)
        self.assertEqual(movement.direction, 0)
        movement.update(100, 2001, 2001)
        self.assertIsNone(movement.direction)
        self.assertAlmostEqual(movement.x, 3.6)

    def test_wrong_actor_bad_fields_and_teleport_attempts_rejected(self):
        movement = Movement(11, 1, 0, 0, 36)
        for frame in (intent(unit=msgpack.ExtType(43, b'12')), intent(unit=b'11'),
                      intent(action=True), intent(data=[True, 0]), intent(data=[999999, 0]),
                      intent(data=[float('nan'), 0]), intent(action=3),
                      intent(data=[1, 0, 10, 10]), intent(action=2, data=[0, 1])):
            with self.subTest(frame=frame):
                with self.assertRaises(ValueError): movement.receive(frame, 0)
        self.assertEqual(movement.input_count, 0)
        self.assertEqual((movement.x, movement.z), (0, 0))

    def test_source_legitimate_unsupported_actions_leave_movement_unchanged(self):
        movement = Movement(11, 1, 0, 0, 36)
        movement.receive(intent(data=[0, 0]), 100)
        before = copy.deepcopy(vars(movement))
        packets = [intent(action=3, data=[1, 12]),
                   intent(action=3, data=[1001, 2, -49500, -51900], auto_cast=True,
                          custom={b'btn_info': {b'down_time': 80, b'move_length': 30, b'spell_dir_idx': -1}},
                          private={b'act_gather_spl': True}),
                   intent(action=4, data=[1057900, 1057900, 0, 0]),
                   intent(action=5, data=[1001, b'spl1', 1, False]),
                   intent(action=6, data=[b'atk1', None]),
                   intent(action=7, data=157), intent(action=8, data=[.5, -.5]),
                   intent(action=9, auto_cast=None), progress([MAIN, 9, None, None, 489]),
                   intent(data=[3448, 100])]
        for packet in packets:
            with self.subTest(packet=packet):
                result = movement.receive(packet, 500)
                self.assertFalse(result['applied'])
                self.assertIn(result['ignored_reason'], ('unsupported_action', 'turn_limited_movement'))
                self.assertEqual(vars(movement), before)

    def test_null_unit_resend_ignored_without_refreshing_movement(self):
        movement = Movement(11, 1, 0, 0, 36)
        movement.receive(intent(), 100)
        before = copy.deepcopy(vars(movement))
        for packet in (intent(unit=None), intent(action=2, unit=None),
                       intent(action=3, data=[1, 12], unit=None)):
            result = movement.receive(packet, 500)
            self.assertEqual(result['ignored_reason'], 'null_unit_resend')
            self.assertFalse(result['applied'])
            self.assertEqual(vars(movement), before)

    def test_malformed_unsupported_inputs_and_dangerous_metadata_rejected(self):
        movement = Movement(11, 1, 0, 0, 36)
        for packet in (intent(action=0), intent(action=10), intent(action=3, data=[]),
                       intent(action=4, data=[1, 2]), intent(action=5, data=[1, 2, 999, False]),
                       intent(action=7, data=float('nan')), intent(action=7, data=9999999),
                       intent(action=8, data=[float('inf'), 0]), intent(action=8, data=[True, 0]),
                       intent(action=8, data=[0]), intent(action=9, data=[0]),
                       intent(action=3, data=[1, 12], custom={'position': [10, 20]}),
                       intent(action=3, data=[1, 12], private={'speed': 999}),
                       intent(unit=None, data=[999999, 0]), intent(action=3, data=[1, 12], auto_cast=1),
                       progress([MAIN, 3, [1, 12], False, None, 1, None, 489])):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                movement.receive(packet, 500)
        self.assertEqual(movement.input_count, 0)

    def test_unsupported_and_null_inputs_still_require_current_owner_session(self):
        for packet in (intent(action=3, data=[1, 12]), intent(unit=None),
                       intent(action=3, data=[1, 12], unit=msgpack.ExtType(43, b'12'))):
            start, _, session, hall = moving_session()
            with self.assertRaises(ValueError):
                start.receive(packet, copy.copy(session), hall)
            if packet == intent(action=3, data=[1, 12], unit=msgpack.ExtType(43, b'12')):
                with self.assertRaises(ValueError):
                    start.receive(packet, session, hall)
            hall.allocations.current = None
            with self.assertRaises(ValueError):
                start.receive(packet, session, hall)

    def test_unsupported_controls_do_not_disconnect_combat(self):
        start, _, session, hall = moving_session()
        gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                lambda *args: None, stage='move')
        gateway.sessions.current = session
        gateway.stop_reason = 'gameplay_active'
        packets = [intent(action=3, data=[1, 12]), intent(action=4, data=[1, 2, 0, 0]),
                   intent(action=5, data=[1, b'spl1', 1, False]), intent(action=6, data=[b'atk1', None]),
                   intent(action=7, data=157), intent(action=8, data=[.5, -.5]),
                   intent(action=9, auto_cast=None), intent(unit=None), intent(data=[0, 10])]
        gateway.transport = SimpleNamespace(feed=lambda data: packets)
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=0):
            gateway.handle(None, SimpleNamespace(recv=lambda size: b'controls'), 'combat_client')
        self.assertIs(gateway.sessions.current, session)
        self.assertEqual(session.state, 'PLAYING')
        self.assertEqual(start.movement.input_count, 0)
        self.assertEqual(len([e for e in gateway.records if e['event'] == 'gameplay_request']), len(packets))
        self.assertTrue(all(e['request']['applied'] is False for e in gateway.records if e['event'] == 'gameplay_request'))

    def test_bad_input_still_disconnects_only_combat(self):
        for packet in (intent(data=[999999, 0]), intent(action=3, data=[1, 12], unit=b'11')):
            _, _, session, hall = moving_session()
            closed = []
            gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                    lambda *args: None, stage='move')
            gateway.sessions.current = session
            gateway.stop_reason = 'gameplay_active'
            gateway.selector = SimpleNamespace(unregister=lambda sock: None)
            gateway.client = SimpleNamespace(close=lambda: closed.append(True))
            gateway.transport = SimpleNamespace(feed=lambda data: [packet])
            with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=0):
                gateway.handle(None, SimpleNamespace(recv=lambda size: b'bad'), 'combat_client')
            self.assertEqual(closed, [True])
            self.assertIsNone(gateway.sessions.current)

    def test_wrong_or_stale_session_rejected_before_input(self):
        start, _, session, hall = moving_session()
        with self.assertRaises(ValueError): start.receive(intent(), copy.copy(session), hall)
        hall.allocations.current = None
        with self.assertRaises(ValueError): start.receive(intent(), session, hall)
        self.assertEqual(start.movement.input_count, 0)

    def test_full_state_frames_progress_monotonically_and_do_not_simulate_other_units(self):
        start, startup, session, hall = moving_session()
        before = copy.deepcopy(startup.world.snapshot())
        start.movement.receive(intent(data=[0, 0]), 0)
        with patch('psycopg.connect', side_effect=AssertionError('gameplay must not use SQL')):
            frames = [frame for n in range(1, 16)
                      for frame in start.update(session, hall, n*1000//15)]
        movement = [unpack(f) for n, f in frames if n == 'NotifyPosToAllList']
        self.assertEqual(len(movement), 15)
        self.assertEqual([m[0][0][0] for m in movement], [11] * 15)
        wall_times = [m[0][0][3] for m in movement]
        self.assertEqual(len(set(wall_times)), 15)
        self.assertEqual(wall_times[-1] - wall_times[0], 934)
        self.assertEqual(startup.world.snapshot(), before)
        self.assertEqual(startup.total_tick, 1000)

    def test_disconnect_discards_movement_and_scheduled_work(self):
        start, _, session, hall = moving_session()
        movement = start.movement
        movement.receive(intent(), 0)
        session.close()
        self.assertIsNone(start.movement)
        self.assertIsNone(start.loop)
        self.assertIsNone(movement.direction)
        self.assertEqual(movement.speed, 0)

    def test_scheduled_frame_failure_closes_only_combat_session(self):
        for failure in ('send', 'owner'):
            with self.subTest(failure=failure):
                start, _, session, hall = moving_session()
                closed = []
                gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                        lambda *args: None, stage='move')
                gateway.sessions.current = session
                gateway.stop_reason, gateway.stop_at = 'gameplay_active', float('inf')
                gateway.selector = SimpleNamespace(unregister=lambda sock: None)
                gateway.client = SimpleNamespace(close=lambda: closed.append(True))
                if failure == 'send':
                    def send(name, frame):
                        raise ConnectionResetError('client vanished between selects')
                    gateway.send = send
                else:
                    hall.allocations.current = None
                with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=1000000000):
                    self.assertIsNone(gateway.poll())
                self.assertEqual(closed, [True])
                self.assertIsNone(gateway.sessions.current)
                self.assertIsNone(start.loop)
                self.assertEqual(gateway.records[-1]['reason'], 'protocol_or_transport_error')
                self.assertIsNone(gateway.poll())

    def test_snapshot_negative_scaling_and_stopped_zero_orientation(self):
        movement = Movement(11, 1, -1.29, -2.38, 36)
        self.assertEqual(unpack(movement.update(66, 66, 1000)),
                         [[[11, None, [-12, -23, 1], 1000, 0]], 12])
