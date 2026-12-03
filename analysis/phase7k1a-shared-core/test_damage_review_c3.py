"""Guarded unaccepted successor: supported callback stages have positive C3 cases."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_damage_review_sol1_v4 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / 'test_damage_review_sol1_v4.py').read_bytes()).hexdigest() == 'fdc43b22beabeaf495d0115de5564abf09d71e6f823999550ffe2f7372bff9e3'
SPL2 = kit_core.SPELLS[100121]


class DamageReview(original.DamageReview):
    def test_pre_calculation_events_still_refuse_before_mutation(self):
        for event in ('ON_CALC_DAMAGE_REDUCE', 'ON_DAMAGE_DODGE'):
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
