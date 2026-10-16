import unittest
from types import SimpleNamespace
from unittest.mock import patch

from server.combat_gateway.collision import StaticMapper
from server.combat_gateway.fountain import Fountain
from server.combat_gateway.frame_loop import FrameLoop
from server.combat_gateway.movement import Movement
from server.combat_gateway.replication import PositionSender
from server.combat_gateway.tests.test_collision import grid
from server.combat_gateway.tests.test_movement import intent, moving_session
from server.combat_gateway.tests.test_selection_accept import unpack


class ReplicationTests(unittest.TestCase):
    def test_first_snapshot_then_stopped_silence_including_changed_position(self):
        sender = PositionSender()
        self.assertEqual(unpack(sender.update(11, -1.29, -2.38, None, 100)),
                         [[[11, None, [-12, -23, 1], 100, 0]], 12])
        self.assertIsNone(sender.update(11, 10, 20, None, 200))
        self.assertEqual(sender.sent, 1)

    def test_move_held_at_wall_stop_and_next_idle(self):
        sender = PositionSender()
        for heading in (None, 0, 0, None):
            self.assertIsNotNone(sender.update(11, 50, 50, heading, sender.sent+1))
        self.assertIsNone(sender.update(11, 50, 50, None, 5))
        self.assertEqual(sender.sent, 4)

    def test_release_timeout_emits_one_stop_then_silence(self):
        movement = Movement(11, 1, 40, 40, 36)
        movement.receive(intent(data=[0, 0]), 0)
        self.assertIsNotNone(movement.update(66, 66, 66))
        self.assertIsNone(unpack(movement.update(67, 2001, 2001))[0][0][1])
        self.assertIsNone(movement.update(67, 2068, 2068))

    def test_regular_clock_has_no_drops_and_long_stall_has_at_most_five_steps(self):
        loop = FrameLoop(100)
        for n in range(1, 31):
            self.assertEqual(len(loop.advance(100+n*1000//15)), 1)
        self.assertEqual(loop.dropped_frames, 0)
        self.assertEqual(len(loop.advance(120100)), 5)
        self.assertEqual(loop.total_tick, 120000)
        self.assertEqual(loop.dropped_frames, 1765)
        self.assertEqual(loop.advance(120100), [])

    def test_stall_drops_old_motion_keeps_monotonic_time_and_only_one_sync(self):
        start, startup, session, hall = moving_session()
        start.wall_start_ms = 10000
        start.movement.receive(intent(data=[0, 0]), 0)
        first = start.update(session, hall, 66)
        old_x = start.movement.x
        with patch('psycopg.connect', side_effect=AssertionError('no transient SQL')):
            frames = start.update(session, hall, 60000)
        movement = [unpack(f)[0][0] for n,f in first+frames if n == 'NotifyPosToAllList']
        self.assertEqual(start.movement.x, old_x)
        self.assertIsNone(start.movement.direction)
        self.assertEqual(len([1 for n,_ in frames if n == 'NotifyTickTimeSync']), 1)
        self.assertEqual(startup.total_tick, 60000)
        self.assertTrue(all(b[3] > a[3] for a,b in zip(movement,movement[1:])))
        self.assertEqual(start.update(session,hall,60000), [])

    def test_fountain_entry_soft_cap_refresh_exit_decay_and_faction(self):
        movement = SimpleNamespace(unit_guid=11, x=-495, z=-519, speed=36,
                                   mapper=SimpleNamespace(speed=36))
        fountain = Fountain(1, 36)
        self.assertEqual(fountain.update(movement,199), [])
        frames = fountain.update(movement,200)
        self.assertEqual([unpack(f)[-1] for _,f in frames], [408,261])
        self.assertAlmostEqual(movement.speed,56.6)
        self.assertEqual(unpack(frames[1][1])[0], [[11, [[14, [36000,56599]]]]])
        fountain.update(movement,700)
        self.assertEqual(fountain.buff_start_ms,700)
        movement.x, movement.z = -400,-400
        self.assertEqual(unpack(fountain.update(movement,900)[0][1])[-1],408)
        self.assertFalse(fountain.in_well)
        fountain.update(movement,3900)
        self.assertAlmostEqual(movement.speed,48.6)
        fountain.update(movement,6900)
        self.assertEqual(movement.speed,36)
        self.assertEqual(movement.mapper.speed,36)
        other = Fountain(2,36)
        movement.x,movement.z = -495,-519
        self.assertEqual(other.update(movement,200),[])

    def test_two_movement_objects_reject_cross_unit_control_without_state_leakage(self):
        import msgpack
        first, second = Movement(11,1,40,40,36), Movement(12,2,80,80,36)
        first.mapper = StaticMapper(grid(),40,40,36)
        second.mapper = StaticMapper(grid(),80,80,36)
        first.receive(intent(data=[0,0]),0)
        with self.assertRaises(ValueError):
            second.receive(intent(data=[0,0]),0)
        first.update(67,67,67)
        self.assertEqual((second.x,second.z),(80,80))
        second.receive(intent(unit=msgpack.ExtType(43,b'12'),data=[15708,0]),0)
        first.close()
        self.assertIsNotNone(second.mapper)
        self.assertIsNotNone(second.update(67,67,67))
