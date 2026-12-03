"""Keep new native provenance and failed/truncated capture detection in the latest suite."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_parent_tile_sol2 as comparison
import verify_parent_tile_sol2 as static


class ParentTileEvidence(unittest.TestCase):
    def test_static_and_restored_capture_records_regenerate(self):
        self.assertEqual(static.verify(), json.loads(static.TARGET.read_text()))
        value = comparison.evaluate()
        self.assertEqual(value, json.loads(comparison.TARGET.read_text()))
        self.assertTrue(value['forecast_passed'])
        self.assertFalse(value['native_contract_approved'])

    def test_truncated_capture_and_wrong_boolean_return_are_detected(self):
        capture = HERE / 'private/session16/phase7k0-b-parent-tile-sol2-v1.json'
        original_text = capture.read_text()
        original_loads = json.loads
        original = original_loads(original_text)
        for truncated in (True, False):
            changed = deepcopy(original)
            if truncated:
                changed['cases'].pop()
            else:
                changed['cases'][0]['returns']['same_root'] = True
            def decode(text, *args, **kwargs):
                return changed if text == original_text else original_loads(text, *args, **kwargs)
            with self.subTest(truncated=truncated), patch.object(comparison.json, 'loads', side_effect=decode):
                if truncated:
                    with self.assertRaises(AssertionError):
                        comparison.evaluate()
                else:
                    self.assertFalse(comparison.evaluate()['forecast_passed'])


if __name__ == '__main__':
    unittest.main()
