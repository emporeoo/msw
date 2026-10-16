import copy
import unittest

from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.sync import Sync
from server.combat_gateway.tests.test_loading_boundary import progress
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_selection_accept import unpack


class SyncTests(unittest.TestCase):
    def test_235_exact_encoding_and_1000ms_accumulator(self):
        sync = Sync([[11, 30000, 30000, 0, 0]])
        self.assertIsNone(sync.update(999, 999, 1))
        frame = sync.update(67, 1066, 1)
        self.assertEqual(unpack(frame), [1066, [[11, 30000, 30000, 0, 0]], False, 1, 235])
        self.assertEqual(frame.encode().hex(), '1700000008000a1395cd042a91950bcd7530cd75300000c201cceb')
        self.assertEqual(sync.accumulator, 0)
        self.assertIsNone(sync.update(934, 2000, 1))
        self.assertEqual(sync.sent, 1)

    def test_gold_entries_are_all_heroes_centi_gold_not_positions(self):
        _, _, startup, session, _ = pregame_session()
        sync = Sync.create(session)
        self.assertEqual(sync.gold, [[n, 30000, 30000, 0, 0] for n in range(11, 21)])
        self.assertFalse(sync.snapshot()['economy_simulated'])
        self.assertEqual(startup.total_tick, 0)

    def test_ping_identity_echo_and_no_tick_reply(self):
        _, _, startup, session, _ = pregame_session()
        sync = Sync.create(session)
        human = startup.actors[1].member_guid
        request, frame = sync.receive(progress([human, 123456, 0, 801]), session)
        self.assertEqual(unpack(frame), [123456, 0, 802])
        self.assertTrue(request['replied'])
        self.assertEqual(sync.receive(progress([804]), session), (None, None))
        for values in ([b'other', 1, 0, 801], [human, True, 0, 801], [human, 1, 801]):
            with self.assertRaises(ValueError): sync.receive(progress(values), session)

    def test_wrong_owner_and_closed_session_rejected(self):
        _, _, _, session, hall = pregame_session()
        session.gameplay = start = GameplayStart()
        start.release(session, hall)
        start.post_start(session, hall)
        start.loaded(session, hall)
        start.start_loop(session, hall, 0)
        with self.assertRaises(ValueError): start.update(copy.copy(session), hall, 1000)
        hall.allocations.current = None
        with self.assertRaises(ValueError): start.update(session, hall, 1000)

    def test_no_accidental_simulation_or_persistence(self):
        _, _, startup, session, hall = pregame_session()
        before = copy.deepcopy(startup.world.snapshot())
        session.gameplay = start = GameplayStart()
        start.release(session, hall)
        start.post_start(session, hall)
        start.loaded(session, hall)
        start.start_loop(session, hall, 0)
        frames = start.update(session, hall, 60000)
        self.assertEqual([unpack(f)[-1] for _, f in frames], [235])
        self.assertEqual(startup.total_tick, 60000)
        self.assertEqual(start.loop.dropped_frames, 895)
        self.assertEqual(startup.world.snapshot(), before)
        self.assertFalse(start.snapshot(session)['persisted'])
