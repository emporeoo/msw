import copy
import math
import unittest

import msgpack

from server.combat_gateway.hero_select import CATALOGUE, HERO_LINES
from server.combat_gateway.loading import Loading
from server.combat_gateway.tests.test_selection_accept import active, confirmation, request_frame_guid, unpack
from server.combat_gateway.tests import test_selection_accept as acceptance
from server.combat_gateway.tests.test_hero_select import request_frame
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field


def locked():
    selection, session, hall = active()
    selection.receive(request_frame(), session, hall, 1001, True)
    selection.receive(confirmation(), session, hall, 1002, True, confirm=True)
    return selection, session, hall


def complete():
    selection, session, hall = locked()
    selection.schedule_ai(1000)
    selection.update_ai(session, hall, 5000)
    selection.update_ai(session, hall, 7000)
    selection.finish_selection(session, hall, 7000)
    selection.enter_end(session, hall, 27000)
    return selection, session, hall


def progress(values=None):
    return Frame(7, bytes_field(1, msgpack.packb(
        values if values is not None else [request_frame_guid(), 0.0, 486], use_bin_type=True)))


class LoadingBoundaryTests(unittest.TestCase):
    def test_authoritative_lock_exact_contract(self):
        selection, session, hall = active()
        before = copy.deepcopy(session.player)
        selection.receive(request_frame(), session, hall, 1001, True)
        req, frame = selection.receive(confirmation(), session, hall, 1002, True, confirm=True)
        self.assertEqual(unpack(frame), [msgpack.ExtType(47, request_frame_guid()),
            {b'select_hero': 1001, b'select_status': 2, b'hero_info': {}}, 1406])
        self.assertTrue(req['acknowledged'])
        self.assertEqual(selection.members[request_frame_guid()][6], 2)
        self.assertEqual(selection.info[b'select_period'], 3)
        self.assertEqual(session.player, before)
        self.assertIsNone(session.loading)
        self.assertFalse(selection.all_confirmed())

    def test_invalid_confirmations_leave_state_unchanged(self):
        for change in ('hero', 'guid', 'bool', 'cancel', 'inactive', 'member', 'period', 'owner', 'expired', 'empty'):
            selection, session, hall = active()
            selection.receive(request_frame(), session, hall, 1001, True)
            values = [request_frame_guid(), 1001, True, 1453]
            now = 1002
            if change == 'hero': values[1] = 1002
            if change == 'guid': values[0] = b'other'
            if change == 'bool': values[2] = 1
            if change == 'cancel': values[2] = False
            if change == 'inactive': selection.active_players.clear()
            if change == 'member': selection.members[values[0]][4] = 2
            if change == 'period': selection.info[b'select_period'] = 4
            if change == 'owner': hall.player = copy.copy(hall.player)
            if change == 'expired': now = 46000
            if change == 'empty': selection.members[values[0]][7] = 0
            before = copy.deepcopy(selection.members)
            with self.subTest(change=change), self.assertRaises(ValueError):
                selection.receive(progress(values), session, hall, now, True, confirm=True)
            self.assertEqual(selection.members, before)

    def test_duplicate_lock_and_cancellation_rejected(self):
        selection, session, hall = locked()
        for flag in (True, False):
            with self.assertRaises(ValueError):
                selection.receive(confirmation(flag=flag), session, hall, 1003, True, confirm=True)
        self.assertEqual(selection.members[request_frame_guid()][6], 2)

    def test_deterministic_timed_lane_valid_ai_and_individual_updates(self):
        runs = []
        for _ in range(2):
            selection, session, hall = locked()
            selection.schedule_ai(1000)
            self.assertEqual(selection.update_ai(session, hall, 2999), [])
            picks = selection.update_ai(session, hall, 5000)
            self.assertEqual(len(picks), 9)
            self.assertTrue(all(name == 'NotifySelectHero' and unpack(f)[-1] == 1405 for name, f in picks))
            self.assertTrue(all(unpack(f)[1][b'select_status'] == 1 for _, f in picks))
            self.assertEqual(selection.update_ai(session, hall, 6999), [])
            locks = selection.update_ai(session, hall, 7000)
            self.assertEqual(len(locks), 9)
            self.assertTrue(all(name == 'NotifyConfirmSelectHero' and unpack(f)[-1] == 1406 for name, f in locks))
            for faction in (1, 2):
                members = [m for m in selection.members.values() if m[11] == faction]
                self.assertEqual(len({m[7] for m in members}), 5)
                self.assertEqual({HERO_LINES[m[7]][0] for m in members}, set(range(1, 6)))
            self.assertTrue(selection.all_confirmed())
            self.assertTrue(all(m[7] in CATALOGUE['ai_hero_pool'] for m in selection.members.values() if m[4] == 2))
            runs.append([m[7] for m in selection.members.values()])
        self.assertEqual(*runs)

    def test_ai_filters_public_pool_bans_and_duplicates(self):
        selection, session, hall = locked()
        ai = next(m for m in selection.members.values() if m[4] == 2)
        selection.info[b'select_hero_pool'] = [1001, 1002, 1014, 9999]
        selection.banned_heroes.add(1002)
        self.assertEqual(selection.choose_ai_hero(ai), 1014)
        selection.banned_heroes.add(1014)
        with self.assertRaises(ValueError): selection.choose_ai_hero(ai)

    def test_all_confirmed_final_prepare_full_duration_then_end(self):
        selection, session, hall = locked()
        with self.assertRaises(ValueError): selection.finish_selection(session, hall, 1003)
        selection.schedule_ai(1000)
        selection.update_ai(session, hall, 5000)
        selection.update_ai(session, hall, 7000)
        self.assertEqual(unpack(selection.finish_selection(session, hall, 7000)),
            [4, {b'left_duration': 20000, b'exchange_hero_list': [], b'vote_left_duration': 10000}, 1402])
        with self.assertRaises(ValueError): selection.enter_end(session, hall, 26999)
        self.assertEqual(unpack(selection.enter_end(session, hall, 27000)), [5, {b'left_duration': 0}, 1402])

    def test_loading_contract_state_and_no_duplicate_entry(self):
        selection, session, hall = complete()
        loading, frame = Loading.start(session, hall, 27000)
        self.assertEqual(unpack(frame), [b'pvp_5v5_match_pre_com', False, 1, 225])
        self.assertEqual((frame.method_index, session.state, session.bootstrap.game_info[b'stat']), (8, 'LOADING', 3))
        self.assertEqual(sorted(loading.progress.values()), [0] + [100] * 9)
        with self.assertRaises(ValueError): Loading.start(session, hall, 27001)

    def test_loading_before_end_rejected(self):
        selection, session, hall = locked()
        with self.assertRaises(ValueError): Loading.start(session, hall, 1003)
        self.assertIsNone(session.loading)

    def test_first_progress_is_capture_only_and_one_way(self):
        selection, session, hall = complete()
        loading, _ = Loading.start(session, hall, 27000)
        req = loading.capture(progress(), session, hall)
        self.assertEqual(req['method'], 'NotifyPlayerLoadingPercent')
        self.assertEqual(req['parameters'], [request_frame_guid().decode(), 0.0])
        self.assertFalse(req['acknowledged'])
        self.assertEqual(loading.progress[request_frame_guid()], 0)
        with self.assertRaises(ValueError): loading.capture(progress(), session, hall)

    def test_malformed_loading_rejected_without_mutation(self):
        for values in ([b'other', 1, 486], [request_frame_guid(), True, 486],
                       [request_frame_guid(), math.nan, 486], [request_frame_guid(), -1, 486],
                       [request_frame_guid(), 101, 486], [request_frame_guid(), 486],
                       [request_frame_guid(), 1, 487], {}, []):
            selection, session, hall = complete()
            loading, _ = Loading.start(session, hall, 27000)
            with self.subTest(values=values), self.assertRaises(ValueError):
                loading.capture(progress(values), session, hall)
            self.assertIsNone(loading.first_request)

    def test_disconnect_clears_selection_ai_and_loading(self):
        selection, session, hall = complete()
        loading, _ = Loading.start(session, hall, 27000)
        session.close()
        self.assertEqual(loading.progress, {})
        self.assertEqual(selection.members, {})
        self.assertEqual(selection.ai_due, {})
        self.assertIsNone(session.loading)



