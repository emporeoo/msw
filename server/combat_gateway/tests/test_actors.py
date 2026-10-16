import copy
import unittest

from server.combat_gateway.actors import create_actors
from server.combat_gateway.startup import Startup
from server.combat_gateway.tests.test_startup import ready_session
from server.combat_gateway.tests.test_selection_accept import unpack


def playing_session():
    _, session, hall = ready_session()
    startup = Startup.create(session, hall)
    startup.start(session, hall)
    return startup, session, hall


class ActorTests(unittest.TestCase):
    def test_sorted_ten_unique_actor_ids_and_exact_contract(self):
        startup, session, hall = playing_session()
        session.selection.members = dict(reversed(list(session.selection.members.items())))
        actors = create_actors(session, hall)
        self.assertEqual([a.position for a in actors], list(range(1, 11)))
        self.assertEqual([a.guid for a in actors], list(range(1, 11)))
        self.assertEqual(len(startup.actors), 10)
        human = actors[0]
        self.assertEqual(unpack(human.frame()), [1, human.member_guid, 1, b'Captain America (Bot)',
                                               False, False, 1001, 222])
        self.assertEqual([a.hero_id for a in actors], [1001, 1002, 1004, 1018, 1013,
                                                     1001, 1002, 1004, 1018, 1013])
        self.assertEqual([a.faction for a in actors], [1] * 5 + [2] * 5)
        self.assertEqual([a.is_computer for a in actors], [False] + [True] * 9)
        self.assertEqual(len({a.member_guid for a in actors}), 10)
        self.assertTrue(all(type(v) is bool for a in actors for v in (a.is_computer, a.is_pc_engine)))
        self.assertTrue(all(a.guid != a.hero_id for a in actors))

    def test_duplicate_creation_and_detached_session_rejected(self):
        startup, session, hall = playing_session()
        with self.assertRaises(ValueError): create_actors(copy.copy(session), hall)
        create_actors(session, hall)
        with self.assertRaises(ValueError): create_actors(session, hall)
        self.assertEqual(len(startup.actors), 10)

    def test_invalid_members_fail_atomically(self):
        for change in ('missing', 'detached', 'duplicate_position', 'faction', 'type', 'hero', 'status', 'role'):
            startup, session, hall = playing_session()
            members = list(session.selection.members.values())
            if change == 'missing': session.selection.members.pop(members[-1][0])
            if change == 'detached': session.bootstrap.game_info[b'mem'][-1] = dict(members[-1])
            if change == 'duplicate_position': members[-1][5] = 1
            if change == 'faction': members[-1][11] = 1
            if change == 'type': members[-1][4] = 1
            if change == 'hero': members[-1][7] = 999999
            if change == 'status': members[-1][6] = 1
            if change == 'role': members[0][28] += 1
            with self.subTest(change=change), self.assertRaises(ValueError): create_actors(session, hall)
            self.assertEqual(startup.actors, {})

    def test_requires_tick_and_cleanup_retains_no_actors(self):
        _, session, hall = ready_session()
        with self.assertRaises(ValueError): create_actors(session, hall)
        startup = Startup.create(session, hall)
        with self.assertRaises(ValueError): create_actors(session, hall)
        startup.start(session, hall)
        player = copy.deepcopy(session.player)
        create_actors(session, hall)
        self.assertEqual(session.player, player)
        session.close()
        self.assertEqual(startup.actors, {})
