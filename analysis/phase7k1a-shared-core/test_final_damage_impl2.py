"""Actual spell late-damage stages, source order and mutable reduction lists."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k2-roster-shell'))
from test_roster_runtime import combat_for
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat
import final_damage_source_impl2 as evidence


class FinalDamage(unittest.TestCase):
    def setUp(self):
        self.combat = combat_for([1001, 1001])
        self.addCleanup(self.combat.close)
        self.combat.enable_kits()
        self.core = self.combat.kits
        self.attacker, self.victim = self.combat.heroes[11], self.combat.heroes[12]
        self.spell = Spell(100121, 'spl2', 999, caster_guid=11)
        self.damage = KitDamage(self.core)

    def sub(self, guid, event, callback):
        self.core.event_subscribe(guid, event, event, 0, lambda cb, unit, args: callback(args))

    def hit(self, amount=100, sub_type=None):
        return self.damage.deal_damage(dict(type=3, base=amount), self.attacker,
                                       self.spell, [self.victim], sub_type=sub_type)

    def test_pinned_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_final_ratios_multiply_in_list_order_before_subtractive_shield_reduction(self):
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE',
                 lambda args: args['event_ratio_change_list'].extend([.5, 3]))
        self.sub(12, 'ON_DAMAGE_BEFORE_MOD_SHIELD',
                 lambda args: args['event_reduce_damage_list'].extend([10, 20]))
        before = self.victim.health
        self.assertEqual(self.hit(), (120, 100))
        self.assertEqual(before - self.victim.health, 120)

    def test_stage_order_and_payload_keep_prehealth_origin_and_subtype(self):
        seen = []
        for guid, event in ((12, 'ON_DAMAGE_BEFORE_MOD_HEALTH'),
                            (11, 'ON_FINAL_BEFORE_MAKE_DAMAGE'),
                            (12, 'ON_DAMAGE_BEFORE_MOD_SHIELD'), (12, 'ON_TAKE_DAMAGE')):
            self.sub(guid, event, lambda args, event=event: seen.append((event, dict(args), self.victim.health)))
        before = self.victim.health
        self.hit(sub_type=2)
        self.assertEqual([row[0] for row in seen], ['ON_DAMAGE_BEFORE_MOD_HEALTH',
            'ON_FINAL_BEFORE_MAKE_DAMAGE', 'ON_DAMAGE_BEFORE_MOD_SHIELD', 'ON_TAKE_DAMAGE'])
        for _, args, health in seen[:3]:
            self.assertEqual(health, before)
            self.assertIs(args['event_spell'], self.spell)
            self.assertIs(args['event_caster'], self.attacker)
            self.assertIs(args['event_target'], self.victim)
            self.assertTrue(args['event_is_first'])
            self.assertIsNone(args['extra_info'])
        self.assertEqual(seen[0][1]['event_origin_damage'], 100)
        self.assertEqual(seen[1][1]['event_sub_type'], 2)
        self.assertEqual(seen[2][1]['event_damage'], 100)

    def test_addition_skips_beforehealth_but_runs_both_final_mutators(self):
        seen = []
        skipped = []
        self.sub(12, 'ON_DAMAGE_BEFORE_MOD_HEALTH', lambda args: skipped.append(args))
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: seen.append(args['event_sub_type']))
        self.sub(12, 'ON_DAMAGE_BEFORE_MOD_SHIELD', lambda args: seen.append(args['event_sub_type']))
        self.hit(sub_type=5)
        self.assertEqual(seen, [5, 5])
        self.assertEqual(skipped, [])

    def test_negative_final_result_clamps_to_zero_before_shield_callback(self):
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].append(-1))
        seen = []
        self.sub(12, 'ON_DAMAGE_BEFORE_MOD_SHIELD', lambda args: seen.append(args['event_damage']))
        before = self.victim.health
        self.assertEqual(self.hit(), (0, 100))
        self.assertEqual(self.victim.health, before)
        self.assertEqual(seen, [0])

    def test_invalid_ratio_refuses_before_shield_or_health_spending(self):
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].append(float('nan')))
        before = self.victim.health, self.victim.resource
        with self.assertRaises(UnsupportedCombat):
            self.hit()
        self.assertEqual((self.victim.health, self.victim.resource), before)

    def test_source_callback_exception_is_recorded_and_later_stage_runs(self):
        def broken(args):
            raise ValueError('late event fixture')
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', broken)
        seen = []
        self.sub(12, 'ON_DAMAGE_BEFORE_MOD_SHIELD', lambda args: seen.append(args['event_damage']))
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
            self.assertEqual(self.hit(), (100, 100))
        self.assertEqual(seen, [100])

    def test_first_flag_changes_after_first_calculated_target(self):
        seen = []
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: seen.append(args['event_is_first']))
        self.damage.deal_damage(dict(type=3, base=10), self.attacker,
                                self.spell, [self.victim, self.victim])
        self.assertEqual(seen, [True, False])

    def test_final_reduction_spends_only_the_adjusted_shield_amount(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        from server.combat_gateway.kit_damage import attribute
        shield = attribute(self.victim, 'shield')
        self.sub(12, 'ON_DAMAGE_BEFORE_MOD_SHIELD', lambda args: args['event_reduce_damage_list'].append(25))
        health = self.victim.health
        self.hit()
        self.assertEqual(self.victim.health, health)
        self.assertEqual(attribute(self.victim, 'shield'), shield - 75)

    def test_numeric_helper_retains_unported_stage_refusal(self):
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: self.fail('numeric producer published'))
        with self.assertRaises(UnsupportedCombat):
            self.damage.physical_attack(self.attacker, self.victim, 100)


if __name__ == '__main__':
    unittest.main()
