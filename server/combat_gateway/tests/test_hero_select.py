import copy
import unittest

import msgpack

from server.combat_gateway.battle_bootstrap import BattleBootstrap
from server.combat_gateway.hero_select import HeroSelection, CATALOGUE
from server.combat_gateway.roster import fill_roster, validate_roster
from server.combat_gateway.tests.test_bootstrap import context
from server.combat_gateway.tests import test_bootstrap
from server.combat_gateway.tests.test_combat import login_frame
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field, decode
from server.dev_gateway.player import PLAYER_ENTITY_ID


def prepared():
    session, hall = context()
    battle = BattleBootstrap.create(session, hall)
    human = fill_roster(battle)
    battle.sent(session)
    return session, hall, human


def request_frame(opcode=1452, hero=1001, guid=None, confirm=False):
    values = [guid or PLAYER_ENTITY_ID.hex().encode(), hero]
    if opcode == 1452:
        values.append(confirm)
    return Frame(7, bytes_field(1, msgpack.packb(values + [opcode], use_bin_type=True)))


class RosterTests(unittest.TestCase):
    def test_core_fill_factions_positions_and_identity(self):
        session, hall = context()
        battle = BattleBootstrap.create(session, hall)
        original = copy.deepcopy(battle.game_info[b'mem'][0])
        human = fill_roster(battle)
        self.assertEqual({k: v for k, v in human.items() if k != 5}, {k: v for k, v in original.items() if k != 5})
        self.assertEqual(human[5], 1)
        members = battle.game_info[b'mem']
        self.assertEqual([m[5] for m in members], list(range(1, 11)))
        self.assertEqual([m[11] for m in members], [1] * 5 + [2] * 5)
        self.assertEqual([m[4] for m in members], [1] + [2] * 9)
        self.assertEqual(battle.snapshot()['ai_count'], 9)
        self.assertEqual(battle.game_info[b'group_info'], {human[15]: [human[0]]})
        for ai in members[1:]:
            self.assertNotIn(28, ai)
            self.assertNotIn(14, ai)
            self.assertNotIn(15, ai)

    def test_fresh_ai_ids_and_duplicate_fill(self):
        first, _, _ = prepared()
        second, _, _ = prepared()
        self.assertFalse(set(m[0] for m in first.bootstrap.game_info[b'mem'][1:]) &
                         set(m[0] for m in second.bootstrap.game_info[b'mem'][1:]))
        with self.assertRaises(ValueError):
            fill_roster(first.bootstrap)

    def test_malformed_roster_rejected(self):
        for change in ('guid', 'slot', 'faction', 'type', 'role', 'short', 'human', 'bool', 'shape'):
            session, _, human = prepared()
            members = copy.deepcopy(session.bootstrap.game_info[b'mem'])
            if change == 'guid':
                members[2][0] = members[1][0]
            elif change == 'slot':
                members[2][5] = members[1][5]
            elif change == 'faction':
                members[5][11] = 1
            elif change == 'type':
                members[1][4] = 1
            elif change == 'role':
                members[1][28] = 3
            elif change == 'short':
                members.pop()
            elif change == 'human':
                members[0][28] = 99
            elif change == 'bool':
                members[1][5] = True
            else:
                members[1] = []
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_roster(members, human)


