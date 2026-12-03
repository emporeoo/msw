"""Integrity of the v11 multi-mover capture and the scripted v1 consistency check."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import rehash_sweep_v11 as v11
import selection_consistency_v9 as consistency


class RehashV11(unittest.TestCase):
    def test_comparison_regenerates(self):
        expected = (HERE / 'rehash_comparison_v11.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(v11.compare(), indent=2) + '\n', expected)

    def test_alternatives_rejected(self):
        summary = json.loads((HERE / 'rehash_comparison_v11.json').read_text())['summary']
        self.assertEqual(summary['primary'], 10)
        for variant in ('registration-order', 'reverse-key-order', 'no-update-rehash'):
            self.assertLess(summary[variant], 10, variant)

    def test_v1_rotated_layouts(self):
        self.assertEqual(consistency.v1(), (24, 48))


if __name__ == '__main__':
    unittest.main()
