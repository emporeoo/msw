"""Integrity of the v9/v10 random live-domain sweep; reads ignored private captures."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import domain_sweep_v9 as v9
import domain_sweep_v10 as v10


class DomainSweep(unittest.TestCase):
    def test_v9_comparison_regenerates(self):
        expected = (HERE / 'domain_comparison_v9.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(v9.compare(), indent=2) + '\n', expected)

    def test_v10_comparison_regenerates(self):
        expected = (HERE / 'domain_comparison_v10.json').read_text(encoding='utf-8')
        self.assertEqual(json.dumps(v10.compare(), indent=2) + '\n', expected)

    def test_v9_outcomes(self):
        summary = json.loads((HERE / 'domain_comparison_v9.json').read_text())['summary']
        self.assertEqual((summary['force_landing_exact'], summary['force_branch_exact'],
                          summary['force_within_v7_bounds'], summary['force_clear_starts']), (40, 40, 40, 40))
        self.assertEqual(summary['force_expression_exact'], 33)  # 7 one-ulp host/device double atan2
        self.assertEqual((summary['selection_frozen_exact'], summary['selection_frozen_total'],
                          summary['selection_conditional_exact']), (12, 12, 24))

    def test_v10_outcomes(self):
        summary = json.loads((HERE / 'domain_comparison_v10.json').read_text())['summary']
        self.assertEqual((summary['frozen_exact'], summary['frozen_total'], summary['conditional_exact'],
                          summary['queries']), (12, 12, 24, 702))

    def test_frozen_inputs_regenerate_from_seeds(self):
        frozen = json.loads((HERE / 'domain_predictions_v9.json').read_text())
        grid = v9.terrain().grid
        self.assertEqual([f['input'] for f in frozen['force']], v9.force_specs(grid))
        self.assertEqual([s['id'] for s in frozen['selection']], [s['id'] for s in v9.selection_specs(grid)])


if __name__ == '__main__':
    unittest.main()
