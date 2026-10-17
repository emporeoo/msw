from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from server.combat_gateway.building_entities import BuildingEntities, DATA
from server.combat_gateway.building_lifecycle import (
    BUILDING, cure_position, release, tower_cure_positions)
from server.combat_gateway.paired_match import PairedMatch
from server.combat_gateway.static_world import DATA as STARTUP
from server.combat_gateway.tests.test_movement import moving_session
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tests.test_static_world import world_session

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7e1-combat-entity-lifecycle'
CATALOG = DATA['buildings']


def lifecycle(**kwargs):
    world, _, session, hall = world_session()
    world.create_heroes(session, hall)
    world.create_buildings(session, hall)
    return BuildingEntities(world.buildings, STARTUP['buildings'], **kwargs)


def values(engine, faction=1, cursor=0):
    return [unpack(f) for _, f in engine.frames_since(cursor, faction)[1]]


class DelayShowTests(unittest.TestCase):
    def test_all_36_inventory_18_towers_and_18_pedestals(self):
        engine = lifecycle()
        inventory = json.loads((PHASE / 'delay_show_inventory.json').read_text())
        self.assertEqual(set(engine.delay), {r['guid'] for r in inventory})
        self.assertEqual(len(engine.delay), 36)
        self.assertEqual(sum(CATALOG[i - 21]['sub_type'] == 66 for i in engine.delay), 18)
        self.assertEqual(sum(CATALOG[i - 21]['sub_type'] in (631, 632, 633) for i in engine.delay), 18)

    def test_350_carries_relative_ms_once_after_building_creation(self):
        world, _, session, hall = world_session()
        world.create_heroes(session, hall)
        frames = world.create_buildings(session, hall)
        self.assertEqual([unpack(f)[-1] for _, f in frames], [245] * 42 + [350])
        rows, opcode = unpack(world.lifecycle.start_frame())
        self.assertEqual(opcode, 350)
        self.assertEqual(len(rows), 36)
        self.assertEqual(dict(rows), {i: d['due'] for i, d in world.lifecycle.delay.items()})

    def test_autocard_skips_construction_and_notifications(self):
        world, _, session, hall = world_session()
        world.create_heroes(session, hall)
        self.assertEqual(world.create_buildings(session, hall, is_autocard=True), [])
        self.assertEqual(world.buildings, [])
        self.assertIsNone(world.lifecycle)
        engine = lifecycle(is_autocard=True)
        engine.advance(20000)
        self.assertEqual(engine.events, [])
        self.assertEqual(engine.cures, {})

    def test_early_enemy_trigger_only_notifies_triggering_faction_before_245(self):
        engine = lifecycle()
        m = engine.mapper_buildings[23]
        engine.advance(1, [dict(faction=2, x=m['x'], z=m['z'])])
        self.assertNotIn([[23], 351], values(engine, 1))
        self.assertIn([[23], 351], values(engine, 2))
        events = [row for row in engine.events if row[1] == 'NotifyBuildingStopDelayShow'
                  and unpack(row[2])[0] == [23]]
        self.assertEqual([r[0] for r in events], [2])
        stop = next(i for i, row in enumerate(engine.events) if unpack(row[2]) == [[23], 351])
        create = next(i for i, row in enumerate(engine.events) if unpack(row[2])[0] == engine.cures[23])
        self.assertLess(stop, create)

    def test_own_hero_nonhero_dead_and_exit_do_not_trigger(self):
        engine = lifecycle()
        m = engine.mapper_buildings[23]
        engine.advance(1, [dict(faction=1, x=m['x'], z=m['z']),
                           dict(faction=2, x=m['x'], z=m['z'], unit_type=2),
                           dict(faction=2, x=m['x'], z=m['z'], is_dead=True),
                           dict(faction=2, x=m['x'] + 1000, z=m['z'])])
        self.assertNotIn(23, engine.cures)

    def test_timer_notifies_owner_only_after_enemy_early_show(self):
        engine = lifecycle()
        m = engine.mapper_buildings[23]
        engine.advance(1, [dict(faction=2, x=m['x'], z=m['z'])])
        cursor = len(engine.events)
        engine.advance(13000)
        self.assertIn([[23], 351], values(engine, 1, cursor))
        self.assertNotIn([[23], 351], values(engine, 2, cursor))
        self.assertFalse(any(v[-1] == 245 and v[0] == engine.cures[23]
                             for v in values(engine, 1, cursor)))

    def test_timer_without_trigger_notifies_both_factions_individually(self):
        engine = lifecycle()
        engine.advance(13000)
        for faction in (1, 2):
            self.assertEqual(sum(v[-1] == 351 for v in values(engine, faction)), 36)
        self.assertTrue(all(f in (1, 2) for f, n, _ in engine.events if n == 'NotifyBuildingStopDelayShow'))

    def test_relative_deadlines_and_duplicate_timer_polls(self):
        engine = lifecycle(now=5000)
        self.assertEqual(dict(unpack(engine.start_frame())[0])[37], 10000)
        engine.advance(14999)
        self.assertNotIn(37, engine.cures)
        engine.advance(15000)
        self.assertIn(37, engine.cures)
        count = len(engine.events)
        engine.advance(15000)
        self.assertEqual(len(engine.events), count)


