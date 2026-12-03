"""Integrity of the v12 wells, v13 (failed) and v14 (confirmed) captures."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import force_rate_v13 as v13
import force_rate_v14 as v14
import wells_v12 as v12


class ForceRateTests(unittest.TestCase):
    def test_v14_regenerates_and_passes(self):
        expected = (HERE / 'force_rate_comparison_v14.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(v14.compare(), indent=2) + '\n', expected)
        summary = json.loads(expected)['summary']
        self.assertEqual((summary['within'], summary['event_frame_errors'], summary['landing_exact']), (16, 0, 16))

    def test_v13_failure_is_preserved(self):
        expected = (HERE / 'force_rate_comparison_v13.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(v13.compare(), indent=2) + '\n', expected)
        summary = json.loads(expected)['summary']
        self.assertEqual((summary['quantized_within'], summary['continuous_within']), (0, 0))

    def test_v12_wells_regenerate(self):
        expected = (HERE / 'wells_comparison_v12.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(v12.compare(), indent=2) + '\n', expected)
        cases = json.loads(expected)['cases']
        self.assertEqual([c['native']['is_obstacle'] for c in cases], [False, False])
        self.assertEqual([c['is_obstacle_matches'] for c in cases], [True, False])  # faction-2 forecast failed


if __name__ == '__main__':
    unittest.main()
