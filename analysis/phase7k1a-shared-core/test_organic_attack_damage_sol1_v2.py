"""Retain incoming cases; supersede only newly ported pre-defense refusals."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_organic_attack_damage_sol1 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at

assert hashlib.sha256((HERE / 'test_organic_attack_damage_sol1.py').read_bytes()).hexdigest() == '2f1d7a45e03b915c8ea5b1264a0696a714b859b680f905088ba32d34ed75f201'
SPL2 = kit_core.SPELLS[100121]


class OrganicDamage(original.OrganicDamage):
    def test_unported_damage_subscriber_still_refuses_before_health_or_heal(self):
        self.combat.economy.modify_health(self.hero, -500, notify=False)
        self.core.attributes.modify(self.hero, 'atk_vamp', 'val', .25)
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_CRIT', 'blocked', lambda **kw: None)
        before = self.hero.health, self.target.health
        send_attack(self.combat, self.movement, self.target)
        at(self.runtime, 400)
        hit = next(row for row in self.combat.attacks.results if row['event'] == 'hit')
        self.assertTrue(hit.get('rejected'), hit)
        self.assertEqual((self.hero.health, self.target.health), before)


if __name__ == '__main__':
    unittest.main()
