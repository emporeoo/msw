"""``CalcTotalBonus`` ``src_source`` and the building-victim health-ratio exemption.

Enhance types follow ``both.consts.EDamageEnhanceType``: AP=1, AD=2, AR=3, MR=4, MH=5,
CH=6, LH=7, MM=8, CM=9, LM=10, LV=11. The encoded ``source`` is ``type * 10 + subtype``,
so 20 is AD, 10 is AP, -60 is the victim's current-health ratio, -70 its missing health.
"""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.hero_attributes import AttrMod
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage

PHYSIC = 1
AP, AD, CH, LH = 10, 20, -60, -70


def lam(text):
    return {'lambda': text}


class BonusBranches(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.damage = KitDamage(self.combat.kits)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def test_src_source_adds_its_own_bonus_to_the_row_power(self):
        self.hero.attributes.mods['atk_damage'] = AttrMod(org=100.0)
        self.hero.attributes.mods['abt_power'] = AttrMod(org=50.0)
        proto = dict(type=PHYSIC, base=lam('lambda level: 0'),
                     self_bonus=[dict(source=lam('lambda level: 20'), power=lam('lambda level: 0.5'),
                                      src_source=lam('lambda level: 10'), src_power=lam('lambda level: 0.2'))])
        # power = 0.5 + 0.2 * abt_power(50) = 10.5, then AD(100) * power = 1050.
        self.assertEqual(self.damage.total_bonus(self.hero, self.victim, proto), 100 * 10.5)

    def test_negative_src_source_is_skipped_without_a_victim(self):
        self.hero.attributes.mods['atk_damage'] = AttrMod(org=100.0)
        self.victim.health = 500
        proto = dict(type=PHYSIC, base=lam('lambda level: 0'),
                     self_bonus=[dict(source=lam('lambda level: 20'), power=lam('lambda level: 0.5'),
                                      src_source=lam('lambda level: -60'),
                                      src_power=lam('lambda level: 0.1'))])
        # No victim: the source guard ``src_source > 0 or victim is not None`` skips the term.
        self.assertEqual(self.damage.total_bonus(self.hero, None, proto), 100 * 0.5)
        # With a victim the term uses its current-health ratio (500 * 0.1 = 50).
        self.assertEqual(self.damage.total_bonus(self.hero, self.victim, proto), 100 * 50.5)

    def test_target_bonus_src_source_applies_with_a_negative_row_source(self):
        self.hero.attributes.mods['abt_power'] = AttrMod(org=50.0)
        self.victim.attributes.mods['phy_armor'] = AttrMod(org=200.0)
        proto = dict(type=PHYSIC, base=lam('lambda level: 0'),
                     target_bonus=[dict(source=lam('lambda level: -30'), power=lam('lambda level: 0.1'),
                                        src_source=lam('lambda level: 10'),
                                        src_power=lam('lambda level: 0.2'))])
        # power = 0.1 + 0.2 * 50 = 10.1; source -30 uses the victim's armor (200).
        self.assertAlmostEqual(self.damage.total_bonus(self.hero, self.victim, proto), 200 * 10.1)

    def test_hero_spell_takes_no_health_ratio_bonus_from_a_building_victim(self):
        self.victim.unit_type = 6
        self.victim.health, self.victim.max_health = 500, 1000
        proto = dict(type=PHYSIC, base=lam('lambda level: 100'),
                     target_bonus=[dict(source=lam('lambda level: -60'), power=lam('lambda level: 0.1'))])
        self.assertEqual(self.damage.attacker_damage(self.hero, self.victim, CH, 0.1), 0)
        self.assertEqual(self.damage.total_bonus(self.hero, self.victim, proto), 100)
        # A hero victim keeps the source ratio term.
        self.victim.unit_type = 1
        self.assertAlmostEqual(self.damage.attacker_damage(self.hero, self.victim, CH, 0.1), 50)
        self.assertAlmostEqual(self.damage.total_bonus(self.hero, self.victim, proto), 150)

    def test_building_victim_exemption_covers_ch_lh_mh_only(self):
        self.victim.unit_type = 6
        self.victim.health, self.victim.max_health = 500, 1000
        self.victim.attributes.mods['abt_power'] = AttrMod(org=50.0)
        for source in (-50, CH, LH):
            self.assertEqual(self.damage.attacker_damage(self.hero, self.victim, source, 0.1), 0)
        # A non-health-ratio type is unaffected by the exemption (AP on the victim).
        self.assertAlmostEqual(self.damage.attacker_damage(self.hero, self.victim, -AP, 0.1), 5)

    def test_exemption_needs_both_a_hero_attacker_and_a_building_victim(self):
        self.victim.unit_type = 6
        self.victim.health, self.victim.max_health = 500, 1000
        self.assertEqual(self.damage.attacker_damage(self.hero, self.victim, CH, 0.1), 0)
        self.hero.unit_type = 4
        self.assertAlmostEqual(self.damage.attacker_damage(self.hero, self.victim, CH, 0.1), 50)


if __name__ == '__main__':
    unittest.main()
