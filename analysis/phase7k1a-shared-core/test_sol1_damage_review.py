"""End-to-end regressions from the independent DeepSeek increment review."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway import kit_core
from server.combat_gateway.hero_attributes import AttrMod


class DamageReview(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.damage = KitDamage(self.core)
        self.attacker, self.victim = self.combat.heroes[16], self.combat.heroes[11]
        self.spell = Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def test_addition_spell_interrupts_recall_through_damage_entry(self):
        self.victim.x = self.victim.z = -100
        self.core.command(11, 'common10000', None)
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell,
                                [self.victim], sub_type=5)
        self.assertIsNone(self.core.heroes[11].cur_spell)
        self.assertIs(self.combat.damage_batch[-1][6], False)

    def test_unrecognised_take_damage_subscriber_refuses_before_mutation(self):
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_DAMAGE', 123, lambda **_: None)
        before = self.victim.health, len(self.combat.events)
        from server.combat_gateway.combat_damage import UnsupportedCombat
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])
        self.assertEqual((self.victim.health, len(self.combat.events)), before)

    def test_addition_vamps_but_normal_range_does_not(self):
        self.attacker.attributes.mods['all_vamp'] = AttrMod(val=.5)
        self.attacker.health -= 1000
        before = self.attacker.health
        self.damage.deal_damage(dict(type=3, base=100, is_aoe=False), self.attacker,
                                self.spell, [self.victim], sub_type=5)
        self.assertEqual(self.attacker.health - before, 50)
        before = self.attacker.health
        self.damage.deal_damage(dict(type=3, base=100, is_aoe=False), self.attacker,
                                self.spell, [self.victim], sub_type=7)
        self.assertEqual(self.attacker.health, before)

    def test_vamp_uses_pre_shield_damage_and_precedes_victim_health(self):
        self.attacker.attributes.mods['all_vamp'] = AttrMod(val=.5)
        self.attacker.health -= 1000
        self.core.attributes.modify(self.victim, 'max_res', 'val', 500)
        self.victim.res_type, self.victim.resource = 5, 500
        before = self.attacker.health, self.victim.health
        with patch.object(self.damage, '_modify_health', wraps=self.damage._modify_health) as modify:
            self.damage.deal_damage(dict(type=3, base=100, is_aoe=False), self.attacker,
                                    self.spell, [self.victim])
        self.assertEqual(self.attacker.health - before[0], 50)
        self.assertEqual(self.victim.health, before[1])
        self.assertTrue(modify.called)

    def test_floor_preflight_uses_clamped_health_reduction(self):
        self.victim.immune_health_pct = .3
        self.victim.health = self.victim.max_health * .3 + 1
        self.victim.before_kill_proxy = True
        self.damage.deal_damage(dict(type=3, base=100000), self.attacker, self.spell, [self.victim])
        self.assertAlmostEqual(self.victim.health, self.victim.max_health * .3)

    def test_first_buff_amount_is_capped(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3):
            buff = self.core.add_buff(self.victim, 100161, None, 1000, amount=10)
            self.assertEqual(buff.amount, 3)
            self.assertAlmostEqual(self.victim.attributes.effective('damage_reduce'), .4)

    def test_forbid_cancellation_precedes_spell_end_module(self):
        with patch.dict(kit_core.SPELLS[10000], forbid_icon=[1]):
            self.core.command(11, 'common10000', None)
            mark = len(self.combat.events)
            self.core.end(11)
            names = [name for name, _ in events(self.combat, mark)]
            self.assertLess(names.index('NotifyCancelSpellForbid'), names.index('NotifyTownPortalStatus'))

    def test_fully_absorbed_damage_still_interrupts_recall(self):
        self.victim.x = self.victim.z = -100
        self.core.command(11, 'common10000', None)
        self.core.attributes.modify(self.victim, 'max_res', 'val', 500)
        self.victim.res_type, self.victim.resource = 5, 500
        before = self.victim.health
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])
        self.assertIsNone(self.core.heroes[11].cur_spell)
        self.assertEqual(self.victim.health, before)

    def test_replaced_recall_callback_is_not_a_recognised_subscriber(self):
        self.victim.x = self.victim.z = -100
        self.core.command(11, 'common10000', None)
        kit = self.core.heroes[11]
        self.core.subscribe(kit, 'ON_TAKE_DAMAGE', kit.cur_spell.guid, lambda **_: None)
        from server.combat_gateway.combat_damage import UnsupportedCombat
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])

    def test_fatal_callback_refusal_precedes_shield_spending_and_lifesteal(self):
        self.core.attributes.modify(self.victim, 'max_res', 'val', 500)
        self.victim.res_type, self.victim.resource = 5, 500
        self.victim.fatal_proxy = True
        self.attacker.attributes.mods['all_vamp'] = AttrMod(val=.5)
        self.attacker.health -= 1000
        before = self.victim.health, self.victim.resource, self.attacker.health, len(self.combat.events)
        from server.combat_gateway.combat_damage import UnsupportedCombat
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(dict(type=3, base=100000), self.attacker, self.spell, [self.victim])
        self.assertEqual((self.victim.health, self.victim.resource, self.attacker.health, len(self.combat.events)), before)


if __name__ == '__main__':
    unittest.main()
