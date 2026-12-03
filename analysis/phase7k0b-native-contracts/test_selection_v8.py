"""Integrity of the v8 selection lifecycle evidence; reads private captures when present."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import selection_consistency_v8 as consistency
import selection_model_v8 as model
import selection_predictions_v8 as frozen


class SelectionLifecycleV8(unittest.TestCase):
    def test_frozen_comparison_regenerates(self):
        expected = (HERE / 'selection_comparison_v8.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(frozen.compare(), indent=2) + '\n', expected)

    def test_discriminating_outcomes(self):
        cases = {c['id']: c for c in json.loads((HERE / 'selection_comparison_v8.json').read_text())['cases']}
        self.assertTrue(cases['transport-timing']['matches']['primary'])
        self.assertFalse(cases['transport-timing']['matches']['deferred-transport'])
        self.assertFalse(cases['mixed-normal']['matches']['buildings-first'])
        self.assertTrue(cases['unit-cap-260']['matches']['primary'])
        self.assertFalse(cases['unit-cap-260']['matches']['no-unit-cap'])
        moveto = cases['moveto-key-order']
        self.assertFalse(moveto['matches']['primary'])  # preserved failed exact-arrival forecast
        self.assertTrue(moveto['conditional_all_frames']['primary'])
        self.assertFalse(moveto['conditional_all_frames']['registration-update-order'])

    def test_earlier_captures_stay_consistent(self):
        self.assertEqual(consistency.v3(), 6)
        self.assertEqual(consistency.v2(), 18)

    def test_cap_counts_members_only(self):
        world = model.World()
        for i in range(300):
            world.add_unit(i, float(i % 20), float(i // 20))
        members = set(range(0, 300, 2))
        self.assertEqual(len(world.circle((10., 7.), 100., members, set())), 150)
        self.assertEqual(len(world.circle((10., 7.), 100., set(range(300)), set())), 256)

    def test_unchanged_unit_is_not_rehashed(self):
        world = model.World()
        world.add_unit(1, 0., 0.)
        world.add_unit(2, 0., 0.)
        before = [list(chain) for chain in world.unit_hash.chains.values()]
        world.update({1: (0., 0.)})
        self.assertEqual([list(chain) for chain in world.unit_hash.chains.values()], before)
        world.update({1: (0.5, 0.)})
        self.assertTrue(all(chain[0] == 1 for chain in world.unit_hash.chains.values() if 1 in chain))


if __name__ == '__main__':
    unittest.main()
