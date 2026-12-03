"""Retain incoming cases; supersede only newly ported pre-defense refusals."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_damage_review_sol1_v3 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at

assert hashlib.sha256((HERE / 'test_damage_review_sol1_v3.py').read_bytes()).hexdigest() == 'd815d9cae0bd1b22afd1ac345a1e5137afc9e778fc520c2c35ff4925530eb881'
assert hashlib.sha256((HERE / 'test_damage_review_sol3_v2.py').read_bytes()).hexdigest() == '641d6d8f3f93f03d66fd5f1ed0205415efd3dd21a46d24ede53d83168b4b2671'
SPL2 = kit_core.SPELLS[100121]


class DamageReview(original.DamageReview):
    def test_pre_calculation_events_still_refuse_before_mutation(self):
        """Preserves the original fail-closed intent for events that remain unported."""
        for event in ('ON_CAL_HEALTH', 'ON_CALC_DAMAGE_REDUCE', 'ON_CURE_CRIT',
                      'ON_TAKE_CRIT', 'ON_TAKE_ATK_DAMAGE'):
            with self.subTest(event=event):
                self.core.subscribe(self.core.heroes[11], event, 'test',
                                    lambda **_: self.fail('unported hook ran'))
                before = (self.victim.health, len(self.combat.events))
                with self.assertRaises(UnsupportedCombat):
                    self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell,
                                            [self.victim])
                self.assertEqual((self.victim.health, len(self.combat.events)), before)
                self.core.unsubscribe(self.core.heroes[11], event, 'test')


if __name__ == '__main__':
    unittest.main()
