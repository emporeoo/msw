"""DOT/debuff/options through real source-shaped damage and wire/stat owners."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.combat_damage import UnsupportedCombat
from test_kit_core_v2 import events
import damage_context_source_impl2 as evidence
import dot_rows_impl2 as dot_evidence


class DamageContext(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub

    def deal(self, proto=None, **kwargs):
        return self.damage.deal_damage(proto or dict(type=3, base=100),
            self.attacker, self.spell, [self.victim], **kwargs)

    def names(self):
        return [name for name, _ in self.combat.events]

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_dot_marks_post_payload_and_disables_flash_and_exposure(self):
        seen = []
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append(dict(args)))
        self.assertEqual(self.deal(dict(type=3, base=100, is_dot=True)), (100, 100))
        self.assertTrue(seen[0]['weather_dot'])
        self.assertFalse(self.combat.damage_batch[-1][6])
        self.assertNotIn('NotifyVisionBlown', self.names())

    def test_actual_literal_dot_damage_uses_source_ad_bonus_without_buff_activation(self):
        record = dot_evidence.derive()
        self.assertEqual(record, json.loads(dot_evidence.TARGET.read_text()))
        made, origin = self.deal(record['damage'])
        expected_origin = self.attacker.attributes.effective('atk_damage') * .2
        self.assertEqual(origin, expected_origin)
        self.assertEqual(made, max(int(expected_origin * 500 / (500 + self.victim.armor)), 1))
        self.assertNotIn(record['buff_id'], self.core.heroes[12].buffs)

    def test_debuff_payload_and_source_exposure_rule(self):
        seen = []
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append(dict(args)))
        self.deal(is_debuff=True)
        self.assertTrue(seen[0]['event_is_debuff'])
        self.assertFalse(seen[0]['weather_dot'])
        self.assertNotIn('NotifyVisionBlown', self.names())

    def test_actual_passive_spell_metadata_suppresses_vision(self):
        self.spell = Spell(100151, 'splp', 1000, caster_guid=11)
        self.assertTrue(self.spell.is_passive)
        self.deal()
        self.assertNotIn('NotifyVisionBlown', self.names())

    def test_text_and_explicit_exposure_options_reach_wire_owner(self):
        self.deal(show_text=False, expose_vision=False)
        self.assertFalse(self.combat.damage_batch[-1][8])
        self.assertNotIn('NotifyVisionBlown', self.names())

    def test_nonlethal_option_caps_before_fatal_callback_and_death_queue(self):
        self.victim.health = 10
        seen = []
        self.sub(12, 'ON_BEFORE_TAKE_FATAL_DAMAGE', lambda args: seen.append(args))
        self.deal(make_death=False)
        self.assertEqual(self.victim.health, 1)
        self.assertFalse(self.combat.death_queue)
        self.assertEqual(seen, [])

    def test_cure_delegation_keeps_the_source_text_option(self):
        self.combat.economy.modify_health(self.victim, -100, notify=False)
        self.deal(dict(type=5, base=50), show_text=False)
        cure = next(args for name, args in events(self.combat) if name == 'NotifyUnitCure')
        self.assertFalse(cure[3])

    def test_extra_info_object_reaches_each_source_stage_with_that_field(self):
        seen = []
        for guid, event in ((11, 'ON_BEFORE_MAKE_DAMAGE'), (12, 'ON_BEFORE_TAKE_DAMAGE'),
                            (12, 'ON_DAMAGE_BEFORE_MOD_HEALTH'), (11, 'ON_FINAL_BEFORE_MAKE_DAMAGE'),
                            (12, 'ON_DAMAGE_BEFORE_MOD_SHIELD'), (12, 'ON_ALL_DAMAGE_CALC_OVER'),
                            (12, 'ON_TAKE_DAMAGE')):
            self.sub(guid, event, lambda args: seen.append(args['extra_info']))
        info = {'probe': 1}
        self.deal(extra_info=info)
        self.assertEqual(len(seen), 7)
        self.assertTrue(all(value is info for value in seen))

    def test_default_ordinary_damage_keeps_flash_text_and_exposure(self):
        self.deal()
        self.assertTrue(self.combat.damage_batch[-1][6])
        self.assertTrue(self.combat.damage_batch[-1][8])
        self.assertIn('NotifyVisionBlown', self.names())

    def test_nonboolean_options_refuse_before_any_damage_or_event(self):
        before = self.victim.health, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.deal(show_text='yes')
        self.assertEqual((self.victim.health, len(self.combat.events)), before)


del FinalDamage

if __name__ == '__main__':
    unittest.main()
