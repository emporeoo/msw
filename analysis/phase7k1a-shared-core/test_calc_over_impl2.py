"""Post-absorption reductions preserve health/shield/vampire source amounts."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.kit_damage import attribute
import calc_over_source_impl2 as evidence


class CalcOver(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub
    hit = FinalDamage.hit

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_reduction_changes_real_health_but_not_origin(self):
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', lambda args: args['event_reduce_damage_list'].extend([10, 20]))
        before = self.victim.health
        self.assertEqual(self.hit(), (70, 100))
        self.assertEqual(before - self.victim.health, 70)

    def test_negative_reduction_increases_real_damage(self):
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', lambda args: args['event_reduce_damage_list'].append(-10))
        self.assertEqual(self.hit(), (110, 100))

    def test_stage_observes_spent_shield_and_distinct_real_and_unshielded_damage(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        shield = attribute(self.victim, 'shield')
        seen = []
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', lambda args: seen.append(
            (args['event_damage'], args['event_real_damage'], args['event_damage_without_shield'],
             attribute(self.victim, 'shield'), self.victim.health)))
        before = self.victim.health
        self.assertEqual(self.hit(), (0, 100))
        self.assertEqual(seen, [(100, 0, 100, shield - 100, before)])

    def test_full_shield_does_not_replace_pre_shield_vampire_basis(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        self.combat.economy.modify_health(self.attacker, -500, notify=False)
        self.core.attributes.modify(self.attacker, 'all_vamp', 'val', .2)
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', lambda args: args['event_reduce_damage_list'].append(20))
        health = self.attacker.health
        self.assertEqual(self.hit(), (0, 100))
        self.assertAlmostEqual(self.attacker.health - health, 8)

    def test_reduction_floor_keeps_damage_zero(self):
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', lambda args: args['event_reduce_damage_list'].append(1000))
        before = self.victim.health
        self.assertEqual(self.hit(), (0, 100))
        self.assertEqual(self.victim.health, before)

    def test_addition_still_publishes_calc_over(self):
        seen = []
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', lambda args: seen.append(args['event_sub_type']))
        self.hit(sub_type=5)
        self.assertEqual(seen, [5])


del FinalDamage

if __name__ == '__main__':
    unittest.main()
