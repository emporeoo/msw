"""Negative provenance checks leave every original evidence byte untouched."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_ties_v3 as verifier


class TieProvenanceTests(unittest.TestCase):
    def test_preserved_observations_and_deep_graph(self):
        result = verifier.verify()
        self.assertTrue(result['passed'])
        self.assertFalse(result['circle_input_error_resolved'])
        self.assertFalse(result['v3_device_probe_executed'])

    def test_nested_raw_export_change_is_rejected(self):
        pins = json.loads((HERE / 'tie_provenance_v3.json').read_text())
        record = json.loads((verifier.ROOT / pins['export_records'][0]).read_text())
        target = verifier.ROOT / next(iter(record['files']))
        original = verifier.sha
        with patch.object(verifier, 'sha', side_effect=lambda path: 'changed' if path == target else original(path)):
            with self.assertRaisesRegex(AssertionError, 'export drift'):
                verifier.verify()

    def test_private_capture_change_is_rejected(self):
        public = json.loads((HERE / 'native_ties_v2.json').read_text())
        target = HERE / public['raw_path']
        original = verifier.sha
        with patch.object(verifier, 'sha', side_effect=lambda path: 'changed' if path == target else original(path)):
            with self.assertRaisesRegex(AssertionError, 'raw capture drift'):
                verifier.verify()


if __name__ == '__main__':
    unittest.main()
