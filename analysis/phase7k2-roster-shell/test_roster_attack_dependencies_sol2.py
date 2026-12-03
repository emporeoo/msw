"""The attack inventory cannot silently promote source common modules to K0 coverage."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attack_dependencies_sol2 as evidence


class AttackDependencies(unittest.TestCase):
    def test_all91_source_variants_and_explicit_missing_attack_reproduce(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        absent = [row for row in value['heroes'].values() if row['category'] == 'absent_atk1']
        self.assertEqual(len(absent), 1)
        self.assertEqual(absent[0]['variants'], [])
        self.assertEqual(sum(row['implemented_basic_caster'] for row in value['heroes'].values()), 1)


if __name__ == '__main__':
    unittest.main()
