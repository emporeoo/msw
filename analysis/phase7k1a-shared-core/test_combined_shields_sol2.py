"""Actual armor/shield buffs through damage, refresh, break and cleanup."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.kit_damage import KitDamage, attribute
from server.combat_gateway.combat_damage import UnsupportedCombat
import combined_shield_source_sol2 as evidence


class CombinedShields(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.core = self.combat.kits
        self.hero, self.attacker = self.combat.heroes[11], self.combat.heroes[16]
        self.kit = self.core.heroes[11]
        self.spell = kit_core.Spell(100121, 'spl2', 999, caster_guid=16)
        self.base_armor = attribute(self.hero, 'phy_armor')
        self.base_resist = attribute(self.hero, 'mgc_resist')

    def add(self, bid=1007413, spell=None):
        return self.core.add_buff(self.hero, bid, spell, 0)

    def hit(self, value, kind=3):
        return KitDamage(self.core).deal_damage(dict(type=kind, base=value), self.attacker,
                                                self.spell, [self.hero])

    def assert_clean(self):
        self.assertEqual(attribute(self.hero, 'phy_armor'), self.base_armor)
        self.assertEqual(attribute(self.hero, 'mgc_resist'), self.base_resist)
        self.assertEqual(attribute(self.hero, 'shield'), 0)
        self.assertFalse(self.kit.buffs)
        self.assertFalse(self.core.timers)

    def test_source_rows_and_lifecycle_fingerprints_reproduce(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertEqual(dict(buffs=value['buffs']), json.loads(evidence.PRODUCTION.read_text()))
        for key, proto in value['buffs'].items():
            self.assertEqual(kit_core.BUFFS[int(key)], proto)

    def test_all_four_source_ranks_apply_and_remove_owned_defense(self):
        for bid, ratio in zip(range(1007413, 1007417), (.4, .6, .8, 1.0)):
            with self.subTest(buff=bid):
                buff = self.add(bid)
                self.assertEqual(attribute(self.hero, 'phy_armor'), self.base_armor * (1 + ratio))
                self.assertEqual(attribute(self.hero, 'mgc_resist'), self.base_resist * (1 + ratio))
                self.assertEqual(attribute(self.hero, 'shield'), .2 * self.hero.max_health)
                self.assertEqual(len(buff.shield_effects), 1)
                self.core.del_buff(self.hero, bid)
                self.assert_clean()

    def test_partial_physical_hit_uses_increased_armor_and_preserves_defense(self):
        buff = self.add()
        before = self.hero.health
        shield = attribute(self.hero, 'shield')
        expected = int(100 * 500 / (500 + self.base_armor * 1.4))
        self.hit(100, 1)
        self.assertEqual(self.hero.health, before)
        self.assertEqual(attribute(self.hero, 'shield'), shield - expected)
        self.assertFalse(buff.is_released)
        self.assertEqual(attribute(self.hero, 'phy_armor'), self.base_armor * 1.4)

    def test_refresh_retains_spent_shield_and_never_duplicates_defense(self):
        buff = self.add()
        self.hit(100)
        shield = attribute(self.hero, 'shield')
        self.combat.tick = 1000
        self.assertIs(self.add(), buff)
        self.assertEqual(buff.expire, 5000)
        self.assertEqual(attribute(self.hero, 'shield'), shield)
        self.assertEqual(attribute(self.hero, 'phy_armor'), self.base_armor * 1.4)
        self.combat.tick = 5000
        self.core.advance(5000)
        self.assertTrue(buff.is_released)
        self.assert_clean()

    def test_break_callback_sees_defense_then_deletion_removes_it(self):
        buff = self.add()
        calls = []
        self.core.subscribe(self.kit, 'ON_SHIELD_BREAK', 'witness',
                            lambda **kw: calls.append((kw['event_buff'], attribute(self.hero, 'phy_armor'))))
        shield = attribute(self.hero, 'shield')
        health = self.hero.health
        self.hit(shield + 100)
        self.assertEqual(calls, [(buff, self.base_armor * 1.4)])
        self.assertEqual(self.hero.health, health - 100)
        self.assertTrue(buff.is_released)
        self.assert_clean()

    def test_cross_caster_replacement_removes_old_defense_and_uses_new_caster_health(self):
        old = self.add()
        buff = self.add(spell=self.spell)
        self.assertTrue(old.is_released)
        self.assertNotEqual(buff.guid, old.guid)
        self.assertEqual(buff.caster, 16)
        self.assertEqual(attribute(self.hero, 'shield'), .2 * self.attacker.max_health)
        self.assertEqual(attribute(self.hero, 'phy_armor'), self.base_armor * 1.4)
        self.core.del_buff(self.hero, buff.buff_id)
        self.assert_clean()

    def test_death_removes_shield_defense_and_timer(self):
        buff = self.add()
        self.hero.is_dead = True
        self.core.died(11)
        self.assertTrue(buff.is_released)
        self.assert_clean()

    def test_stacked_combined_configuration_refuses_before_buff_or_attribute_changes(self):
        before = len(self.combat.events), self.combat.guids.next_guid
        with patch.dict(kit_core.BUFFS[1007413], max_amount=2):
            with self.assertRaises(UnsupportedCombat):
                self.add()
        self.assertEqual((len(self.combat.events), self.combat.guids.next_guid), before)
        self.assert_clean()

    def test_combined_buff_without_declared_shield_module_refuses_before_mutation(self):
        before = len(self.combat.events), self.combat.guids.next_guid
        with patch.dict(kit_core.BUFFS[1007413], buff_code_name_list=['attr', 'sfx']):
            with self.assertRaises(UnsupportedCombat):
                self.add()
        self.assertEqual((len(self.combat.events), self.combat.guids.next_guid), before)
        self.assert_clean()

    def test_creation_callback_observes_applied_armor_and_break_cleanup_is_replicated(self):
        values = []
        self.core.subscribe(self.kit, 'ON_BEFORE_TAKE_SHIELD', 'order',
                            lambda **kw: values.append(attribute(self.hero, 'phy_armor')))
        buff = self.add()
        self.assertEqual(values, [self.base_armor * 1.4])
        self.core.del_buff(self.hero, buff.buff_id)
        self.combat.economy.flush_mods()
        names = [name for name, _ in events(self.combat)]
        self.assertIn('NotifyAddBuff', names)
        self.assertIn('NotifyDelBuff', names)
        self.assertIn('NotifyCombineUnitMod', names)
        self.assert_clean()
