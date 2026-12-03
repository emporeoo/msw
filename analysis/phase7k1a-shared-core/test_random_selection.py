"""Source float-index selection algorithms with repeatable replacement-server integer seeds."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from server.combat_gateway.kit_random import MatchRandom
import extract_core_data


class RandomSelection(unittest.TestCase):
    def test_choice_and_small_randint_use_float_draws(self):
        rng = MatchRandom(0)
        self.assertEqual(rng.choice(['a', 'b', 'c']), 'c')
        self.assertEqual(rng.randint(1, 10), 8)
        self.assertEqual(rng.draws, 2)
        with patch.object(rng._generator, 'random', return_value=.999999):
            self.assertEqual(rng.randint(-2, 2), 2)
        with patch.object(rng._generator, 'random', return_value=0):
            self.assertEqual(rng.randint(-2, 2), -2)

    def test_shuffle_source_reverse_swaps_and_in_place_return(self):
        rng = MatchRandom(0)
        values = [0, 1, 2, 3]
        self.assertIsNone(rng.shuffle(values))
        self.assertEqual((values, rng.draws), ([1, 0, 2, 3], 3))

    def test_sample_pool_and_cap_to_population(self):
        rng = MatchRandom(0)
        self.assertEqual(rng.sample(range(5), 3), [4, 3, 1])
        self.assertEqual(rng.draws, 3)
        rng = MatchRandom(0)
        self.assertEqual(rng.sample([0, 1, 2], 99), [2, 1, 0])
        self.assertEqual(rng.sample([], 5), [])
        self.assertEqual(rng.draws, 3)

    def test_large_population_sample_retries_collisions(self):
        rng = MatchRandom(0)
        with patch.object(rng._generator, 'random', side_effect=[0, 0, .5]):
            self.assertEqual(rng.sample(list(range(100)), 2), [0, 50])
        self.assertEqual(rng.draws, 3)

    def test_large_integer_range_uses_source_bit_rejection(self):
        rng = MatchRandom(0)
        with patch.object(rng._generator, 'getrandbits', side_effect=[2 ** 54 - 1, 42]) as bits:
            self.assertEqual(rng.randint(10, 10 + 2 ** 53), 52)
            self.assertEqual(bits.call_args_list[0].args, (54,))
        self.assertEqual(rng.draws, 2)

    def test_invalid_empty_inputs_follow_source_draw_boundaries(self):
        rng = MatchRandom(0)
        for bounds in ((1, 0), (1.5, 2)):
            with self.assertRaises(ValueError):
                rng.randint(*bounds)
        with self.assertRaises(ValueError):
            rng.sample([1], -1)
        self.assertEqual(rng.draws, 0)
        with self.assertRaises(IndexError):
            rng.choice([])
        self.assertEqual(rng.draws, 1)

    def test_promoted_python2_random_source_hash_is_pinned(self):
        source = extract_core_data.source_module()
        path, _ = source.view.resolve('lib/random.py')
        self.assertEqual(extract_core_data.sha(path), extract_core_data.EXTRA_SOURCES['lib/random.py'])


if __name__ == '__main__':
    unittest.main()
