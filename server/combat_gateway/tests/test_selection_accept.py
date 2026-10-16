import copy
import time
import unittest

import msgpack

from server.combat_gateway.hero_select import HeroSelection
from server.combat_gateway.tests.test_hero_select import prepared, request_frame
from server.combat_gateway.tests import test_bootstrap
from server.combat_gateway.tests.test_combat import login_frame
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field, decode
from server.dev_gateway.transport import CompressedStream


def unpack(frame):
    return msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False,
                           strict_map_key=False)


def active():
    session, hall, _ = prepared()
    selection = HeroSelection.create(session, hall)
    selection.sent(session)
    selection.enter_waiting(session, hall)
    selection.start_select(session, hall, 1000)
    return selection, session, hall


def confirmation(hero=1001, flag=True):
    return Frame(7, bytes_field(1, msgpack.packb(
        [request_frame_guid(), hero, flag, 1453], use_bin_type=True)))


def request_frame_guid():
    return unpack(request_frame())[0]


class SelectionAcceptanceTests(unittest.TestCase):
    def test_exact_period_contract_and_source_order(self):
        session, hall, _ = prepared()
        selection = HeroSelection.create(session, hall)
        selection.sent(session)
        waiting = selection.enter_waiting(session, hall)
        self.assertEqual(waiting.method_index, 8)
        self.assertEqual(unpack(waiting), [1, {b'left_duration': 0}, 1402])
        self.assertEqual(session.bootstrap.game_info[b'stat'], 2)
        self.assertTrue(all(m.get(6, 0) == 0 for m in selection.members.values()))
        start = selection.start_select(session, hall, 7000)
        period, info, opcode = unpack(start)
        self.assertEqual((period, opcode), (3, 1402))
        self.assertEqual(info[b'left_duration'], 45000)
        self.assertEqual(set(info[b'active_player_list']), set(selection.members))
        self.assertTrue(all(type(g) is bytes for g in info[b'active_player_list']))
        self.assertEqual(set(info), {b'left_duration', b'active_player_list'})
        self.assertEqual(selection.deadline_ms, 52000)
        self.assertTrue(all(m[6] == 1 and m[7] == 0 for m in selection.members.values()))
        self.assertEqual((selection.info[b'select_period'], session.state), (3, 'SELECTING'))

    def test_activation_guards(self):
        session, hall, _ = prepared()
        selection = HeroSelection.create(session, hall)
        with self.assertRaises(ValueError):
            selection.enter_waiting(session, hall)
        selection.sent(session)
        with self.assertRaises(ValueError):
            selection.start_select(session, hall, 0)
        selection.enter_waiting(session, hall)
        with self.assertRaises(ValueError):
            selection.enter_waiting(session, hall)
        selection.start_select(session, hall, 0)
        with self.assertRaises(ValueError):
            selection.start_select(session, hall, 1)

    def test_deadline_is_relative_and_expires_exactly(self):
        selection, session, hall = active()
        self.assertFalse(selection.expired(45999))
        self.assertTrue(selection.expired(46000))
        with self.assertRaises(ValueError):
            selection.receive(request_frame(), session, hall, 46000, True)
        self.assertEqual(selection.members[request_frame_guid()][7], 0)

    def test_exact_1405_extension_and_minimum_member_info(self):
        selection, session, hall = active()
        request, frame = selection.receive(request_frame(), session, hall, 1001, True)
        self.assertTrue(request['acknowledged'])
        self.assertEqual(request['parameters'], [request_frame_guid().decode(), 1001, False])
        self.assertEqual(frame.method_index, 8)
        member, info, opcode = unpack(frame)
        self.assertEqual(member, msgpack.ExtType(47, request_frame_guid()))
        self.assertEqual(opcode, 1405)
        self.assertEqual(info, {b'select_hero': 1001, b'select_status': 1, b'hero_info': {}})
        self.assertEqual(selection.members[request_frame_guid()][7], 1001)
        self.assertEqual(session.bootstrap.game_info[b'mem'][0][7], 1001)
        self.assertEqual(len(selection.members), 10)

    def test_period_capture_does_not_apply_or_acknowledge(self):
        selection, session, hall = active()
        request, response = selection.receive(request_frame(), session, hall, 1001, False)
        self.assertIsNone(response)
        self.assertFalse(request['acknowledged'])
        self.assertEqual(selection.members[request_frame_guid()][7], 0)
        self.assertEqual(session.state, 'SELECTION_CAPTURED')

    def test_wrong_guid_ai_or_player_rejected(self):
        for change in ('guid', 'ai', 'role', 'absent', 'inactive', 'roster'):
            selection, session, hall = active()
            frame = request_frame()
            member = selection.members[request_frame_guid()]
            if change == 'guid':
                frame = request_frame(guid=b'other')
            elif change == 'ai':
                member[4] = 2
            elif change == 'role':
                member[28] = 99
            elif change == 'absent':
                selection.members.pop(request_frame_guid())
            elif change == 'inactive':
                selection.active_players.remove(request_frame_guid())
            else:
                session.bootstrap.game_info[b'mem'].pop(0)
            with self.subTest(change=change), self.assertRaises(ValueError):
                selection.receive(frame, session, hall, 1001, True)

    def test_stale_or_foreign_session_rejected(self):
        for change in ('session', 'copied-session', 'allocation', 'player', 'handedoff', 'human', 'map'):
            selection, session, hall = active()
            if change == 'session':
                session = copy.copy(session)
                session.selection = None
            elif change == 'copied-session':
                session = copy.copy(session)
            elif change == 'allocation':
                hall.allocations.current = copy.copy(session.allocation)
            elif change == 'player':
                hall.player = copy.deepcopy(session.player)
            elif change == 'handedoff':
                session.allocation.state = 'CANCELLED'
            elif change == 'human':
                session.allocation.humans = ['other']
            else:
                session.bootstrap.game_info[b'guid'] = b'other'
            with self.subTest(change=change), self.assertRaises(ValueError):
                selection.receive(request_frame(), session, hall, 1001, True)

    def test_invalid_period_and_member_status(self):
        for change in ('period', 'game', 'state', 'session', 'none', 'locked'):
            selection, session, hall = active()
            if change == 'period':
                selection.info[b'select_period'] = 1
            elif change == 'game':
                session.bootstrap.game_info[b'stat'] = 1
            elif change == 'state':
                selection.state = 'SENT'
            elif change == 'session':
                session.state = 'CLOSED'
            else:
                selection.members[request_frame_guid()][6] = 0 if change == 'none' else 2
            with self.subTest(change=change), self.assertRaises(ValueError):
                selection.receive(request_frame(), session, hall, 1001, True)

    def test_pool_availability_and_ban_checks(self):
        for change in ('zero', 'unknown', 'payonly', 'pool', 'availability', 'ban'):
            selection, session, hall = active()
            hero = {'zero': 0, 'unknown': 9999, 'payonly': 1054}.get(change, 1001)
            if change == 'pool':
                selection.info[b'select_hero_pool'].remove(1001)
            elif change == 'availability':
                selection.info[b'own_hero_dict'].pop(1001)
            elif change == 'ban':
                selection.banned_heroes.add(1001)
            with self.subTest(change=change), self.assertRaises(ValueError):
                selection.receive(request_frame(hero=hero), session, hall, 1001, True)
            self.assertEqual(selection.members[request_frame_guid()][7], 0)

    def test_same_faction_duplicate_rejected_enemy_duplicate_allowed(self):
        for position, allowed in ((2, False), (6, True)):
            selection, session, hall = active()
            other = next(m for m in selection.members.values() if m[5] == position)
            other[7] = 1001
            if allowed:
                self.assertIsNotNone(selection.receive(request_frame(), session, hall, 1001, True)[1])
            else:
                with self.assertRaises(ValueError):
                    selection.receive(request_frame(), session, hall, 1001, True)

    def test_repeat_in_game_disabled(self):
        selection, session, hall = active()
        selection.info[b'can_hero_repeat_in_game'] = False
        next(m for m in selection.members.values() if m[5] == 6)[7] = 1001
        with self.assertRaises(ValueError):
            selection.receive(request_frame(), session, hall, 1001, True)

    def test_duplicate_pick_is_noop_and_repick_is_select(self):
        selection, session, hall = active()
        selection.receive(request_frame(), session, hall, 1001, True)
        self.assertEqual(selection.receive(request_frame(), session, hall, 1002, True), (None, None))
        _, response = selection.receive(request_frame(hero=1002), session, hall, 1003, True)
        self.assertEqual(unpack(response)[1][b'select_hero'], 1002)
        self.assertEqual(selection.members[request_frame_guid()][6], 1)

    def test_auto_confirm_rejected_without_mutation(self):
        selection, session, hall = active()
        with self.assertRaises(ValueError):
            selection.receive(request_frame(confirm=True), session, hall, 1001, True)
        self.assertEqual(selection.members[request_frame_guid()][7], 0)
        self.assertIsNone(selection.confirmation)

    def test_malformed_requests(self):
        guid = request_frame_guid()
        for values in ({}, [], [guid, 1001, False, True], [guid, True, False, 1452],
                       [guid, 1001, 0, 1452], [guid.decode(), 1001, False, 1452],
                       [guid, 1001, 1452], [guid, 1001, False, 0, 1452], b'\xc1'):
            selection, session, hall = active()
            payload = values if type(values) is bytes else msgpack.packb(values, use_bin_type=True)
            with self.subTest(values=values), self.assertRaises(ValueError):
                selection.receive(Frame(7, bytes_field(1, payload)), session, hall, 1001, True)

    def test_confirmation_capture_does_not_lock(self):
        selection, session, hall = active()
        selection.receive(request_frame(), session, hall, 1001, True)
        request, response = selection.receive(confirmation(), session, hall, 1002, True)
        self.assertEqual(request['method'], 'NotifyPlayerConfirmSelectHero')
        self.assertEqual(request['parameters'], [request_frame_guid().decode(), 1001, True])
        self.assertFalse(request['acknowledged'])
        self.assertIsNone(response)
        self.assertEqual(selection.members[request_frame_guid()][6], 1)
        self.assertEqual(selection.info[b'select_period'], 3)
        self.assertEqual(session.state, 'CONFIRM_CAPTURED')
        with self.assertRaises(ValueError):
            selection.receive(confirmation(), session, hall, 1003, True)

    def test_confirmation_requires_accepted_matching_pick(self):
        selection, session, hall = active()
        with self.assertRaises(ValueError):
            selection.receive(confirmation(), session, hall, 1001, True)
        selection.receive(request_frame(), session, hall, 1001, True)
        for frame in (confirmation(hero=1002), confirmation(flag=False), confirmation(flag=1)):
            with self.assertRaises(ValueError):
                selection.receive(frame, session, hall, 1002, True)

    def test_no_profile_or_persistence_mutation(self):
        selection, session, hall = active()
        before = copy.deepcopy(session.player)
        selection.receive(request_frame(), session, hall, 1001, True)
        selection.receive(confirmation(), session, hall, 1002, True)
        self.assertEqual(session.player, before)
        self.assertFalse(selection.snapshot()['persisted'])
        self.assertTrue(all(m.get(7, 0) == 0 for m in selection.members.values() if m[4] == 2))

    def test_disconnect_discards_selection_and_deadline(self):
        selection, session, hall = active()
        selection.receive(request_frame(), session, hall, 1001, True)
        session.close()
        self.assertIsNone(session.selection)
        self.assertIsNone(session.bootstrap)
        self.assertEqual(selection.members, {})
        self.assertEqual(selection.active_players, set())
        self.assertIsNone(selection.deadline_ms)
        self.assertEqual(hall.allocations.current.state, 'HANDED_OFF')