class LoadingSocketTests(unittest.TestCase):
    setUp = acceptance.AcceptanceSocketTests.setUp
    tearDown = acceptance.AcceptanceSocketTests.tearDown
    pump = acceptance.AcceptanceSocketTests.pump
    start = acceptance.AcceptanceSocketTests.start
    read = acceptance.AcceptanceSocketTests.read

    def test_online_order_and_first_loading_packet_freezes_dispatch(self):
        self.gateway.stage = 'loading'
        self.start()
        self.client.sendall(self.stream.encode(request_frame().encode()))
        self.pump()
        self.assertEqual(unpack(self.read(1)[0])[-1], 1405)
        self.client.sendall(self.stream.encode(confirmation().encode()))
        self.pump()
        self.assertEqual(unpack(self.read(1)[0])[-1], 1406)
        selection = self.session.selection
        for guid in selection.ai_due: selection.ai_due[guid] = 0
        self.gateway.poll()
        self.assertEqual([unpack(f)[-1] for f in self.read(9)], [1405] * 9)
        for guid in selection.ai_due: selection.ai_due[guid] = 0
        self.gateway.poll()
        self.assertEqual([unpack(f)[-1] for f in self.read(10)], [1406] * 9 + [1402])
        self.assertEqual(selection.info[b'select_period'], 4)
        selection.deadline_ms = 0
        self.gateway.poll()
        self.assertEqual([unpack(f)[-1] for f in self.read(2)], [225, 1402])
        self.client.sendall(self.stream.encode(progress().encode()))
        self.pump()
        self.assertEqual(self.gateway.stop_reason, 'first_loading_request_captured')
        self.assertFalse(self.saved['first_loading_request.json']['acknowledged'])
        before = len([e for e in self.events if e['event'] == 'combat_response'])
        self.client.sendall(self.stream.encode(progress([request_frame_guid(), 487]).encode()))
        self.pump()
        self.assertEqual(len([e for e in self.events if e['event'] == 'combat_response']), before)

