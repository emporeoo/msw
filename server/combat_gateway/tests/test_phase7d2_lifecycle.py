import json
from pathlib import Path
import unittest

from server.combat_gateway.building_lifecycle import (
    BUILDING, ReleaseEffect, release, release_effect, tower_cure_positions)
from server.combat_gateway.collision import MapGrid
from server.combat_gateway.dynamic_obstacles import DynamicObstacles

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7d2-removal-lifecycle'
CATALOG = json.loads((ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json').read_text())
PLACEMENTS = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text(encoding='utf8'))['buildings']
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def world():
    grids = {(faction, layer): MapGrid(0, 0, 4, 30, 30, bytes(900), layer=layer)
             for faction in (1, 2) for layer in (0, 3)}
    return DynamicObstacles(grids, {27: {(1, 0): (310, 340), (2, 0): (310, 340)},
                                    31: {(1, 0): (400,), (2, 0): (400,)}})


class StaticFootprintTests(unittest.TestCase):
    def test_catalog_release_never_removes_collision(self):
        self.assertEqual(len(CATALOG), 42)
        for row in CATALOG:
            effect = release_effect(BUILDING, row['sub_type'], row['mapper']['radius'])
            self.assertTrue(effect.disable_query and effect.sight_zero)
            self.assertFalse(effect.remove_building, row)
            self.assertFalse(effect.collision_cells_removed, row)
            self.assertEqual(effect.collision_until_teardown, row['mapper']['radius'] > 0)

    def test_query_disable_and_sight_loss_do_not_mutate_world(self):
        state = world()
        state.add(27)
        cells, revision = bytes(state.grid(1, 0).cells), state.revision
        for sub_type in (61, 631, 632, 633, 64, 65, 66):
            effect = release(state, 27, BUILDING, sub_type, 6.0)
            self.assertTrue(effect.disable_query)
        self.assertEqual(state.revision, revision)
        self.assertEqual(bytes(state.grid(1, 0).cells), cells)
        self.assertFalse(state.grid(1, 0).clear(*state.grid(1, 0).center(310)))

    def test_teardown_only_is_not_gameplay_removal(self):
        tower = release_effect(BUILDING, 631, 6.0)
        self.assertEqual(tower, ReleaseEffect(True, True, False, False, True))
        well = release_effect(BUILDING, 64, 0.0)
        self.assertFalse(well.collision_until_teardown or well.collision_cells_removed)


class RemovableSubtypeTests(unittest.TestCase):
    def test_source_list_and_native_radius_gate(self):
        self.assertTrue(release_effect(BUILDING, 68, 4.0).collision_cells_removed)
        self.assertTrue(release_effect(BUILDING, 35, 3.0).collision_cells_removed)
        cure = release_effect(BUILDING, 73, 0.0)
        self.assertTrue(cure.remove_building)
        self.assertFalse(cure.collision_cells_removed or cure.collision_until_teardown)
        boom = release_effect(13, 74, 0.0)
        self.assertEqual(boom, ReleaseEffect(False, False, False, False, False))

    def test_only_listed_shapes_mutate_and_duplicates_are_idempotent(self):
        state = world()
        state.add(31)
        self.assertTrue(release(state, 31, BUILDING, 68, 4.0).collision_cells_removed)
        self.assertTrue(state.grid(1, 0).clear(*state.grid(1, 0).center(400)))
        revision = state.revision
        release(state, 31, BUILDING, 68, 4.0)
        self.assertEqual(state.revision, revision)

    def test_invalid_input_fails_closed(self):
        for args in ((2, 61, 6.0), (BUILDING, 61, -1.0), (BUILDING, 61, float('nan'))):
            with self.assertRaises(ValueError):
                release_effect(*args)
        state = world()
        with self.assertRaises(ValueError):
            state.add(950000)


class TowerCureTests(unittest.TestCase):
    def test_cures_follow_tier1_delay_show_towers(self):
        cures = tower_cure_positions(CATALOG, PLACEMENTS)
        inputs = json.loads((PHASE / 'lifecycle_probe_inputs.json').read_text())['cures']
        self.assertEqual(len(cures), 6)
        self.assertEqual([c['tower_id'] for c in cures], [c['tower_id'] for c in inputs])
        for ours, probed in zip(cures, inputs):
            self.assertEqual((ours['x'], ours['z'], ours['radius']),
                             (probed['mapper']['x'], probed['mapper']['z'], probed['mapper']['radius']))

    def test_native_cure_lifecycle_is_collision_neutral(self):
        record = json.loads((PHASE / 'native_lifecycle_validation.json').read_text())
        self.assertEqual(record['native_sha256'], NATIVE)
        self.assertEqual(record['tolerance'], 0)
        self.assertTrue(all(record['cure_invariants'].values()), record['cure_invariants'])
        self.assertEqual(len(record['cures']), 6)
        self.assertTrue(record['cure_movement']['native_present_equals_absent'])
        self.assertEqual(record['cure_movement']['server_maximum_error'], 0)


class NativeCallerTests(unittest.TestCase):
    def test_only_binding_and_teardown_delete_buildings(self):
        record = json.loads((PHASE / 'native_callers.json').read_text())
        self.assertEqual(record['library_sha256'], NATIVE)
        sites = {row['site']: row for row in record['remove_manager_0xa6fc20']}
        self.assertEqual(set(sites), {'0xa26348', '0xa262f8', '0xa26204'})
        self.assertIn('BuildingManager', sites['0xa26348']['manager'])
        self.assertNotIn('Building', sites['0xa262f8']['manager'] + sites['0xa26204']['manager'])
        dispatch = record['slot_0x80_virtual_dispatch']
        self.assertTrue(dispatch['all_in_binding_range'])
        self.assertEqual(dispatch['on_mapper_object'], ['0xa145e0 in RemoveBuilding binding'])
        self.assertEqual(record['python_callers']['RemoveBuilding'],
                         ['gcore/components/unit_comp.py unitReleaseForMapper:424 (subtypes 68/35/74/73)'])


class TraceResetTests(unittest.TestCase):
    def test_native_mutation_keeps_cached_traces(self):
        record = json.loads((PHASE / 'native_lifecycle_validation.json').read_text())
        by_kind = record['mutation_without_trace_reset']['by_kind']
        self.assertFalse(record['mutation_without_trace_reset']['native_errors'])
        self.assertTrue(record['mutation_without_trace_reset']['native_observer_unaffected'])
        for kind in ('midrun', 'observer', 'restore-moving'):
            self.assertEqual(by_kind[kind]['no_reset_exact'], by_kind[kind]['cases'])
        self.assertLess(by_kind['midrun']['production_exact'], by_kind['midrun']['cases'])
        self.assertLess(by_kind['observer']['production_exact'], by_kind['observer']['cases'])

    def test_stopped_unit_push_out_is_only_a_timing_deviation(self):
        record = json.loads((PHASE / 'native_lifecycle_validation.json').read_text())
        stopped = record['mutation_without_trace_reset']['by_kind']['stopped-restore']
        self.assertEqual(stopped['no_reset_mismatch_frames'], [5])
        self.assertEqual(stopped['no_reset_last_mismatch_frames'], [14])


if __name__ == '__main__':
    unittest.main()
