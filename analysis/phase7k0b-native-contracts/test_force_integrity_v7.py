"""Protect independent forecasts and their imported native binding dependencies."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evaluate_force_v7 as verifier


class ForceForecastTests(unittest.TestCase):
    def test_complete_frozen_integration_evidence(self):
        result=verifier.verify()
        self.assertEqual(result['exact_landings'],16)
        self.assertEqual(result['exact_expression_cases'],16)
        self.assertEqual(result['trans_errors'],0)
        self.assertFalse(result['owner_approved'])

    def test_imported_binding_helper_drift_is_rejected(self):
        target=verifier.ROOT/'analysis/phase7d2-removal-lifecycle/scan_native_refs.py'
        original=verifier.sha
        with patch.object(verifier,'sha',side_effect=lambda path:'changed' if path==target else original(path)):
            with self.assertRaises(AssertionError):
                verifier.verify()

    def test_extra_trans_field_is_reported(self):
        data=copy.deepcopy(json.loads((HERE/'native_force_v7.json').read_text())['observation'])
        for index in [0,16]:
            data['cases'][index]['frames'][0]['records']['1'][0]['unexpected']=1
        result=verifier.compare(data)
        self.assertEqual(result['trans_error_count'],1)
        self.assertEqual(result['cases'][0]['trans_errors'][0]['reason'],'record-fields')


if __name__=='__main__':
    unittest.main()
