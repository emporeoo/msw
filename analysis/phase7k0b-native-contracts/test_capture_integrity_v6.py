"""Reject corrupted or truncated native evidence without changing original files."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_grid_v6 as verifier


class CaptureIntegrityTests(unittest.TestCase):
    def test_deep_evidence_graph_preserves_failed_forecast(self):
        self.assertTrue(verifier.verify()['evidence_verified'])
        result = verifier.previous.verify()
        self.assertFalse(result['frozen_forecast_passed'])
        self.assertEqual(result['exact_frozen_landings'], 13)

    def test_truncated_region_results_are_rejected(self):
        data = copy.deepcopy(json.loads((HERE/'native_grid_v6.json').read_text())['observation'])
        for index in [0,6]:
            data['cases'][index]['regions'].pop()
        with self.assertRaises(AssertionError):
            verifier.compare(data)

    def test_new_private_capture_hash_change_is_rejected(self):
        public = json.loads((HERE/'native_grid_v6.json').read_text())
        target = (HERE/public['raw_path']).resolve()
        original = verifier.sha
        with patch.object(verifier,'sha',side_effect=lambda path: 'changed' if path==target else original(path)):
            with self.assertRaises(AssertionError):
                verifier.verify()


if __name__=='__main__':
    unittest.main()
