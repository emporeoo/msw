"""Regenerate group/inheritance and server buff-code registry references."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buff_group_source


class BuffGroupSource(unittest.TestCase):
    def test_source_group_and_server_handler_record_regenerates(self):
        actual = json.loads(json.dumps(buff_group_source.derive()))
        self.assertEqual(actual, json.loads((buff_group_source.HERE / 'buff_group_source.json').read_text()))


if __name__ == '__main__':
    unittest.main()
