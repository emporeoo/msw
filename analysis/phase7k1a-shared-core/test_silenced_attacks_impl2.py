"""Owned silence stays damage-neutral through existing organic attack producers."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_organic_attack_damage_sol1 import OrganicDamage
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.tests.test_phase7h2_hero_combat import organic, send_attack, at


class SilencedAttacks(unittest.TestCase):
    hit = OrganicDamage.hit

    def setUp(self):
        self.combat, self.runtime, self.hero, self.target, self.movement = organic(humans={16})
        self.addCleanup(self.combat.close)
        self.combat.enable_kits(seed=123)
        self.core = self.combat.kits

    def silence(self, target):
        spell = Spell(100121, 'spl2', 999, caster_guid=self.hero.guid)
        return self.core.add_buff(target, 1011064, spell, 0)

    def test_owned_silence_on_both_units_allows_real_normal_attack(self):
        self.silence(self.hero)
        self.silence(self.target)
        before = self.target.health
        self.hit()
        self.assertLess(self.target.health, before)
        self.assertEqual(self.hero.active_combat_effects, {'silence'})

    def test_opaque_silence_does_not_bypass_ownership(self):
        self.hero.active_combat_effects = {'silence'}
        with self.assertRaises(UnsupportedCombat):
            self.combat.attacks.validate(self.hero, self.target)

    def test_detached_buff_owner_does_not_bypass_ownership(self):
        buff = self.silence(self.hero)
        self.core.heroes[self.hero.guid].buffs.pop(buff.buff_id)
        with self.assertRaises(UnsupportedCombat):
            self.combat.attacks.validate(self.hero, self.target)

    def test_opaque_effect_during_real_attack_refuses_without_damage(self):
        self.assertTrue(send_attack(self.combat, self.movement, self.target)['queued'])
        at(self.runtime, 100)
        self.target.active_combat_effects = {'stun'}
        before = self.target.health
        at(self.runtime, 400)
        self.assertEqual(self.target.health, before)
        self.assertTrue(any(row.get('rejected') for row in self.combat.attacks.results))


del OrganicDamage

if __name__ == '__main__':
    unittest.main()
