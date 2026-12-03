"""Source-pinned AoE and bounded-count lifesteal consumers, without live casts."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway.hero_attributes import AttrMod
from server.combat_gateway.kit_core import Spell, DATA
from server.combat_gateway.kit_damage import KitDamage


class VampConsumers(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.damage = KitDamage(self.combat.kits)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.hero.health -= 1500
        self.hero.attributes.mods['atk_vamp'] = AttrMod(val=.2)
        self.hero.attributes.mods['all_vamp'] = AttrMod(val=.1)
        self.spell = Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def test_limited_count_uses_attack_vamp_and_ignores_aoe_scaling(self):
        self.spell.custom['__VAMP_COUNT_LIMIT'] = 1
        before = self.hero.health
        self.damage.deal_damage(dict(type=3, base=100), self.hero, self.spell, [self.victim])
        self.assertAlmostEqual(self.hero.health - before, 30)
        self.assertEqual(self.spell.custom['__VAMP_COUNT_LIMIT'], 0)
        before = self.hero.health
        self.damage.deal_damage(dict(type=3, base=100), self.hero, self.spell, [self.victim])
        self.assertEqual(self.hero.health, before)

    def test_normal_range_does_not_consume_a_limited_count(self):
        self.spell.custom['__VAMP_COUNT_LIMIT'] = 1
        before = self.hero.health
        self.damage.deal_damage(dict(type=3, base=100), self.hero, self.spell, [self.victim], sub_type=7)
        self.assertEqual(self.spell.custom['__VAMP_COUNT_LIMIT'], 1)
        self.assertEqual(self.hero.health, before)

    def test_aoe_default_uses_pinned_table_value(self):
        self.assertEqual(DATA['user_defined']['lifesteal_aoe_attenuation'], .5)
        self.assertEqual(DATA['inputs']['sources']['game_data/UserdefinedProto.py']['sha256'],
                         '76ab93a9b38b0b87615fd34f4d72618546675b460e441cf7dde98e82108d38a4')
        before = self.hero.health
        self.damage.deal_damage(dict(type=3, base=100), self.hero, self.spell, [self.victim])
        self.assertAlmostEqual(self.hero.health - before, 5)

    def test_extra_crit_bonus_multiplies_before_armour(self):
        before = self.victim.health
        made, _ = self.damage.deal_damage(dict(type=3, base=100, extra_crit_bonus=.5),
            self.hero, self.spell, [self.victim], force_crit=True)
        self.assertEqual(made, 250)
        self.assertEqual(before - self.victim.health, 250)

    def test_spell_penetration_only_removes_the_extra_armour_share(self):
        self.hero.attributes.mods['pene_extra_phy_percent'] = AttrMod(val=.5)
        self.victim.attributes.mods['phy_armor'] = AttrMod(org=100, val=300)
        made, _ = self.damage.deal_damage(dict(type=1, base=1000), self.hero,
                                          self.spell, [self.victim])
        self.assertEqual(made, int(1000 * 500 / 750))


if __name__ == '__main__':
    unittest.main()
