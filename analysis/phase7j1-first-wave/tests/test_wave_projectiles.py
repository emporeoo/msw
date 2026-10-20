"""Launched core-bullet provenance survives shooter death, without reviving the unit."""
from copy import copy
import importlib.util
from pathlib import Path
import unittest

from server.combat_gateway.combat_damage import UnsupportedCombat

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('j1_projectile_golden_fixture', PHASE / 'golden_wave.py')
golden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(golden)


class LaunchedProjectileTests(unittest.TestCase):
    def test_deleted_shooter_kills_soldier_and_keeps_source_reward_faction(self):
        combat, runtime = golden.fixture.full_match()
        golden.fixture.drive(runtime, 10066)
        shooter = next(u for u in combat.wave_units.values() if u.faction == 1 and u.sub_type == 41)
        victim = next(u for u in combat.wave_units.values() if u.faction == 2)
        attacks = combat.soldier_combat
        shooter.x, shooter.z, victim.x, victim.z = 0., 0., 30., 0.
        victim.health = 30
        self.assertTrue(attacks.cast(shooter, victim, combat.tick))
        attacks.advance_animations(combat.tick + 256)
        missile = next(m for m in attacks.missiles if m.unit is shooter)
        with self.assertRaisesRegex(UnsupportedCombat, 'unregistered launched'):
            combat.wave_damage(shooter, victim, 61, 204000, missile=copy(missile))
        with self.assertRaisesRegex(UnsupportedCombat, 'unregistered launched'):
            combat.wave_damage(shooter, victim, 61, 204000, missile=missile)
        shooter.health, shooter.is_dead = 0, True
        attacks.remove(shooter.guid)
        combat.wave_units.pop(shooter.guid)
        combat.units.pop(shooter.guid)
        self.assertIn(missile, attacks.missiles)
        self.assertIsNone(attacks.trusted_caster(shooter.guid))
        attacks.advance_bullets(missile.due)
        combat._drain_deaths()
        self.assertTrue(victim.is_dead)
        self.assertEqual(shooter.guid, victim.credited_killer)
        self.assertEqual('soldier', combat.deaths[-1]['killer_kind'])
        self.assertEqual(52, combat.exp_soldier_pool[shooter.faction])
        self.assertEqual([], attacks.missiles)
        self.assertIsNone(attacks.trusted_caster(shooter.guid))
        combat.close()
        self.assertEqual({}, attacks.damage_contexts)


if __name__ == '__main__':
    unittest.main()
