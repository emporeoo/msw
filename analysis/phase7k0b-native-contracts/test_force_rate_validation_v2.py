"""The successor validator rejects missing frames, vertical errors and non-position TRANS changes."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_force_rate_v14_v2 as validator


class FullRateValidation(unittest.TestCase):
    def test_complete_raw_capture(self):
        got = validator.validate(json.loads(validator.v14.CAPTURE.read_text()))
        self.assertEqual((got['cases'], got['frames'], got['own_faction_trans_records']), (16, 144, 240))
        self.assertTrue(got['all_heights_zero'])

    def test_missing_frame_and_changed_fields_rejected(self):
        data = json.loads(validator.v14.CAPTURE.read_text())
        for change in ('frame', 'y', 'speed', 'id', 'x2'):
            changed = deepcopy(data)
            for row in (changed['cases'][0], changed['cases'][16]):
                if change == 'frame':
                    row['frames'].pop()
                elif change == 'y':
                    row['frames'][0]['position']['y'] += .001
                else:
                    row['frames'][0]['records']['1'][0][change] += 1
            with self.subTest(change=change), self.assertRaises(AssertionError):
                validator.validate(changed)


if __name__ == '__main__':
    unittest.main()