class AcceptanceSocketTests(unittest.TestCase):
    pump = test_bootstrap.BootstrapSocketTests.pump
    tearDown = test_bootstrap.BootstrapSocketTests.tearDown

    def setUp(self):
        test_bootstrap.BootstrapSocketTests.setUp(self)
        self.gateway.stage = 'accept'

    def start(self):
        self.session = self.gateway.sessions.current
        self.client.sendall(self.stream.encode(login_frame(self.session).encode()))
        self.pump()
        self.gateway.poll()
        return self.read(4)

    def read(self, count):
        frames = []
        while len(frames) < count:
            frames.extend(self.frames.feed(self.stream.decode(self.client.recv(8192))))
        return frames

    def test_pick_ack_then_confirmation_freezes_before_loading(self):
        self.assertEqual([unpack(f)[-1] for f in self.start()], [223, 1400, 1402, 1402])
        self.client.sendall(self.stream.encode(request_frame().encode()))
        self.pump()
        self.assertEqual(unpack(self.read(1)[0])[-1], 1405)
        self.client.sendall(self.stream.encode(confirmation().encode()))
        self.pump()
        self.assertEqual(self.gateway.stop_reason, 'confirmation_request_captured')
        self.assertFalse(self.saved['confirm_request.json']['acknowledged'])
        self.client.sendall(self.stream.encode(confirmation().encode()))
        self.pump()
        responses = [e for e in self.events if e['event'] == 'combat_response']
        self.assertEqual([e['method'] for e in responses], ['connect_reply', 'ConnectCombatSuccCb',
            'NotifyInitCombatGame', 'NotifyStartHeroSelect', 'NotifyUpdatePeriod',
            'NotifyUpdatePeriod', 'NotifySelectHero'])
        self.assertEqual(self.session.selection.members[request_frame_guid()][6], 1)

    def test_timer_expiry_cleans_up_without_next_period(self):
        self.start()
        selection = self.session.selection
        self.gateway.stop_at = time.monotonic() - 1
        self.gateway.poll()
        self.assertIsNone(self.session.selection)
        self.assertEqual(selection.state, 'CLOSED')
        self.assertEqual(self.gateway.stop_reason, 'selection_period_expired')
        self.assertEqual(len([e for e in self.events if e['event'] == 'combat_response']), 6)

    def test_hall_and_combat_compression_remain_independent(self):
        self.start()
        hall_sender, hall_receiver = CompressedStream(), CompressedStream()
        hall_before = hall_sender.encode(b'hall-before')
        self.assertEqual(hall_receiver.decode(hall_before), b'hall-before')
        self.client.sendall(self.stream.encode(request_frame().encode()))
        self.pump()
        self.assertEqual(unpack(self.read(1)[0])[-1], 1405)
        self.assertEqual(hall_receiver.decode(hall_sender.encode(b'hall-after')), b'hall-after')
