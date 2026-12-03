"""All91 source slot upgrades through the shared service, without enabling casts."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k1a-shared-core'))
from test_roster_runtime import combat_for, DATA
from test_kit_core_v2 import request
import extract_learning
from server.combat_gateway import kit_input
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.movement import Movement

LEARNING = json.loads(extract_learning.PRODUCTION.read_text())


class RosterLearning(unittest.TestCase):
    def setUp(self):
        self.combat = combat_for(DATA['accepted_heroes'])
        self.combat.enable_kits()
        self.core = self.combat.kits

    def tearDown(self):
        self.combat.close()

    def test_source_learning_metadata_regenerates(self):
        derived = extract_learning.derive()
        self.assertEqual(derived, json.loads(extract_learning.TARGET.read_text()))
        self.assertEqual({key: derived[key] for key in ('heroes', 'spells')}, LEARNING)

    def test_all91_have_source_slots_without_synthetic_recall_or_missing_yondu_attack(self):
        self.assertEqual(len(self.core.heroes), 91)
        for hero in self.combat.heroes.values():
            slots = dict(self.core.heroes[hero.guid].slots)
            slots.pop('common10000', None)
            self.assertEqual(slots, LEARNING['heroes'][str(hero.unit_id)])
            if hero.unit_id != 1001:
                self.assertNotIn('common10000', self.core.heroes[hero.guid].slots)
            if hero.unit_id == 1043:
                self.assertEqual(hero.current_atk1, 0)
                self.assertEqual(slots['spl1'], 104311)

    def test_all91_active_chains_follow_source_ids_points_and_input_notifications(self):
        upgrades = 0
        for hero in self.combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                self.combat.economy.add_unit_exp(hero, 10 ** 8)
                kit = self.core.heroes[hero.guid]
                movement = Movement(hero.guid, hero.actor_guid, hero.x, hero.z, 36)
                count = 0
                for slot in sorted(LEARNING['heroes'][str(hero.unit_id)]):
                    if slot == 'splp':
                        continue
                    while hero.spell_point and slot in hero.spell_up_lv:
                        old, level, points = kit.slots[slot], hero.spell_lv_dict[slot], hero.spell_point
                        expected = old if level == 0 else LEARNING['spells'][str(old)]['next_learn_spell']
                        result = kit_input.receive(request(unit_ref(hero.guid), slot, 124), movement, self.combat)
                        self.assertTrue(result['applied'])
                        self.assertEqual(kit.slots[slot], expected)
                        self.assertEqual((hero.spell_lv_dict[slot], hero.spell_point), (level + 1, points - 1))
                        self.assertIsNone(kit.cur_spell)
                        count += 1
                self.assertGreater(count, 0)
                self.assertLessEqual(count, 18)
                upgrades += count
        self.assertEqual(upgrades, sum(18 - hero.spell_point for hero in self.combat.heroes.values()))
        self.assertTrue(any(name == 'NotifySpellLvState' for name, _ in self.combat.events))

    def test_learning_only_metadata_refuses_command_and_direct_start_before_mutation(self):
        for hero in self.combat.heroes.values():
            if hero.unit_id == 1001:
                continue
            kit = self.core.heroes[hero.guid]
            slot = next(slot for slot in kit.slots if slot != 'splp')
            before = (len(self.combat.events), self.combat.guids.next_guid, deepcopy(kit))
            with self.assertRaises(UnsupportedCombat):
                self.core.command(hero.guid, slot, None)
            spell = Spell(kit.slots[slot], slot, 99999)
            with self.assertRaises(UnsupportedCombat):
                self.core._start(hero, kit, spell)
            self.assertEqual((len(self.combat.events), self.combat.guids.next_guid, kit), before)


if __name__ == '__main__':
    unittest.main()
