"""OVER freezes actual queued creation, an active cast and a launched siege missile."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tower_combat import DATA as TOWERS

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('j2_boundary_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
spec = importlib.util.spec_from_file_location('j2_boundary_helpers', PHASE / 'tests/test_continuous_gameplay.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


class ContinuousBoundaryTests(unittest.TestCase):
    def test_over_queued_creation_active_melee_and_siege_flight(self):
        for mode in ('queued', 'cast', 'flight'):
            with self.subTest(mode=mode):
                combat, runtime = fixture.full_match()
                recorder = runtime.register_consumer('seal')
                if mode == 'queued':
                    combat.waves.push_due(8000)
                    self.assertTrue(any(combat.waves.queues))
                    at = 8000
                else:
                    attacker = helpers.create(combat, 4120 if mode == 'flight' else 4126, 10)
                    victim = helpers.create(combat, 4122, 10, faction=2)
                    for unit in (attacker, victim):
                        helpers.pause(combat, unit)
                    victim.x, victim.z = attacker.x + 30 if mode == 'flight' else attacker.x + 10, attacker.z
                    self.assertTrue(combat.soldier_combat.cast(attacker, victim, 0))
                    at = 0
                    if mode == 'flight':
                        combat.soldier_combat.advance_animations(266)
                        at = 266
                        self.assertEqual(len(combat.soldier_combat.missiles), 1)
                    else:
                        self.assertEqual(len(combat.soldier_combat.casts), 1)
                self.assertTrue(combat.match_end.kill_base(34, at))
                before = deepcopy((combat.waves.trace, combat.soldier_combat.results,
                    fixture.positions(combat), combat.gold_rows(), combat.exp_soldier_pool))
                runtime.advance_to(at + 1000)
                self.assertTrue(combat.game_over)
                self.assertEqual(runtime.total_tick, at)
                self.assertEqual(before, (combat.waves.trace, combat.soldier_combat.results,
                    fixture.positions(combat), combat.gold_rows(), combat.exp_soldier_pool))
                self.assertEqual(1, sum(name == 'NotifyGameOver' for _, _, name, _ in runtime.journal))
                combat.close()
                self.assertFalse(combat.waves.trace or combat.waves.notified)
                self.assertFalse(combat.waves.scheduler.pending_enhance)
                self.assertFalse(combat.soldier_combat.results or combat.soldier_combat.missiles)
                self.assertFalse(combat.economy.mod_queue)

    def test_level_cap_and_special_tower_target_selection_hit_indices(self):
        combat, runtime = fixture.full_match()
        try:
            siege = helpers.create(combat, 4120, 80)
            super_unit = helpers.create(combat, 4126, 10)
            self.assertEqual((siege.level, siege.speed), (50, 30))
            record = combat.towers.buildings.units[24]
            for unit, distance in ((siege, 8), (super_unit, 15)):
                helpers.pause(combat, unit)
                unit.x, unit.z = record['x'] + distance, record['z']
                combat.mapper_units[unit.guid].update(x=unit.x, z=unit.z)
                combat.wave_sight.masks[unit.guid] = {1, 2}
            spell = combat.towers.spells[24]
            combat.towers.refresh_triggers([])
            self.assertEqual(combat.towers._find_attack_target(spell)['guid'], super_unit.guid)
            for now in range(66, 4001, 66):
                combat.advance(now, delta_ms=66)
            hits = [row for row in combat.towers.results if row['event'] == 'hit' and row.get('victim') == super_unit.guid]
            self.assertTrue(hits)
            self.assertTrue(all(row['proto_index'] == 3 for row in hits))
            combat.soldier_combat.remove(super_unit.guid)
            combat.soldier_ai.remove(super_unit.guid)
            combat.ai_movement.remove(super_unit.guid)
            combat.wave_sight.remove(super_unit.guid)
            combat.wave_units.pop(super_unit.guid, None)
            combat.units.pop(super_unit.guid, None)
            for now in range(4026, 7001, 66):
                combat.advance(now, delta_ms=66)
            hits = [row for row in combat.towers.results if row['event'] == 'hit' and row.get('victim') == siege.guid]
            self.assertTrue(hits)
            self.assertTrue(all(row['proto_index'] == 2 for row in hits))
        finally:
            combat.close()

    def test_super_soldier_approaches_building_using_retained_inferred_edge(self):
        combat, runtime = fixture.full_match()
        try:
            unit = helpers.create(combat, 4126, 10)
            target = combat.towers.target(24)
            combat.ai_movement.stop(unit.guid)
            unit.x, unit.z = target.x + target.model_radius + 10, target.z
            combat.mapper_units[unit.guid].update(x=unit.x, z=unit.z)
            combat.wave_sight.masks[unit.guid] = {1, 2}
            combat.soldier_ai.poll_triggers(100)
            state = combat.soldier_ai.states[unit.guid]
            self.assertIn(target.guid, state.attack_enemies)
            self.assertEqual(unit.model_radius, 4.5)
            self.assertTrue(combat.soldier_combat.casts)
        finally:
            combat.close()
