"""Attribute consumers on existing basic, soldier and tower damage entry points."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.basic_attack import Cast, DATA as ATTACK, physical_damage
from server.combat_gateway.combat_damage import ActionContext, UnsupportedCombat
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.kit_attributes import KitAttrMod, SHIELDS
from server.combat_gateway.kit_core import Spell


class AttackAttributes(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core = self.combat.kits
        self.damage = KitDamage(self.core)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]

    def tearDown(self):
        self.combat.close()

    def test_basic_hit_entry_consumes_normal_attack_reductions(self):
        self.victim.x, self.victim.z = self.hero.x + 5, self.hero.z
        self.victim.pos_snapshot.clear()
        self.victim.pos_snapshot.append((self.victim.x, self.victim.z))
        attrs = self.core.attributes
        for name, kind, value in [('damage_reduce', 'pctr', .2), ('atk_block', 'val', 10),
                                  ('atk_damage_reduce', 'pctr', .1), ('phy_damage_reduce', 'pctr', .3),
                                  ('phy_block', 'val', 500)]:
            attrs.modify(self.victim, name, kind, value)
        context = ActionContext(self.hero, 100101, 1, True, False, cast_guid=999, hit_event='hit')
        cast = Cast(context, self.victim, 0, 0, 0, fired={'hit'})
        self.combat.attacks.casts[11] = cast
        before = self.victim.health
        result = self.combat.apply_physical_damage(cast)
        raw = (self.hero.attack_damage * ATTACK['power'] * .8 - 10) * .9 * .7
        expected = int(raw * (1 - self.victim.armor / (500 + self.victim.armor)))
        self.assertEqual(before - self.victim.health, expected)
        self.assertTrue(result['applied'])

    def test_real_buff_reduces_soldier_hit_and_expiration_restores_damage(self):
        self.combat.enable_waves()
        event = next(e for e in self.combat.waves.events if e['faction'] == 2)
        soldier = self.combat.waves.create(event, 0)
        self.core.add_buff(self.hero, 100161, None, 1000)
        before = self.hero.health
        self.combat.wave_damage(soldier, self.hero, 100, soldier.atk_spell)
        expected = int(80 * (1 - self.hero.armor / (500 + self.hero.armor)))
        self.assertEqual(before - self.hero.health, expected)
        self.combat.tick = 1000
        self.core.advance(1000)
        before = self.hero.health
        self.combat.wave_damage(soldier, self.hero, 100, soldier.atk_spell)
        self.assertEqual(before - self.hero.health, int(100 * (1 - self.hero.armor / (500 + self.hero.armor))))

    def test_tower_skips_defensive_multipliers_but_consumes_post_armor_enhancement(self):
        towers = self.combat.towers
        spell = towers.spells[24]
        protos = towers.spell_row(24)['damage']
        baseline = towers.tower_damage(spell, self.hero, protos[4], protos[5], 1)
        self.core.add_buff(self.hero, 100161, None, 1000)
        for name in ('atk_block', 'phy_block'):
            self.core.attributes.modify(self.hero, name, 'val', 9999)
        self.assertEqual(towers.tower_damage(spell, self.hero, protos[4], protos[5], 1), baseline)
        self.core.attributes.modify(self.hero, 'phy_damage_enhance', 'val', .5)
        main, addition = towers.tower_damage(spell, self.hero, protos[4], protos[5], 1)
        self.assertEqual((main, addition), (int(baseline[0] * 1.5), baseline[1]))
        self.hero.immune_physical = True
        self.assertEqual(towers.tower_damage(spell, self.hero, protos[4], protos[5], 1), (main, addition))

    def test_modified_attacker_against_building_uses_existing_protection(self):
        towers = self.combat.towers
        target = towers.target(24)
        towers.spells[24].hero_enemy_set[self.hero.guid] = {}
        self.hero.x, self.hero.z = target.x + 5, target.z
        baseline = towers.hero_hit_amount(self.hero, target, 1)
        self.core.attributes.modify(self.hero, 'atk_damage_ratio', 'val', 1)
        raw = self.hero.attack_damage * 2 * towers.damage_reduce(24, self.combat.tick)
        expected = int(raw * (1 - target.armor / (500 + target.armor)))
        self.assertEqual(towers.hero_hit_amount(self.hero, target, 1), expected)
        self.assertGreater(expected, baseline)

    def test_unsupported_damage_callbacks_and_vamp_refuse_before_health(self):
        before = self.victim.health, len(self.combat.events)
        self.core.subscribe(self.core.heroes[11], 'ON_BEFORE_MAKE_DAMAGE', 'x', lambda **_: None)
        with self.assertRaises(UnsupportedCombat):
            self.damage.physical_attack(self.hero, self.victim, 100)
        self.core.unsubscribe(self.core.heroes[11], 'ON_BEFORE_MAKE_DAMAGE', 'x')
        self.core.attributes.modify(self.hero, 'atk_vamp', 'val', .1, notify=False)
        with self.assertRaises(UnsupportedCombat):
            self.damage.physical_attack(self.hero, self.victim, 100)
        self.assertEqual((self.victim.health, len(self.combat.events)), before)

    def test_neutral_basic_calculation_and_extra_armor_penetration(self):
        base = self.hero.attack_damage * ATTACK['power']
        self.assertEqual(self.damage.physical_attack(self.hero, self.victim, base), physical_damage(self.hero, self.victim))
        original = self.victim.armor
        self.core.attributes.modify(self.victim, 'phy_armor', 'val', 100)
        self.core.attributes.modify(self.hero, 'pene_extra_phy_percent', 'val', .5)
        armor = original + 50
        self.assertEqual(self.damage.physical_attack(self.hero, self.victim, base), int(base * (1 - armor / (500 + armor))))

    def test_shield_attributes_refused_and_preexisting_shields_guard_all_health_paths(self):
        before = self.victim.health, len(self.combat.events), dict(self.victim.attributes.mods)
        for name in SHIELDS:
            with self.subTest(name=name):
                with self.assertRaises(UnsupportedCombat):
                    self.core.attributes.modify(self.victim, name, 'val', 100)
                self.assertEqual((self.victim.health, len(self.combat.events), self.victim.attributes.mods), before)
                self.victim.attributes.mods[name] = KitAttrMod(org=100)
                try:
                    with self.assertRaises(UnsupportedCombat):
                        self.damage.physical_attack(self.hero, self.victim, 100)
                    with self.assertRaises(UnsupportedCombat):
                        self.damage.deal_damage({'type': 1, 'base': 100}, self.hero, Spell(100121, 'spl2', 999), [self.victim])
                    context = ActionContext(self.hero, 100101, 1, True, False)
                    with self.assertRaises(UnsupportedCombat):
                        self.combat._apply_health(context, self.victim, 100, 7, False, True)
                    self.assertEqual((self.victim.health, len(self.combat.events)), before[:2])
                finally:
                    del self.victim.attributes.mods[name]


if __name__ == '__main__':
    unittest.main()
