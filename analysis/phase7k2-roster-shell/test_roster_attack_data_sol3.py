"""Source common-close ordinary-attack rows reproduce from the pinned kit data.

Per-hero distances, animation timings and attributes genuinely differ, so this test
asserts each row against its own pinned source rather than a shared constant. It also
pins the *dependency gap*: apart from Captain America, these heroes' ``atk1`` prototypes
are not in the runtime spell table, so the rows are inert evidence and no caster is
enabled.
"""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k1a-shared-core'))
import extract_roster_attacks as evidence
from server.combat_gateway.kit_core import SPELLS


class RosterAttackData(unittest.TestCase):
    def test_extraction_reproduces_the_pinned_record(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertTrue(value['heroes'])

    def test_each_row_matches_its_own_pinned_kit_data(self):
        value = evidence.derive()
        for hero_id, row in value['heroes'].items():
            with self.subTest(hero=hero_id):
                kit = json.loads((evidence.KIT_DATA / (hero_id + '.json')).read_text())
                spell = kit['spells'][str(row['atk1'])]
                self.assertEqual(row['code'], 'common_close_atk')
                self.assertEqual(spell['code'], row['code'])
                self.assertEqual(spell['distance'], row['distance'])
                self.assertEqual(spell['damage'], row['damage'])
                self.assertEqual(spell.get('anim_name'), row['anim_name'])
                self.assertEqual(row['source']['kit_data'],
                                 evidence.sha(evidence.KIT_DATA / (hero_id + '.json')))
                model = next(iter(kit['animation']))
                self.assertEqual(int(model), row['model_id'])
                anims = {a['name']: a for a in kit['animation'][model]['anims']}
                for name in row['animations']:
                    self.assertEqual(anims[name]['len'], row['lengths'][name])
                    self.assertEqual({e: v for _, e, v, _ in anims[name]['events']},
                                     row['events'][name])

    def test_rows_preserve_distinct_source_values(self):
        value = evidence.derive()
        # The heroes are not interchangeable copies of Captain's template.
        self.assertGreater(len({r['distance'] for r in value['heroes'].values()}), 1)
        self.assertGreater(
            len({r['events'][r['animations'][0]]['hit'] for r in value['heroes'].values()}), 1)

    def test_other_hero_attack_protos_are_absent_from_the_runtime_table(self):
        """Documents the blocking dependency rather than claiming attack support."""
        value = evidence.derive()
        missing = [row['atk1'] for hero_id, row in value['heroes'].items()
                   if row['atk1'] not in SPELLS and hero_id != '1001']
        self.assertTrue(missing)
        self.assertEqual(len(missing), len(value['heroes']) - 1)
        # Captain is the only common-close hero whose attack prototype is live.
        self.assertIn(100101, SPELLS)

    def test_every_row_is_a_common_close_hero_with_pinned_kit_data(self):
        value = evidence.derive()
        ledger = json.loads((evidence.ROOT / value['attacks']).read_text())
        for hero_id, row in value['heroes'].items():
            with self.subTest(hero=hero_id):
                self.assertEqual(ledger['heroes'][hero_id]['category'], 'common_close')
                self.assertTrue((evidence.KIT_DATA / (hero_id + '.json')).is_file())
                self.assertEqual(ledger['heroes'][hero_id]['variants'][0]['distance'],
                                 row['distance'])

    def test_boundary_states_no_consumer_or_acceptance(self):
        value = evidence.derive()
        self.assertIn('no projectile', value['boundary'])
        self.assertIn('no live allowlist', value['boundary'])
        self.assertIn('not an attack consumer', value['classification'])


if __name__ == '__main__':
    unittest.main()