class HeroSelectionTests(unittest.TestCase):
    def test_exact_start_wire_contract(self):
        session, hall, _ = prepared()
        selection = HeroSelection.create(session, hall)
        frame = selection.frame()
        self.assertEqual(frame.method_index, 8)
        info, opcode = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False, strict_map_key=False)
        self.assertEqual(opcode, 1400)
        self.assertEqual((info[b'select_id'], info[b'select_type'], info[b'select_period']), (b'aitrain', 1, 0))
        self.assertTrue(all(isinstance(k, bytes) for k in info))
        self.assertTrue(all(type(k) is int and v == 0 for k, v in info[b'own_hero_dict'].items()))
        self.assertIn(1001, info[b'own_hero_dict'])
        self.assertNotIn(1054, info[b'own_hero_dict'])
        self.assertNotIn(b'mem', info)
        self.assertNotIn(b'left_duration', info)
        self.assertFalse(info[b'can_cancel_confirm'])

    def test_catalogue_is_config_pool_without_ownership(self):
        self.assertEqual(len(CATALOGUE['select_hero_pool']), 91)
        self.assertEqual(len(CATALOGUE['own_hero_dict']), 87)
        self.assertTrue(set(CATALOGUE['ai_hero_pool']) <= set(CATALOGUE['select_hero_pool']))
        self.assertEqual(set(CATALOGUE['own_hero_dict'].values()), {0})

    def test_invalid_context(self):
        for change in ('allocation', 'map', 'player', 'mode', 'state', 'human', 'roster'):
            session, hall, _ = prepared()
            if change == 'allocation':
                hall.allocations.current = copy.deepcopy(session.allocation)
            elif change == 'map':
                session.bootstrap.game_info[b'guid'] = b'wrong'
            elif change == 'player':
                hall.player = copy.deepcopy(session.player)
            elif change == 'mode':
                session.allocation.match_id = 13
            elif change == 'state':
                session.state = 'LOGIN_CAPTURED'
            elif change == 'human':
                session.allocation.humans = ['other']
            else:
                session.bootstrap.game_info[b'mem'].pop()
            with self.subTest(change=change), self.assertRaises(ValueError):
                HeroSelection.create(session, hall)

    def test_duplicate_start_and_disconnect_cleanup(self):
        session, hall, _ = prepared()
        selection = HeroSelection.create(session, hall)
        selection.sent(session)
        self.assertEqual(session.state, 'SELECTHERO_SENT')
        with self.assertRaises(ValueError):
            selection.sent(session)
        with self.assertRaises(ValueError):
            HeroSelection.create(session, hall)
        session.close()
        self.assertIsNone(session.selection)
        self.assertIsNone(session.bootstrap)

    def test_no_sql_or_profile_mutation(self):
        session, hall = context()
        before = copy.deepcopy(session.player)
        battle = BattleBootstrap.create(session, hall)
        fill_roster(battle)
        battle.sent(session)
        selection = HeroSelection.create(session, hall)
        selection.frame()
        selection.sent(session)
        self.assertEqual(before, session.player)
        self.assertFalse(selection.snapshot()['persisted'])

    def test_first_selection_request_capture_without_ack(self):
        for opcode in (1452, 1457):
            session, hall, _ = prepared()
            selection = HeroSelection.create(session, hall)
            selection.sent(session)
            request = selection.capture(request_frame(opcode), session)
            self.assertEqual(request['opcode'], opcode)
            self.assertEqual(request['parameters'][:2], [PLAYER_ENTITY_ID.hex(), 1001])
            self.assertFalse(request['acknowledged'])
            self.assertEqual(session.state, 'SELECTION_CAPTURED')
            with self.assertRaises(ValueError):
                selection.capture(request_frame(opcode), session)

    def test_invalid_first_selection_request(self):
        for frame in (request_frame(guid=b'other'), request_frame(hero=1054),
                      request_frame(hero=True), request_frame(confirm=True),
                      Frame(7, bytes_field(1, msgpack.packb({})))):
            session, hall, _ = prepared()
            selection = HeroSelection.create(session, hall)
            selection.sent(session)
            with self.assertRaises(ValueError):
                selection.capture(frame, session)

    def test_infrastructure_is_not_selection(self):
        session, hall, _ = prepared()
        selection = HeroSelection.create(session, hall)
        selection.sent(session)
        self.assertIsNone(selection.capture(Frame(4, b''), session))
        self.assertIsNone(selection.capture(request_frame(1800), session))


class SelectionSocketTests(unittest.TestCase):
    pump = test_bootstrap.BootstrapSocketTests.pump
    tearDown = test_bootstrap.BootstrapSocketTests.tearDown

    def setUp(self):
        test_bootstrap.BootstrapSocketTests.setUp(self)
        self.gateway.stage = 'select'

    def test_start_then_capture_and_no_later_responses(self):
        session = self.gateway.sessions.current
        self.client.sendall(self.stream.encode(login_frame(session).encode()))
        self.pump()
        replies = self.frames.feed(self.stream.decode(self.client.recv(8192)))
        while len(replies) < 2:
            replies.extend(self.frames.feed(self.stream.decode(self.client.recv(8192))))
        self.assertEqual([msgpack.unpackb(decode(f.payload, 'NotifyMessage')['message'], raw=False,
                                         strict_map_key=False)[-1] for f in replies], [223, 1400])
        self.assertEqual(len(session.bootstrap.game_info[b'mem']), 10)
        self.assertEqual(session.state, 'SELECTHERO_SENT')
        self.client.sendall(self.stream.encode(request_frame().encode()))
        self.pump()
        self.assertEqual(session.state, 'SELECTION_CAPTURED')
        self.assertEqual(self.saved['first_selection_request.json']['opcode'], 1452)
        self.client.sendall(self.stream.encode(request_frame().encode()))
        self.pump()
        self.assertEqual([e['method'] for e in self.events if e['event'] == 'combat_response'],
                         ['connect_reply', 'ConnectCombatSuccCb', 'NotifyInitCombatGame', 'NotifyStartHeroSelect'])

    def test_disconnect_discards_selection_without_touching_hall(self):
        session = self.gateway.sessions.current
        self.client.sendall(self.stream.encode(login_frame(session).encode()))
        self.pump()
        self.gateway.disconnect('test_cleanup')
        self.assertIsNone(session.selection)
        self.assertIsNone(self.gateway.sessions.current)
        self.assertEqual(self.gateway.hall.allocations.current.state, 'HANDED_OFF')
