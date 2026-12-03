"""Pre-defense callbacks preserve original, snapshot and adjusted source values."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.combat_damage import UnsupportedCombat
import before_damage_source_impl2 as evidence


class BeforeDamage(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub
    hit = FinalDamage.hit

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_attacker_ratios_then_victim_reductions_preserve_origin(self):
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].extend([.5, 2]))
        self.sub(12, 'ON_BEFORE_TAKE_DAMAGE', lambda args: args['event_reduce_damage_list'].extend([10, 20]))
        self.assertEqual(self.hit(), (70, 100))

    def test_victim_receives_adjusted_damage_and_original_event_snapshot(self):
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].append(.5))
        seen = []
        self.sub(12, 'ON_BEFORE_TAKE_DAMAGE', lambda args: seen.append(dict(args)))
        self.hit()
        self.assertEqual((seen[0]['damage'], seen[0]['event_damage'], seen[0]['event_origin_damage']), (50, 100, 100))
        self.assertIs(seen[0]['event_spell'], self.spell)
        self.assertNotIn('event_sub_type', seen[0])

    def test_critical_damage_reaches_stage_after_crit_before_defense(self):
        seen = []
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: seen.append((args['damage'], args['event_is_crit'])))
        self.damage.deal_damage(dict(type=3, base=100), self.attacker, self.spell, [self.victim], force_crit=True)
        self.assertEqual(seen, [(200, True)])

    def test_addition_skips_both_stages(self):
        seen = []
        for guid, event in ((11, 'ON_BEFORE_MAKE_DAMAGE'), (12, 'ON_BEFORE_TAKE_DAMAGE')):
            self.sub(guid, event, lambda args: seen.append(args))
        self.assertEqual(self.hit(sub_type=5), (100, 100))
        self.assertEqual(seen, [])

    def test_full_predefense_reduction_retains_later_source_minimum_one(self):
        self.sub(12, 'ON_BEFORE_TAKE_DAMAGE', lambda args: args['event_reduce_damage_list'].append(1000))
        self.assertEqual(self.hit(), (1, 100))

    def test_physical_resistance_is_applied_after_ratio(self):
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].append(.5))
        made, origin = self.damage.deal_damage(dict(type=1, base=100), self.attacker, self.spell, [self.victim])
        self.assertEqual(made, max(int(50 * 500 / (500 + self.victim.armor)), 1))
        self.assertEqual(origin, 100)

    def test_invalid_ratio_refuses_before_health(self):
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].append(float('inf')))
        before = self.victim.health
        with self.assertRaises(UnsupportedCombat):
            self.hit()
        self.assertEqual(self.victim.health, before)

    def test_wrong_party_subscription_does_not_create_an_unported_gate(self):
        seen = []
        self.sub(11, 'ON_BEFORE_TAKE_DAMAGE', lambda args: seen.append(args))
        self.sub(12, 'ON_BEFORE_MAKE_DAMAGE', lambda args: seen.append(args))
        self.assertEqual(self.hit(), (100, 100))
        self.assertEqual(seen, [])


del FinalDamage

if __name__ == '__main__':
    unittest.main()
