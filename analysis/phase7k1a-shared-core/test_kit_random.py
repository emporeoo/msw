"""Deterministic local stream and source RollChance rounding; no original-seed parity claim."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.kit_random import MatchRandom
from server.combat_gateway.combat_damage import UnsupportedCombat
import verify_modifier_branches


class MatchRandomTests(unittest.TestCase):
    def test_local_integer_seed_stream_and_match_isolation(self):
        first, second = MatchRandom(0), MatchRandom(0)
        expected = [.8444218515250481, .7579544029403025, .420571580830845]
        self.assertEqual([first.uniform(0, 1) for _ in expected], expected)
        self.assertEqual(second.uniform(0, 1), expected[0])
        self.assertEqual((first.draws, second.draws), (3, 1))

    def test_roll_truncates_and_includes_equality_without_skipping_boundary_draws(self):
        rng = MatchRandom(1)
        with patch.object(rng._generator, 'random', return_value=.1234):
            self.assertTrue(rng.roll_chance(.12349))
            self.assertFalse(rng.roll_chance(.12339))
        self.assertFalse(rng.roll_chance(0))
        self.assertTrue(rng.roll_chance(1))
        self.assertEqual(rng.draws, 4)
        with patch.object(rng._generator, 'random', return_value=0):
            self.assertTrue(rng.roll_chance(0))

    def test_invalid_input_does_not_consume_random_state(self):
        rng = MatchRandom(7)
        for value in (float('nan'), float('inf'), True, '0.5'):
            with self.assertRaises(ValueError):
                rng.roll_chance(value)
        with self.assertRaises(ValueError):
            rng.roll_chance(1e308)
        with self.assertRaises(ValueError):
            rng.uniform(-1e308, 1e308)
        self.assertEqual(rng.draws, 0)
        for seed in (-1, 2 ** 64, True, '7'):
            with self.assertRaises(ValueError):
                MatchRandom(seed)

    def test_match_snapshot_and_seed_cannot_change_after_attachment(self):
        combat, _ = match(False)
        try:
            core = combat.enable_kits(seed=7)
            self.assertIs(combat.enable_kits(seed=7), core)
            core.random.roll_chance(.5)
            self.assertEqual(core.snapshot()['random']['draws'], 1)
            self.assertEqual(core.snapshot()['random']['seed'], 7)
            with self.assertRaises(UnsupportedCombat):
                combat.enable_kits(seed=8)
            for seed in (True, 7.0):
                with self.assertRaises(ValueError):
                    combat.enable_kits(seed=seed)
        finally:
            combat.close()

    def test_pinned_modifier_successful_return_control_flow(self):
        self.assertEqual(verify_modifier_branches.TARGET.read_bytes(), verify_modifier_branches.derive())


if __name__ == '__main__':
    unittest.main()