class CureCreationTests(unittest.TestCase):
    def test_exactly_six_631s_and_authentic_unit_config(self):
        engine = lifecycle()
        engine.advance(13000)
        self.assertEqual(set(engine.cures), {23, 24, 30, 31, 37, 38})
        self.assertEqual(DATA['cure'], dict(unit_id=4999, unit_type=6, sub_type=73,
                                          radius=0.0, model_radius=7.0, sight=70.0))
        for tower, guid in engine.cures.items():
            self.assertEqual(engine.units[guid]['faction'], engine.units[tower]['faction'])
            self.assertEqual(engine.units[guid]['unit_id'], 4999)
            self.assertEqual(engine.units[guid]['actor_guid'], 0)
            self.assertGreaterEqual(guid, 66)

    def test_245_ordinary_wire_shape_and_source_base_data(self):
        engine = lifecycle()
        engine.advance(10000)
        rows = [v for v in values(engine) if v[-1] == 245]
        self.assertEqual(len(rows), 2)
        for v in rows:
            self.assertEqual(len(v), 22)
            self.assertEqual(v[1], 4999)
            self.assertEqual((v[7][10], v[7][8], v[7][2]), (6, 73, 100))
            self.assertEqual(v[10], 0)
            self.assertTrue(all(type(x) is float for x in v[3:6]))

    def test_exact_positions_match_accepted_native_probe(self):
        ours = tower_cure_positions(CATALOG, STARTUP['buildings'])
        accepted = json.loads((ROOT / 'analysis/phase7d2-removal-lifecycle/lifecycle_probe_inputs.json').read_text())['cures']
        self.assertEqual(len(ours), len(accepted))
        by_tower = {r['tower_id']: r for r in accepted}
        for r in ours:
            m = by_tower[r['tower_id']]['mapper']
            self.assertEqual((r['x'], r['z'], r['o']), (m['x'], m['z'], m['o']))

    def test_zero_orientation_requires_fallback_and_keeps_tower_direction_for_position(self):
        mapper = dict(id=99, faction=1, x=30., z=40., o=0.)
        with self.assertRaisesRegex(ValueError, 'hero orientation'):
            cure_position(mapper)
        p = cure_position(mapper, math.pi / 2)
        self.assertEqual((p['x'], p['z'], p['o']), (10., 40., math.pi / 2))
        self.assertEqual(cure_position(mapper, 0)['o'], 0)
        with self.assertRaises(ValueError):
            cure_position(mapper, float('nan'))

    def test_runtime_zero_orientation_rejected_before_partial_transition(self):
        engine = lifecycle()
        engine.mapper_buildings[23]['o'] = 0
        before = len(engine.events)
        with self.assertRaises(ValueError):
            engine._show(23, {2})
        self.assertEqual(len(engine.events), before)
        self.assertNotIn(23, engine.cures)
        self.assertEqual(engine.delay[23]['remaining'], {2})

    def test_duplicates_prevented_for_early_then_timer_and_repeated_entries(self):
        engine = lifecycle()
        m = engine.mapper_buildings[23]
        for tick in (1, 2, 3):
            engine.advance(tick, [dict(faction=2, x=m['x'], z=m['z'])])
        engine.advance(13000)
        engine.advance(20000)
        self.assertEqual(sum(v[-1] == 245 for v in values(engine)), 6)
        self.assertEqual(len(set(engine.cures.values())), 6)

    def test_keyed_mapping_accepts_reordered_placements(self):
        self.assertEqual(tower_cure_positions(CATALOG, STARTUP['buildings']),
                         tower_cure_positions(CATALOG, list(reversed(STARTUP['buildings']))))

    def test_missing_duplicate_or_wrong_catalog_fails_closed(self):
        for placements in (STARTUP['buildings'][:-1], STARTUP['buildings'] + STARTUP['buildings'][:1]):
            with self.assertRaises(ValueError): tower_cure_positions(CATALOG, placements)
        catalog = deepcopy(CATALOG)
        catalog[0]['mapper']['faction'] = 2
        with self.assertRaises(ValueError): tower_cure_positions(catalog, STARTUP['buildings'])
        catalog = deepcopy(CATALOG)
        catalog[1]['mapper']['id'] = catalog[0]['mapper']['id']
        with self.assertRaises(ValueError): tower_cure_positions(catalog, STARTUP['buildings'])
        catalog = deepcopy(CATALOG)
        catalog[0]['sub_type'] = 631
        with self.assertRaises(ValueError): tower_cure_positions(catalog, STARTUP['buildings'])


