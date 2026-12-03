"""Reproduce the new source reference records without recovered-code execution."""
import importlib
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


class SourcePreflights(unittest.TestCase):
    def test_modifier_buff_spell_and_level_up_records_regenerate_together(self):
        for name, record in (
                ('resource_modifier_source', 'resource_modifier_source.json'),
                ('buff_delete_source', 'buff_delete_source.json'),
                ('buff_forbid_source', 'buff_forbid_source.json'),
                ('spell_end_source', 'spell_end_source.json'),
                ('level_up_source_contract', 'level_up_source_contract.json')):
            with self.subTest(record=record):
                module = importlib.import_module(name)
                actual = json.loads(json.dumps(module.derive()))
                self.assertEqual(actual, json.loads((HERE / record).read_text()))


if __name__ == '__main__':
    unittest.main()
