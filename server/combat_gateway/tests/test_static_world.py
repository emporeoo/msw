import copy
import math
import unittest

import msgpack

from server.combat_gateway.actors import create_actors
from server.combat_gateway.map_init import map_init_frame
from server.combat_gateway.static_world import DATA, StaticWorld, vector
from server.combat_gateway.tests.test_actors import playing_session
from server.combat_gateway.tests.test_selection_accept import unpack


def world_session():
    startup, session, hall = playing_session()
    create_actors(session, hall)
    return StaticWorld.create(session, hall), startup, session, hall


class StaticWorldTests(unittest.TestCase):
    def test_heroes_use_installed_born_positions_and_separate_ids(self):
        world, startup, session, hall = world_session()
        frames = world.create_heroes(session, hall)
        self.assertEqual([unpack(f)[-1] for _, f in frames], [245, 246] + [245] * 9)
        self.assertEqual([h['guid'] for h in world.heroes], list(range(11, 21)))
        self.assertEqual([h['actor_guid'] for h in world.heroes], list(range(1, 11)))
        self.assertEqual([h['unit_id'] for h in world.heroes], [a.hero_id for a in startup.actors.values()])
        for i, hero in enumerate(world.heroes):
            x, angle, z = DATA['born'][i]
            self.assertEqual((hero['x'], hero['z'], hero['yaw']), (float(x), float(z), round(-math.radians(angle), 2)))
        self.assertEqual(unpack(frames[1][1]), [msgpack.ExtType(43, b'11'), 246])

    def test_245_exact_source_argument_order_types_and_initial_stats(self):
        world, _, session, hall = world_session()
        _, frame = world.create_heroes(session, hall)[0]
        values = unpack(frame)
        self.assertEqual(len(values), 22)
        self.assertEqual(values[:5], [11, 1001, 1, -495.0, -519.0])
        self.assertAlmostEqual(values[5], -0.17)
        self.assertEqual(values[6], [True, True])
        base, mods = values[7:9]
        self.assertEqual(base, {2: 214000, 7: 2, 10: 1, 8: 0, 12: None, 17: 0, 18: 0,
                               6: {0: False, 1: 0}, 0: 1, 1: 0, 3: 330.0, 13: 0, 4: 300,
                               5: 300, 9: False, 15: False, 19: True})
        self.assertEqual(mods[6], 2140000)
        self.assertEqual(mods[3], [650, 1001])
        self.assertEqual(values[9:], [False, 1, True, [10009, 10005], None, None, 0, None, 0, True, 0, True, 245])
        self.assertTrue(all(type(v) is float for v in values[3:6]))
        self.assertTrue(all(type(k) is int for k in base))
        self.assertIn(bytes.fromhex('ca'), frame.payload)

    def test_order_guards_and_duplicates(self):
        world, _, session, hall = world_session()
        with self.assertRaises(ValueError): map_init_frame(session, hall)
        with self.assertRaises(ValueError): world.create_buildings(session, hall)
        with self.assertRaises(ValueError): world.init_grasses(session, hall)
        world.create_heroes(session, hall)
        with self.assertRaises(ValueError): world.create_heroes(session, hall)
        with self.assertRaises(ValueError): map_init_frame(session, hall)
        world.create_buildings(session, hall)
        with self.assertRaises(ValueError): world.create_buildings(session, hall)
        with self.assertRaises(ValueError): map_init_frame(session, hall)
        world.init_grasses(session, hall)
        with self.assertRaises(ValueError): world.init_grasses(session, hall)
        self.assertEqual(map_init_frame(session, hall).encode().hex(), '0800000008000a0491cd0199')
        with self.assertRaises(ValueError): map_init_frame(session, hall)

    def test_buildings_grasses_count_order_and_wire_vectors(self):
        world, _, session, hall = world_session()
        world.create_heroes(session, hall)
        frames = world.create_buildings(session, hall)
        self.assertEqual(len(world.buildings), 42)
        self.assertEqual([unpack(f)[-1] for _, f in frames], [245] * 42 + [350])
        self.assertEqual(world.buildings[0]['unit_id'], 4065)
        self.assertEqual((world.buildings[0]['x'], world.buildings[0]['z']), (-452.0, -212.0))
        self.assertEqual(world.buildings[0]['yaw'], -4.71)
        delays = unpack(frames[-1][1])[0]
        self.assertIn([21, 6000], delays)
        grasses = world.init_grasses(session, hall)
        self.assertEqual(len(grasses), 100)
        values = [unpack(f) for _, f in grasses]
        self.assertEqual([v[0] for v in values], sorted(v[0] for v in values))
        self.assertTrue(all(v[1] == 1 and v[-2:] == [16, 325] and type(v[3]) is bytes for v in values))
        self.assertEqual(values[0][2].code, 44)
        position = DATA['grasses'][0]['position']
        self.assertEqual(msgpack.unpackb(values[0][2].data), [int(v * 100) for v in position])
        self.assertEqual(vector((-1.234, 0.16, 3.456)).code, 44)
        guids = [r['guid'] for r in world.heroes + world.buildings]
        self.assertEqual(len(set(guids)), 52)

    def test_stale_owner_and_changed_hero_rejected(self):
        world, _, session, hall = world_session()
        with self.assertRaises(ValueError): world.create_heroes(copy.copy(session), hall)
        human = next(m for m in session.selection.members.values() if m[4] == 1)
        human[7] = 1002
        with self.assertRaises(ValueError): world.create_heroes(session, hall)
        self.assertEqual(world.heroes, [])

    def test_no_sql_profile_mutation_and_disconnect_cleanup(self):
        world, startup, session, hall = world_session()
        player, allocation = copy.deepcopy(session.player), copy.deepcopy(session.allocation)
        world.create_heroes(session, hall)
        world.create_buildings(session, hall)
        world.init_grasses(session, hall)
        map_init_frame(session, hall)
        self.assertEqual(session.player, player)
        self.assertEqual(session.allocation, allocation)
        self.assertTrue(startup.post_map_init_boundary)
        session.close()
        self.assertEqual(world.heroes + world.buildings + world.grasses, [])
        self.assertIsNone(startup.world)
        self.assertFalse(startup.map_init_sent)
