"""Source/model readiness only; these are not K0 gameplay integration scenarios."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract_roster
import birth_source_sol2


class RosterData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.derived = extract_roster.derive()
        cls.saved = json.loads(extract_roster.TARGET.read_text())

    def test_all_templates_regenerate_and_check_every_level_against_source(self):
        self.assertEqual(self.derived, self.saved)
        self.assertEqual(birth_source_sol2.derive(), json.loads(birth_source_sol2.TARGET.read_text()))
        runtime = json.loads(extract_roster.PRODUCTION.read_text())['heroes']
        self.assertEqual(set(runtime), set(self.saved['heroes']))
        for hid, row in runtime.items():
            self.assertEqual(row, {key: self.saved['heroes'][hid][key] for key in row})
        self.assertEqual(len(self.saved['accepted_heroes']), 91)
        self.assertEqual(len(self.saved['pve_pool']), 32)
        self.assertEqual(len(self.saved['common_attack_heroes']), 52)
        self.assertEqual(len(self.saved['custom_attack_heroes']), 39)
        self.assertEqual({row['res_type'] for row in self.saved['heroes'].values()}, set(range(7)))

    def test_yondu_retains_missing_atk1_and_source_skill_slot_without_invented_fallback(self):
        self.assertEqual(self.saved['missing_ordinary_atk1'], [1043])
        row = self.saved['heroes']['1043']
        self.assertIsNone(row['basic_attack']['spell_id'])
        self.assertEqual(row['spells']['spl1']['spell_id'], 104311)

    def test_no_data_row_claims_k0_or_expands_live_exposure(self):
        self.assertEqual({row['coverage'] for row in self.saved['heroes'].values()}, {'UNVERIFIED_K0'})
        self.assertNotIn('live_allowlist', self.saved)
        self.assertLessEqual(set(self.saved['pve_pool']), set(self.saved['accepted_heroes']))


if __name__ == '__main__':
    unittest.main()