class ReleaseTests(unittest.TestCase):
    def test_release_reports_actual_remove_and_repeat_failure(self):
        world = Mock()
        world.remove.side_effect = (True, False)
        first = release(world, 1, BUILDING, 68, 4.)
        second = release(world, 1, BUILDING, 68, 4.)
        self.assertTrue(first.building_removed and first.collision_cells_removed)
        self.assertFalse(second.building_removed or second.collision_cells_removed)
        self.assertEqual(world.remove.call_count, 2)

    def test_cure_removes_object_without_cells(self):
        world = Mock()
        world.remove.return_value = True
        effect = release(world, 99, BUILDING, 73, 0.)
        self.assertTrue(effect.building_removed)
        self.assertFalse(effect.collision_cells_removed)
        world.remove.assert_called_once_with(99)

    def test_static_release_has_no_remove_call(self):
        world = Mock()
        for subtype in (61, 631, 632, 633, 64, 65, 66):
            effect = release(world, 1, BUILDING, subtype, 6.)
            self.assertFalse(effect.building_removed or effect.collision_cells_removed)
        world.remove.assert_not_called()

    def test_spell_conditional_cure_clear_and_exact_order(self):
        engine = lifecycle()
        engine.advance(13000)
        cure = engine.cures[23]
        engine.register_tower_spell(23, engine.catalog[23]['tower_spell'])
        cursor = len(engine.events)
        self.assertTrue(engine.kill_tower(23, 11))
        rows = values(engine, 1, cursor)
        self.assertEqual([r[-1] for r in rows], [248, 362, 248])
        self.assertEqual(rows[0][:2], [msgref(23), msgref(cure)])
        self.assertEqual(rows[1], [[cure], False, True, 362])
        self.assertEqual(rows[2][:2], [msgref(11), msgref(23)])
        self.assertNotIn(cure, engine.mapper_buildings)
        self.assertIn(cure, engine.units)
        self.assertNotIn(23, engine.cures)
        self.assertEqual(engine.mapper_buildings[23]['sight_day'], 0)
        self.assertEqual(engine.mapper_buildings[23]['radius'], 6.)
        self.assertFalse(any(e['collision_cells_removed'] for e in engine.effects))
        cursor = len(engine.events)
        engine.advance(13001)
        self.assertEqual(values(engine, 1, cursor), [[msgref(cure), 249], [msgref(23), 249]])
        self.assertNotIn(cure, engine.units)
        self.assertNotIn(23, engine.units)
        self.assertIn(23, engine.mapper_buildings)

    def test_arbitrary_tower_death_does_not_clear_cure(self):
        engine = lifecycle()
        engine.advance(13000)
        cure = engine.cures[23]
        cursor = len(engine.events)
        engine.kill_tower(23)
        self.assertEqual([r[-1] for r in values(engine, 1, cursor)], [248])
        self.assertEqual(engine.cures[23], cure)
        self.assertIn(cure, engine.mapper_buildings)

    def test_dead_guard_and_no_unrelated_spell_or_non_tower_death(self):
        engine = lifecycle()
        with self.assertRaises(ValueError): engine.register_tower_spell(23, -1)
        with self.assertRaises(ValueError): engine.kill_tower(27)
        engine.kill_tower(23)
        count = len(engine.events)
        self.assertFalse(engine.kill_tower(23))
        self.assertEqual(len(engine.events), count)

    def test_no_mapper_query_disabled_state_and_static_mapper_retained(self):
        engine = lifecycle()
        before = deepcopy(engine.mapper_buildings[23])
        engine.kill_tower(23)
        after = engine.mapper_buildings[23]
        self.assertEqual({k: v for k, v in after.items() if not k.startswith('sight_')},
                         {k: v for k, v in before.items() if not k.startswith('sight_')})
        self.assertNotIn('query_disabled', after)
        self.assertTrue(engine.units[23]['is_dead'])
        self.assertEqual((after['sight_day'], after['sight_night']), (0, 0))

    def test_teardown_clears_all_lifecycle_state(self):
        engine = lifecycle()
        engine.advance(13000)
        engine.close()
        self.assertFalse(engine.units or engine.mapper_buildings or engine.delay or engine.events)
        with self.assertRaises(ValueError): engine.advance(15000)


def msgref(guid):
    from server.combat_gateway.building_entities import unit_ref
    return unit_ref(guid)


