"""Guarded unaccepted successor: supported callback stages have positive C3 cases."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_kit_damage_v3 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / 'test_kit_damage_v3.py').read_bytes()).hexdigest() == '000f582c57a4edd722f54f3254bec96d56ee84b84f2919143e7601d324c226a4'
SPL2 = kit_core.SPELLS[100121]


class KitDamageTests(original.KitDamageTests):
    def test_unported_rows_and_victims_fail_closed(self):
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(dict(SPL2['damage'][0], can_dodge=True), self.caster, self.spell, [self.victim])
        for kind in (9, 10):
            with self.subTest(kind=kind):
                with self.assertRaises(UnsupportedCombat):
                    self.damage.deal_damage(dict(type=kind), self.caster, self.spell, [self.victim])
        soldier = type('Soldier', (), dict(guid=99, is_dead=False, invincible=False, immune_damage=False))()
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(SPL2['damage'][0], self.caster, self.spell, [soldier])
        self.core.subscribe(self.core.heroes[11], 'ON_DAMAGE_DODGE', 'x', lambda **_: None)
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(SPL2['damage'][0], self.caster, self.spell, [self.victim])


if __name__ == '__main__':
    unittest.main()
