import importlib.util
from pathlib import Path
import unittest

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('j1_wave_movement_replay', PHASE / 'replay_wave_movement.py')
replay_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay_module)


class WaveMovementTests(unittest.TestCase):
    def test_new_native_exact_cases_and_explicit_residuals(self):
        result = replay_module.replay()
        rows = {row['case']: row for row in result['cases']}
        exact = {'M1-mid-F2', 'M4-check-location', 'M5-two-movers-forward',
                 'M5-two-movers-reverse', 'M6-clear-stationary-chase', 'M8-clear-location-distance'}
        self.assertEqual({name for name, row in rows.items() if row['exact']}, exact)
        self.assertEqual(rows['M1-mid-F1']['record_mismatch_frames'], [])
        self.assertEqual(rows['M1-mid-F1']['max_position_error'], 3.0517578125e-05)
        self.assertEqual(rows['M2-stationary-chase']['max_position_error'], 2.)
        self.assertEqual(rows['M3-moving-target-chase']['max_position_error'], 9.252026280140187)
        self.assertEqual(rows['M7-clear-moving-chase']['max_position_error'], 6.018140848639504)

    def test_initial_visibility_and_later_enter_leave(self):
        combat, unit, runtime = replay_module.pattern.fixture()
        combat.wave_units[unit.guid] = unit
        from server.combat_gateway.wave_sight import WaveSight
        combat.wave_sight = WaveSight(combat)
        combat.wave_sight.masks[unit.guid] = {2}
        movement = combat.ai_movement
        self.assertTrue(movement.move_path(unit.guid, [dict(x=-442., z=-340.)]))
        self.assertEqual(set(dict(movement.step(66))), {2})
        self.assertTrue(movement.set_visibility(unit.guid, 1, True))
        rows = dict(movement.step(67))[1]
        self.assertEqual([row[1] for row in rows], [4, 1])
        self.assertTrue(movement.set_visibility(unit.guid, 1, False))
        self.assertEqual(dict(movement.step(67))[1][0][1:],
                         [4, rows[0][2], rows[0][3], 0])
        self.assertNotIn(1, dict(movement.step(66)))
        combat.close()

    def test_live_hero_chase_and_atomic_unknown_target(self):
        combat, unit, runtime = replay_module.pattern.fixture()
        combat.wave_units[unit.guid] = unit
        hero = combat.heroes[11]
        hero.x, hero.z = unit.x, unit.z + 45
        movement = combat.ai_movement
        self.assertFalse(movement.set_target(unit.guid, 987654321))
        self.assertEqual(movement.movers, {})
        self.assertTrue(movement.set_target(unit.guid, hero.guid))
        before = (unit.x, unit.z)
        movement.step(66)
        self.assertNotEqual((unit.x, unit.z), before)
        hero.is_dead = True
        movement.step(300)
        self.assertFalse(movement.movers[unit.guid].moving)
        combat.close()


if __name__ == '__main__':
    unittest.main()
