"""Guarded unaccepted successor: supported callback stages have positive C3 cases."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_organic_attack_damage_sol1_v2 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / 'test_organic_attack_damage_sol1_v2.py').read_bytes()).hexdigest() == '4358ea05642a33af6d60bb211e7e982c1403fd7645daa30d8ca1cf8487ba14ec'
SPL2 = kit_core.SPELLS[100121]


class OrganicDamage(original.OrganicDamage):
    def test_unported_damage_subscriber_still_refuses_before_health_or_heal(self):
        self.combat.economy.modify_health(self.hero, -500, notify=False)
        self.core.attributes.modify(self.hero, 'atk_vamp', 'val', .25)
        self.core.subscribe(self.core.heroes[11], 'ON_DAMAGE_DODGE', 'blocked', lambda **kw: None)
        before = self.hero.health, self.target.health
        send_attack(self.combat, self.movement, self.target)
        at(self.runtime, 400)
        hit = next(row for row in self.combat.attacks.results if row['event'] == 'hit')
        self.assertTrue(hit.get('rejected'), hit)
        self.assertEqual((self.hero.health, self.target.health), before)


if __name__ == '__main__':
    unittest.main()
