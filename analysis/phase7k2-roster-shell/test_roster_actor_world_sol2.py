"""Internal source-roster actor/world/equipment path; selected-member fixtures only."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k1a-shared-core'))
from test_roster_runtime import DATA
from test_kit_core_v2 import request
from server.combat_gateway.actors import create_actors, NAMES
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.static_world import StaticWorld
from server.combat_gateway.hero_attributes import HeroAttributes
from server.combat_gateway.match_economy import CODES
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_actors import playing_session
from server.combat_gateway.tests.test_selection_accept import unpack


class RosterActorWorld(unittest.TestCase):
    def test_all91_actor_birth_world_stats_learning_and_equipment(self):
        for hid in DATA['accepted_heroes']:
            with self.subTest(hero=hid):
                startup, session, hall = playing_session()
                player, allocation = deepcopy(session.player), deepcopy(session.allocation)
                combat = None
                try:
                    # Explicit selected-member fixture; no client selection/ownership claim.
                    member = session.selection.members[session.member_guid]
                    member[7], member[1] = hid, b'Roster fixture'
                    actors = create_actors(session, hall, roster_shells=True)
                    actor = actors[0]
                    self.assertEqual(unpack(actor.frame())[0:2], [1, session.member_guid])
                    self.assertEqual(unpack(actor.frame())[-2:], [hid, 222])
                    world = StaticWorld.create(session, hall)
                    frames = world.create_heroes(session, hall, roster_shells=True)
                    birth = next(unpack(frame) for name, frame in frames
                                 if name == 'NotifyCreateUnit' and unpack(frame)[0] == 11)
                    self.assertEqual((birth[1], birth[10], birth[-1]), (hid, actor.guid, 245))
                    self.assertIn([unit_ref(11), 246], [unpack(frame) for _, frame in frames])
                    world.create_buildings(session, hall)
                    world.init_grasses(session, hall)
                    combat = world.init_combat(session, hall)
                    hero = combat.heroes[11]
                    self.assertEqual((hero.unit_id, hero.actor_guid, hero.model_radius),
                                     (hid, actor.guid, DATA['heroes'][str(hid)]['model_radius']))
                    combat.enable_kits()
                    combat.economy.add_unit_exp(hero, 10 ** 8)
                    expected = HeroAttributes.from_row(DATA['heroes'][str(hid)], 18, CODES)
                    self.assertEqual(hero.attributes.mods, expected.mods)
                    for slot in list(hero.spell_up_lv):
                        while hero.spell_point and slot in hero.spell_up_lv:
                            self.assertTrue(combat.kits.learn(11, slot))
                    movement = Movement(11, actor.guid, hero.x, hero.z, 36)
                    combat.attacks.bind_owner(movement)
                    combat.runtime.register_lane(movement, hero.faction)
                    base = hero.attack_damage
                    result = combat.equipment.receive(request(unit_ref(11), 1001, 496), movement)
                    self.assertTrue(result['applied'], result)
                    self.assertGreater(hero.attack_damage, base)
                    self.assertTrue(combat.equipment.receive(request(unit_ref(11), 0, 497), movement)['applied'])
                    self.assertEqual(hero.attack_damage, base)
                    self.assertEqual(combat.equipment.slots(11), [None] * 6)
                    self.assertTrue(hero.attributes.matches(hero))
                    self.assertEqual(session.player, player)
                    self.assertEqual(session.allocation, allocation)
                finally:
                    session.close()
                self.assertTrue(combat.closed)
                self.assertIsNone(world.combat)
                self.assertFalse(world.heroes)
                self.assertFalse(startup.actors)

    def test_default_actor_domain_remains_unchanged_for_named_new_hero(self):
        startup, session, hall = playing_session()
        self.addCleanup(session.close)
        hid = next(hid for hid in DATA['accepted_heroes'] if str(hid) not in NAMES)
        member = session.selection.members[session.member_guid]
        member[7], member[1] = hid, b'Roster fixture'
        with self.assertRaises(ValueError):
            create_actors(session, hall)
        self.assertFalse(startup.actors)

    def test_internal_mode_rejects_unknown_hero_missing_name_and_nonboolean_mode_atomically(self):
        hid = next(hid for hid in DATA['accepted_heroes'] if str(hid) not in NAMES)
        for hero, name, mode in ((999999, b'Roster fixture', True), (hid, b'', True), (hid, b'Roster fixture', 1)):
            with self.subTest(hero=hero, name=name, mode=mode):
                startup, session, hall = playing_session()
                try:
                    member = session.selection.members[session.member_guid]
                    member[7], member[1] = hero, name
                    with self.assertRaises(ValueError):
                        create_actors(session, hall, roster_shells=mode)
                    self.assertFalse(startup.actors)
                finally:
                    session.close()

    def test_internal_mode_refuses_shared_match_before_actor_mutation(self):
        startup, session, hall = playing_session()
        self.addCleanup(session.close)
        shared = SimpleNamespace(member_guids=session.expected_humans(hall))
        with patch.object(hall, 'shared_match', shared, create=True):
            with self.assertRaises(ValueError):
                create_actors(session, hall, roster_shells=True)
        self.assertFalse(startup.actors)
