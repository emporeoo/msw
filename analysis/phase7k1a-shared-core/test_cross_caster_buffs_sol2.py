"""Explicit spell ownership for supported buff consumers on registered kit targets."""
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_damage import attribute
from verify_cross_caster_sol2 import derive


class CrossCasterBuffs(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.caster = self.combat.heroes[16]
        self.spell = kit_core.Spell(100121, 'spl2', 999)
        self.spell.caster_guid = 16
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_new_cross_caster_attribute_buff_keeps_source_owner(self):
        buff = self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.assertEqual((buff.caster, buff.spell_id), (16, 100121))
        self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), .8)

    def test_cross_caster_shield_uses_caster_bonus_and_target_enhancement(self):
        self.core.attributes.modify(self.caster, 'atk_damage', 'val', 100)
        self.core.attributes.modify(self.hero, 'shield_enhance', 'val', .5)
        buff = self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        expected = (45 + .5 * self.caster.attack_damage + 18 * self.caster.level) * 1.5
        self.assertEqual(buff.caster, 16)
        self.assertEqual(attribute(self.hero, 'shield'), expected)

    def test_same_id_other_caster_replaces_guid_and_carries_capped_amount(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3):
            old = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            new = self.core.add_buff(self.hero, 100161, self.spell, 2000, amount=2)
            self.assertTrue(old.is_released)
            self.assertNotEqual(old.guid, new.guid)
            self.assertEqual((new.amount, new.caster), (3, 16))
            self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), .4)
            self.core.del_buff(self.hero, 100161)
            self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), 1)

    def test_cross_caster_lower_group_rank_still_replaces_without_amount_carry(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=99, max_amount=3), \
                patch.dict(kit_core.BUFFS[100162], group_id=99, max_amount=3):
            old = self.core.add_buff(self.hero, 100162, None, 1000, amount=2)
            new = self.core.add_buff(self.hero, 100161, self.spell, 2000)
            self.assertTrue(old.is_released)
            self.assertEqual((new.buff_id, new.caster, new.amount), (100161, 16, 1))
            self.assertEqual(self.kit.buff_groups, {99: 100161})
            self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), .8)

    def test_same_caster_refresh_retains_guid_and_spent_shield(self):
        buff = self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        original = attribute(self.hero, 'shield')
        self.core.shields.absorb(self.caster, self.hero, 3, 20, commit=True)
        new = self.core.add_buff(self.hero, 1001512, self.spell, 2000)
        self.assertIs(new, buff)
        self.assertEqual(new.caster, 16)
        self.assertEqual(attribute(self.hero, 'shield'), original - 20)

    def test_cross_caster_replacement_does_not_inherit_remaining_timer(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=2):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            self.combat.tick = 300
            new = self.core.add_buff(self.hero, 100161, self.spell, 2000)
            self.assertTrue(old.is_released)
            self.assertEqual(new.expire, 2300)

    def test_foreign_caster_identity_refuses_before_replacement(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000)
        before = self.combat.guids.next_guid, len(self.combat.events), attribute(self.hero, 'damage_reduce')
        self.spell.caster_guid = 123456
        with self.assertRaises(UnsupportedCombat):
            self.core.add_buff(self.hero, 100161, self.spell, 2000)
        self.assertIs(self.kit.buffs[100161], old)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events),
                          attribute(self.hero, 'damage_reduce')), before)

    def test_different_space_returns_without_buff_mutation(self):
        self.caster.in_different_space = True
        before = self.combat.guids.next_guid, len(self.combat.events)
        self.assertIsNone(self.core.add_buff(self.hero, 100161, self.spell, 1000))
        self.assertFalse(self.kit.buffs)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)

    def test_bytecode_branches_regenerate(self):
        self.assertEqual(derive(), json.loads(Path(__file__).with_name('cross_caster_branches_sol2_v2.json').read_text()))

    def test_callbacks_publish_on_caster_then_target_with_correct_units(self):
        self.core.heroes[16] = kit_core.HeroKit(16, {})
        calls = []
        for guid, event in ((16, 'ON_BEFORE_MAKE_SHEILD'), (11, 'ON_BEFORE_TAKE_SHIELD')):
            self.core.subscribe(self.core.heroes[guid], event, 'cb',
                lambda event_buff, event_caster, event_target, event_ratio_change_list, guid=guid:
                    calls.append((guid, event_caster.guid, event_target.guid, event_buff.caster)))
        self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        self.assertEqual(calls, [(16, 16, 11, 16), (11, 16, 11, 16)])

    def test_reentrant_replacement_preserves_callback_created_buff_without_orphans(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000)
        created = []
        old.on_del_callback = lambda: created.append(self.core.add_buff(self.hero, 100161, None, 500))
        with self.assertRaises(UnsupportedCombat):
            self.core.add_buff(self.hero, 100161, self.spell, 2000)
        self.assertTrue(old.is_released)
        self.assertIs(self.kit.buffs[100161], created[0])
        self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), .8)
        self.combat.tick = 500
        self.core.advance(500)
        self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), 1)

    def test_explicit_spell_owner_cannot_be_used_by_another_damage_caster(self):
        from server.combat_gateway.kit_damage import KitDamage
        damage = KitDamage(self.core)
        before = self.caster.health, self.caster.mana, len(self.combat.events)
        for row in (dict(type=3, base=10), dict(type=5, base=10), dict(type=4, base=10)):
            with self.assertRaises(UnsupportedCombat):
                damage.deal_damage(row, self.hero, self.spell, [self.caster])
        self.assertEqual((self.caster.health, self.caster.mana, len(self.combat.events)), before)

    def test_nonreset_single_stack_replaces_and_refills_owned_shield(self):
        with patch.dict(kit_core.BUFFS[1001512], is_reset_timer=False):
            old = self.core.add_buff(self.hero, 1001512, None, 1000)
            maximum = attribute(self.hero, 'shield')
            self.core.shields.absorb(self.caster, self.hero, 3, 20, commit=True)
            self.combat.tick = 300
            new = self.core.add_buff(self.hero, 1001512, None, 2000)
            self.assertTrue(old.is_released)
            self.assertNotEqual(old.guid, new.guid)
            self.assertEqual(attribute(self.hero, 'shield'), maximum)
            self.assertEqual(new.expire, 2300)

    def test_nonreset_multi_stack_still_uses_amount_path_before_reset_flag(self):
        with patch.dict(kit_core.BUFFS[100161], is_reset_timer=False, max_amount=3):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            new = self.core.add_buff(self.hero, 100161, None, 2000)
            self.assertIs(new, old)
            self.assertEqual(old.amount, 2)
            self.core.modify_buff_amount(self.hero, 100161, add_amount=-1)
            self.assertEqual(old.amount, 1)
            self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), .8)

    def test_nonreset_replacement_cancels_old_forbid_before_new_token(self):
        with patch.dict(kit_core.BUFFS[100161], is_reset_timer=False, forbid_icon=[0]):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            new = self.core.add_buff(self.hero, 100161, None, 2000)
            self.assertTrue(old.is_released)
            self.assertIn(new.guid, self.kit.forbids['atk1'])
            self.assertNotIn(old.guid, self.kit.forbids['atk1'])


if __name__ == '__main__':
    unittest.main()
