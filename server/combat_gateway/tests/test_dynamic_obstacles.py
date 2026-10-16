from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from server.combat_gateway.collision import MapGrid, StaticMapper
from server.combat_gateway.dynamic_obstacles import DynamicMapperAssets, DynamicObstacles
from server.combat_gateway.mapper import MapperAssets
from server.combat_gateway.tests.test_peer_layers import playing_pair


def world():
    grids = {(faction, layer): MapGrid(0, 0, 4, 30, 30, bytes(900), layer=layer)
             for faction in (1, 2) for layer in (0, 3)}
    return DynamicObstacles(grids, {
        21: {(1, 0): (310, 340, 370), (2, 0): (310, 340, 370)},
        22: {(1, 0): (340, 370, 400), (2, 0): (340, 370, 400)},
        43: {(1, 0): (), (2, 0): (400,)},
    })


class DynamicObstacleTests(unittest.TestCase):
    def test_add_remove_restore_and_duplicate_native_identity(self):
        state = world()
        point = state.grid(1, 0).center(310)
        self.assertTrue(state.grid(1, 0).clear(*point))
        self.assertTrue(state.add(21))
        self.assertFalse(state.grid(1, 0).clear(*point))
        revision = state.revision
        self.assertFalse(state.add(21))
        self.assertEqual(state.revision, revision)
        self.assertTrue(state.remove(21))
        self.assertFalse(state.remove(21))
        self.assertTrue(state.grid(1, 0).clear(*point))
        self.assertTrue(state.add(21))
        self.assertFalse(state.grid(1, 0).clear(*point))

    def test_overlap_retains_other_obstacle_until_last_removal(self):
        state = world()
        state.add(21)
        state.add(22)
        state.remove(21)
        self.assertTrue(state.grid(1, 0).clear(*state.grid(1, 0).center(310)))
        self.assertFalse(state.grid(1, 0).clear(*state.grid(1, 0).center(340)))
        state.remove(22)
        self.assertTrue(state.grid(1, 0).clear(*state.grid(1, 0).center(340)))
        self.assertFalse(state.counts[1, 0])

    def test_removal_preserves_underlying_terrain_flags(self):
        grid = MapGrid(0, 0, 4, 30, 30, bytes([128] * 900))
        state = DynamicObstacles({(1, 0): grid}, {21: {(1, 0): (340,)}})
        state.add(21)
        state.remove(21)
        self.assertFalse(state.grid(1, 0).clear(*grid.center(340)))

    def test_faction_door_and_layer_are_independent(self):
        state = world()
        state.add(43)
        point = state.grid(1, 0).center(400)
        self.assertTrue(state.grid(1, 0).clear(*point))
        self.assertFalse(state.grid(2, 0).clear(*point))
        self.assertTrue(state.grid(2, 3).clear(*point))
        state.remove(43)
        self.assertTrue(state.grid(2, 0).clear(*point))

    def test_update_replaces_only_verified_placement_atomically(self):
        state = world()
        state.add(21)
        state.update(21, 22)
        grid = state.grid(1, 0)
        self.assertTrue(grid.clear(*grid.center(310)))
        self.assertFalse(grid.clear(*grid.center(400)))
        before = state.snapshot(), bytes(grid.cells)
        with self.assertRaisesRegex(ValueError, 'unverified'):
            state.update(21, 999)
        self.assertEqual((state.snapshot(), bytes(grid.cells)), before)
        with self.assertRaisesRegex(ValueError, 'absent'):
            state.update(22, 21)

    def test_mutation_invalidates_cached_trace_before_next_substep(self):
        state = world()
        mapper = StaticMapper(state.grid(1, 0), 38, 42, 36)
        mapper.path_angle = 0.
        mapper.path = [(100., 100.)]
        state.add(21)
        mapper.step(0, 33)
        self.assertNotEqual(mapper.path, [(100., 100.)])
        self.assertEqual(mapper.grid_revision, mapper.grid.revision)
        self.assertTrue(mapper.grid.clear(mapper.x, mapper.z))

    def test_restore_around_player_uses_native_blocked_start_correction(self):
        state = world()
        grid = state.grid(1, 0)
        mapper = StaticMapper(grid, *grid.center(340), 36)
        state.add(21)
        mapper.step(0, 33)
        self.assertTrue(grid.clear(mapper.x, mapper.z))
        self.assertNotEqual((mapper.x, mapper.z), grid.center(340))

    def test_two_owners_share_world_and_peer_disconnect_cannot_reset_it(self):
        shared, gateways = playing_pair()
        grid = MapGrid(-600, -600, 4, 300, 300, bytes(90000))
        state = DynamicObstacles({(1, 0): grid}, {27: {(1, 0): (20000,)}})
        for gateway in gateways:
            gateway.sessions.current.gameplay.movement.mapper.set_grid(state.grid(1, 0))
        first, second = gateways
        left = first.sessions.current.gameplay.movement.mapper
        right = second.sessions.current.gameplay.movement.mapper
        self.assertIs(left.grid, right.grid)
        state.add(27)
        point = grid.center(20000)
        self.assertFalse(left.grid.clear(*point))
        self.assertFalse(right.grid.clear(*point))
        state.remove(27)
        self.assertTrue(left.grid.clear(*point))
        self.assertTrue(right.grid.clear(*point))
        state.add(27)
        shared.disconnect_gateway(second, second.sessions.current)
        second.sessions.current.close()
        self.assertFalse(left.grid.clear(*point))
        left.step(0, 33)
        self.assertTrue(left.grid.clear(left.x, left.z))

    def test_world_state_has_no_sql_or_profile_persistence(self):
        shared, gateways = playing_pair()
        profiles = [deepcopy(gateway.hall.player.profile) for gateway in gateways]
        with patch('psycopg.connect', side_effect=AssertionError('runtime SQL write')):
            state = world()
            state.add(21)
            state.update(21, 22)
            state.remove(21)
            self.assertFalse(state.snapshot()['persisted'])
        self.assertEqual([gateway.hall.player.profile for gateway in gateways], profiles)

    def test_verified_dynamic_assets_reproduce_accepted_startup_bytes(self):
        directory = Path(__file__).resolve().parents[3] / 'analysis/phase7d1-dynamic-collision/private/maps'
        if not directory.exists():
            self.skipTest('private exact-client assets unavailable')
        dynamic = DynamicMapperAssets(directory)
        accepted = MapperAssets(directory)
        for key in accepted.grids:
            self.assertEqual(dynamic.world.grids[key].cells, accepted.grids[key].cells)
        self.assertEqual(len(dynamic.world.active), 42)
        dynamic.world.remove(27)
        self.assertTrue(dynamic.grid(1, 0).clear(-384.4, -384.4))
        dynamic.world.add(27)
        self.assertFalse(dynamic.grid(1, 0).clear(-384.4, -384.4))
