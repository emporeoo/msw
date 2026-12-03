"""Independent review R2 reproductions: validate actual fatal damage after source reductions."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.combat_damage import UnsupportedCombat


class FatalOrder(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub
    hit = FinalDamage.hit

    def guarded_victim(self):
        self.victim.health = 100
        self.victim.fake_dead = True

    def test_addition_limit_precedes_death_only_validation(self):
        self.guarded_victim()
        self.damage.addition_damage(dict(type=3, base=1000), self.attacker,
                                    self.spell, self.victim, 1, dmg_limit=25)
        self.assertEqual(self.victim.health, 75)

    def test_merged_addition_is_validated_as_part_of_final_parent_hit(self):
        self.guarded_victim()
        self.sub(12, 'ON_TAKE_ATK_DAMAGE', lambda args: self.damage.addition_damage(
            dict(type=3, base=1000), self.attacker, self.spell, self.victim, 3, dmg_limit=25))
        self.damage.deal_damage(dict(type=3, base=10, can_trigger_atk=True),
                                self.attacker, self.spell, [self.victim])
        self.assertEqual(self.victim.health, 65)

    def test_calculation_over_reduces_before_fatal_state_validation(self):
        self.guarded_victim()
        seen = []
        def reduce(args):
            seen.append(args['event_real_damage'])
            args['event_reduce_damage_list'].append(975)
        self.sub(12, 'ON_ALL_DAMAGE_CALC_OVER', reduce)
        self.assertEqual(self.hit(1000), (25, 1000))
        self.assertEqual(seen, [1000])
        self.assertEqual(self.victim.health, 75)

    def test_health_ratio_reduces_before_fatal_state_validation(self):
        self.guarded_victim()
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(.025))
        self.hit(1000)
        self.assertEqual(self.victim.health, 75)

    def test_direct_health_veto_precedes_death_only_validation(self):
        self.guarded_victim()
        seen = []
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(0))
        self.sub(12, 'ON_TAKE_ADDITION_DAMAGE', lambda args: seen.append(args))
        self.damage.deal_damage(dict(type=7, base=1000), self.attacker, self.spell, [self.victim])
        self.assertEqual(self.victim.health, 100)
        self.assertEqual(seen, [])
        self.assertFalse(self.combat.death_queue)

    def test_unsuppressed_actual_fatal_state_still_refuses_after_callback(self):
        self.guarded_victim()
        seen = []
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: seen.append(args))
        with self.assertRaises(UnsupportedCombat):
            self.hit(1000)
        self.assertEqual(len(seen), 1)
        self.assertEqual(self.victim.health, 100)

    def test_shield_break_health_change_precedes_final_fatal_state_check(self):
        self.guarded_victim()
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        seen = []
        def heal(args):
            seen.append(True)
            self.victim.health = 2000
        self.sub(12, 'ON_SHIELD_BREAK', heal)
        made, _ = self.hit(1000)
        self.assertEqual(seen, [True])
        self.assertEqual(self.victim.health, 2000 - made)

    def test_self_vampire_cure_precedes_final_fatal_state_check(self):
        self.attacker.health = 100
        self.attacker.fake_dead = True
        self.core.attributes.modify(self.attacker, 'all_vamp', 'val', 1)
        self.damage.deal_damage(dict(type=3, base=200, is_aoe=False),
                                self.attacker, self.spell, [self.attacker])
        self.assertEqual(self.attacker.health, 100)
        self.assertFalse(self.combat.death_queue)


del FinalDamage

if __name__ == '__main__':
    unittest.main()
