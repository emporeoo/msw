"""Constant-power level bonuses retain their source creation-level snapshot."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway import kit_core
from server.combat_gateway.kit_damage import attribute
from server.combat_gateway.combat_damage import UnsupportedCombat
import level_bonus_source_sol2 as evidence


class BuffLevelBonus(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def test_source_literals_and_class_qualified_constructor_reproduce(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertEqual(dict(buffs=value['buffs']), json.loads(evidence.PRODUCTION.read_text()))
        for key, row in value['buffs'].items():
            self.assertEqual(kit_core.BUFFS[int(key)], row)
        self.assertEqual(set(value['functions']['gcore/entities/buff.py']), {'Buff.__init__'})

    def test_actual_damage_buff_adds_flat_base_plus_caster_level_then_removes(self):
        attack = self.hero.attack_damage
        buff = self.core.add_buff(self.hero, 4001808, None, 0)
        self.assertEqual(self.hero.attack_damage, attack + 30 + 3 * self.hero.level)
        self.core.del_buff(self.hero, buff.buff_id)
        self.assertEqual(self.hero.attack_damage, attack)

    def test_actual_defense_buff_uses_level18_caster_values(self):
        self.combat.economy.add_unit_exp(self.hero, 10 ** 8)
        armor = attribute(self.hero, 'phy_armor')
        resist = attribute(self.hero, 'mgc_resist')
        buff = self.core.add_buff(self.hero, 10846104, None, 0)
        self.assertEqual(attribute(self.hero, 'phy_armor'), armor + 112)
        self.assertEqual(attribute(self.hero, 'mgc_resist'), resist + 112)
        self.core.del_buff(self.hero, buff.buff_id)
        self.assertEqual(attribute(self.hero, 'phy_armor'), armor)
        self.assertEqual(attribute(self.hero, 'mgc_resist'), resist)

    def test_refresh_after_levelup_keeps_initial_bonus_and_expiry_removes_exact_value(self):
        self.core.add_buff(self.hero, 4001808, None, 5000)
        self.combat.economy.add_unit_exp(self.hero, 10 ** 8)
        base = self.hero.attributes.mods['atk_damage'].org
        self.assertEqual(self.hero.level, 18)
        self.assertEqual(self.hero.attack_damage, base + 33)
        self.combat.tick = 1000
        buff = self.core.add_buff(self.hero, 4001808, None, 5000)
        self.assertEqual(self.hero.attack_damage, base + 33)
        self.combat.tick = 6000
        self.core.advance(6000)
        self.assertTrue(buff.is_released)
        self.assertEqual(self.hero.attack_damage, base)

    def test_stack_growth_after_levelup_uses_initial_level_and_delta_cleanup(self):
        with patch.dict(kit_core.BUFFS[10846104], max_amount=3):
            buff = self.core.add_buff(self.hero, 10846104, None, 0)
            self.combat.economy.add_unit_exp(self.hero, 10 ** 8)
            base = self.hero.attributes.mods['phy_armor'].org
            self.core.modify_buff_amount(self.hero, buff.buff_id, add_amount=1)
            self.assertEqual(attribute(self.hero, 'phy_armor'), base + 88)
            self.core.modify_buff_amount(self.hero, buff.buff_id, amount=1)
            self.assertEqual(attribute(self.hero, 'phy_armor'), base + 44)
            self.core.del_buff(self.hero, buff.buff_id)
            self.assertEqual(attribute(self.hero, 'phy_armor'), base)

    def test_cross_caster_replacement_uses_new_caster_level_and_new_snapshot(self):
        old = self.core.add_buff(self.hero, 4001808, None, 0)
        caster = self.combat.heroes[16]
        self.combat.economy.add_unit_exp(caster, 10 ** 8)
        attack = self.hero.attributes.mods['atk_damage'].org
        spell = kit_core.Spell(100121, 'spl2', 999, caster_guid=16)
        buff = self.core.add_buff(self.hero, 4001808, spell, 0)
        self.assertTrue(old.is_released)
        self.assertEqual(self.hero.attack_damage, attack + 84)
        self.core.del_buff(self.hero, buff.buff_id)
        self.assertEqual(self.hero.attack_damage, attack)

    def test_reserved_combined_buff_survives_death_and_manual_delete_removes_both(self):
        attack = self.hero.attack_damage
        penetration = attribute(self.hero, 'pene_phy')
        buff = self.core.add_buff(self.hero, 4001808, None, 0)
        self.assertEqual(self.hero.attack_damage, attack + 33)
        self.assertEqual(attribute(self.hero, 'pene_phy'), penetration + 43)
        self.assertEqual(attribute(self.hero, 'shield'), 155)
        self.hero.is_dead = True
        self.core.died(11)
        self.assertIs(self.kit.buffs[buff.buff_id], buff)
        self.core.del_buff(self.hero, buff.buff_id)
        self.assertEqual(self.hero.attack_damage, attack)
        self.assertEqual(attribute(self.hero, 'pene_phy'), penetration)
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_other_sources_target_bonuses_and_dynamic_power_refuse_before_mutation(self):
        for change in (dict(self_bonus=[dict(source=20, power=1)]),
                       dict(target_bonus=[dict(source=-110, power=1)]),
                       dict(self_bonus=[dict(source=110, power={'lambda': 'lambda level: level'})])):
            with self.subTest(change=change), patch.dict(kit_core.BUFFS[4001808]['attr'][1], change):
                before = self.hero.attack_damage, self.combat.guids.next_guid, len(self.combat.events)
                with self.assertRaises(UnsupportedCombat):
                    self.core.add_buff(self.hero, 4001808, None, 0)
                self.assertEqual((self.hero.attack_damage, self.combat.guids.next_guid, len(self.combat.events)), before)
                self.assertFalse(self.kit.buffs)

    def test_actual_buff_changes_existing_decoded_organic_attack_damage(self):
        from server.combat_gateway.tests.test_phase7h2_hero_combat import organic, send_attack, at
        combat, runtime, hero, target, movement = organic()
        self.addCleanup(combat.close)
        core = combat.enable_kits()
        before = target.health
        attack = hero.attack_damage
        penetration = attribute(hero, 'pene_phy')
        core.add_buff(hero, 4001808, None, 0)
        self.assertEqual(hero.attack_damage, attack + 33)
        self.assertTrue(send_attack(combat, movement, target)['queued'])
        at(runtime, 400)
        hit = next(row for row in combat.attacks.results if row['event'] == 'hit')
        self.assertFalse(hit.get('rejected'), hit)
        armor = max(0, target.armor - penetration - 43)
        self.assertEqual(before - target.health, int((attack + 33) * 500 / (500 + armor)))
