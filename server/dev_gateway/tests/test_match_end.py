from copy import deepcopy
import tempfile
import unittest

from server.dev_gateway.tests import test_match as match_tests
from server.dev_gateway.tests.test_match import ARGS, params, method
from server.dev_gateway.tests.test_hall import request
from server.dev_gateway.activities import rpc_index
from server.combat_gateway.session import Sessions, connect_request
from server.combat_gateway.tests.test_combat import connect_frame, login_frame
from server.combat_gateway.rpc import player_login, session_callback


class HallMatchEndTests(unittest.TestCase):
    def hall(self, path):
        helper = match_tests.MatchFlowTests()
        hall, sent, events, saved = helper.experiment(path)
        helper.run_flow(hall)
        hall.match_results.loaded(hall.allocations.current)
        return hall, sent

    def over(self, hall):
        result = dict(map_guid=hall.allocations.current.map_guid, match_id=6, reason=5, hero_data={})
        hall.match_results.game_over(result['map_guid'], result)
        return result

    def test_billing_once_callback_and_repeated_query_echo(self):
        with tempfile.TemporaryDirectory() as path:
            hall, sent = self.hall(path)
            original = deepcopy(hall.player.profile)
            result = self.over(hall)
            before = len(sent)
            self.assertFalse(hall.match_results.game_over(result['map_guid'], result))
            self.assertEqual(len(sent), before)
            self.assertEqual(method(sent[-1]), rpc_index('CombatServiceCombatGameOver'))
            self.assertEqual(params(sent[-1]), {'map': result['map_guid']})
            for cb in ('cb1', 'cb2', ''):
                hall.request(request('GetCombatGameOverInfo', {'map_guid': result['map_guid'], 'cb_id': cb}))
                self.assertEqual(params(sent[-1]), {'combat_info': result, 'cb_id': cb})
            self.assertEqual(hall.player.profile, original)

    def test_foreign_and_malformed_results_do_not_release(self):
        with tempfile.TemporaryDirectory() as path:
            hall, _ = self.hall(path)
            result = self.over(hall)
            for params_ in ({'map_guid': 'foreign', 'cb_id': 'a'}, {'map_guid': result['map_guid'], 'cb_id': 1}, {}):
                with self.assertRaises(ValueError):
                    hall.request(request('GetCombatGameOverInfo', params_))
            self.assertIsNotNone(hall.allocations.current)

    def test_back_to_hall_before_shutdown_waits_and_repeated_leave_is_inert(self):
        with tempfile.TemporaryDirectory() as path:
            hall, _ = self.hall(path)
            result = self.over(hall)
            for _ in range(2):
                hall.request(request('LeaveCombatGame', {'is_play_again': False}))
            self.assertIsNotNone(hall.allocations.current)
            with self.assertRaises(ValueError):
                hall.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
            hall.match_results.combat_shutdown(result['map_guid'])
            self.assertIsNone(hall.allocations.current)
            hall.request(request('LeaveCombatGame', {'is_play_again': False}))
            self.assertEqual(hall.match_results.state, 'RELEASED')

    def test_shutdown_then_return_and_normal_second_combat_login(self):
        with tempfile.TemporaryDirectory() as path:
            hall, _ = self.hall(path)
            old = hall.allocations.current
            result = self.over(hall)
            hall.match_results.combat_shutdown(result['map_guid'])
            self.assertIs(hall.allocations.current, old)
            hall.request(request('LeaveCombatGame', {'is_play_again': False}))
            hall.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
            fresh = hall.allocations.current
            hall.request(request('LeaveCombatGame', {'is_play_again': False}))
            self.assertIs(hall.allocations.current, fresh)
            self.assertIsNot(old, fresh)
            self.assertNotEqual(old.map_guid, fresh.map_guid)
            self.assertEqual(hall.allocations.generation, 2)
            hall.request(request('ConfirmMatch', {'map': fresh.map_guid}))
            sessions = Sessions(hall)
            session = sessions.connect(connect_request(connect_frame()))
            session_callback(session, 100)
            session.state = 'SESSION_SENT'
            self.assertEqual(player_login(login_frame(session), session)['method'], 'PlayerLoginCombat')
            hall.match_results.loaded(fresh)
            self.assertIsNone(hall.match_results.result)
            self.assertEqual(hall.match_results.state, 'PLAYING')

    def test_stale_game_over_cannot_bill_new_allocation(self):
        with tempfile.TemporaryDirectory() as path:
            hall, _ = self.hall(path)
            result = self.over(hall)
            hall.match_results.combat_shutdown(result['map_guid'])
            hall.request(request('LeaveCombatGame', {'is_play_again': False}))
            hall.request(request('RequestMatch', {'match_id': 6, 'match_args': ARGS}))
            with self.assertRaises(ValueError):
                hall.match_results.game_over(result['map_guid'], result)