class RuntimeIntegrationTests(unittest.TestCase):
    def test_proximity_uses_current_owned_hero_position(self):
        start, startup, session, hall = moving_session()
        engine = startup.world.lifecycle
        m = engine.mapper_buildings[24]
        start.movement.x, start.movement.z = m['x'], m['z']
        frames = start.update(session, hall, 66)
        self.assertIn([[24], 351], [unpack(f) for _, f in frames])
        self.assertIn(24, engine.cures)
        session.close()

    def test_actual_static_masks_and_cure_crossing_traces_unchanged_after_release(self):
        from server.combat_gateway.collision import StaticMapper
        from server.combat_gateway.mapper import MapperAssets
        assets = MapperAssets(ROOT / 'analysis/phase7c9-collision-replication/private/maps')
        engine = lifecycle()
        cases = json.loads((ROOT / 'analysis/phase7d2-removal-lifecycle/lifecycle_probe_inputs.json').read_text())
        cases = cases['cure_movement'] if 'cure_movement' in cases else cases['movement']
        def traces():
            results = []
            for row in cases:
                grid = assets.grid(row['faction'], 0)
                mapper = StaticMapper(grid, *row['start'], row['speed'])
                results.append([mapper.step(row['angle'], 33) for _ in range(row['frames'])])
            return results
        masks = {key: bytes(grid.cells) for key, grid in assets.grids.items()}
        before = traces()
        engine.advance(13000)
        engine.register_tower_spell(37, engine.catalog[37]['tower_spell'])
        engine.kill_tower(37, 11)
        engine.advance(13001)
        self.assertEqual(masks, {key: bytes(grid.cells) for key, grid in assets.grids.items()})
        self.assertEqual(before, traces())
        self.assertFalse(assets.grid(1, 0).clear(-111., -81.))

    def test_gameplay_loop_produces_six_cures_without_sql_or_profile_changes(self):
        start, startup, session, hall = moving_session()
        player, allocation = deepcopy(session.player), deepcopy(session.allocation)
        frames = []
        for now in range(100, 13200, 100):
            frames.extend(start.update(session, hall, now))
        self.assertEqual(sum(unpack(f)[-1] == 245 for _, f in frames), 6)
        self.assertEqual(sum(unpack(f)[-1] == 351 for _, f in frames), 36)
        self.assertEqual(session.player, player)
        self.assertEqual(session.allocation, allocation)
        self.assertFalse(startup.world.lifecycle.snapshot()['persisted'])
        engine = startup.world.lifecycle
        session.close()
        self.assertTrue(engine.closed)

    def test_stall_still_completes_due_delay_timers(self):
        start, startup, session, hall = moving_session()
        frames = start.update(session, hall, 20000)
        self.assertEqual(len(startup.world.lifecycle.cures), 6)
        self.assertEqual(sum(unpack(f)[-1] == 351 for _, f in frames), 36)
        session.close()

    def test_shared_match_one_registry_independent_faction_cursors(self):
        world, _, session, hall = world_session()
        world.create_heroes(session, hall)
        shared = PairedMatch()
        world.create_buildings(session, hall)
        world.lifecycle.close()
        world.lifecycle = shared.bind_building_entities(world.buildings, STARTUP['buildings'])
        world.shared_lifecycle = True
        engine = shared.bind_building_entities(world.buildings, STARTUP['buildings'])
        self.assertIs(world.lifecycle, engine)
        shared.update_lifecycle(13000, world.heroes)
        self.assertEqual(len(engine.cures), 6)
        self.assertEqual(sum(v[-1] == 245 for v in values(engine, 1)), 6)
        self.assertEqual(sum(v[-1] == 245 for v in values(engine, 2)), 6)
        world.close()
        self.assertFalse(engine.closed)
        gateway = SimpleNamespace(hall=SimpleNamespace(player_entity_id=shared.entity_ids[0]))
        shared.gateways[shared.entity_ids[0]] = gateway
        shared.disconnect_gateway(gateway, None)
        self.assertTrue(engine.closed)

    def test_recovered_sources_and_all_accepted_test_sources_are_hash_locked(self):
        for name in ('source_hashes.json', 'closure7d2_test_hashes.json', 'data_hashes.json'):
            pins = json.loads((PHASE / name).read_text())
            self.assertTrue(pins)
            for path, value in pins.items():
                expected = value['sha256'] if isinstance(value, dict) else value
                self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected, path)
        self.assertIn('recovered-client/original/py/61300108.py',
                      json.loads((PHASE / 'source_hashes.json').read_text()))

    def test_collision_and_movement_implementation_unchanged(self):
        pins = json.loads((PHASE / 'collision_source_hashes.json').read_text())
        for path, expected in pins.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected, path)
