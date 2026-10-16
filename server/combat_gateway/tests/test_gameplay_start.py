import copy
import unittest

from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_selection_accept import unpack


class GameplayStartTests(unittest.TestCase):
    def test_exact_one_shot_228_after_prerequisites(self):
        _, _, startup, session, hall = pregame_session()
        session.gameplay = start = GameplayStart()
        frame = start.release(session, hall)
        self.assertEqual(frame.encode().hex(), '0700000008000a0391cce4')
        self.assertEqual(unpack(frame), [228])
        self.assertEqual((startup.total_tick, startup.current_tick), (0, 0))
        with self.assertRaises(ValueError):
            start.release(session, hall)

    def test_incomplete_and_wrong_session_rejected(self):
        pregame, _, _, session, hall = pregame_session()
        session.gameplay = start = GameplayStart()
        with self.assertRaises(ValueError):
            start.release(copy.copy(session), hall)
        pregame.complete = False
        with self.assertRaises(ValueError):
            start.release(session, hall)
        self.assertFalse(start.sent)

    def test_disconnect_clears_entry_state(self):
        _, _, _, session, hall = pregame_session()
        session.gameplay = start = GameplayStart()
        start.release(session, hall)
        session.close()
        self.assertFalse(start.sent)
        self.assertIsNone(session.gameplay)

    def test_detached_entry_cannot_send(self):
        _, _, _, session, hall = pregame_session()
        with self.assertRaises(ValueError):
            GameplayStart().release(session, hall)

    def test_388_order_and_loaded_bookkeeping_not_client_rpc(self):
        _, _, _, session, hall = pregame_session()
        session.gameplay = start = GameplayStart()
        with self.assertRaises(ValueError): start.post_start(session, hall)
        with self.assertRaises(ValueError): start.loaded(session, hall)
        start.release(session, hall)
        frame = start.post_start(session, hall)
        self.assertEqual(unpack(frame), [list(range(11, 21)), 388])
        self.assertEqual(frame.method_index, 8)
        record = start.loaded(session, hall)
        self.assertEqual(record['map_guid'], session.allocation.map_guid)
        self.assertTrue(record['is_game_start_go'])
        self.assertFalse(record['external_callback_implemented'])
        with self.assertRaises(ValueError): start.post_start(session, hall)
        with self.assertRaises(ValueError): start.loaded(session, hall)
