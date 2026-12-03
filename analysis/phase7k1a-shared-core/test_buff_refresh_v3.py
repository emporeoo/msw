"""Unaccepted successor v3: source non-reset replacement supported; original and v2 preserved."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class BuffRefresh(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.hero = self.combat.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_refresh_keeps_guid_modifier_and_original_display_maximum(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        old_timer, next_guid = buff.timer, self.combat.guids.next_guid
        self.combat.tick = 500
        self.assertIs(self.core.add_buff(self.hero, 100161, None, 2000), buff)
        self.assertEqual((buff.expire, buff.max_duration), (2500, 1000))
        self.assertEqual(self.combat.guids.next_guid, next_guid)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)
        self.assertNotIn(old_timer, [row[1] for row in self.core.timers])
        self.combat.tick = 1000
        self.core.advance(1000)
        self.assertIn(100161, self.core.heroes[11].buffs)
        self.combat.tick = 2500
        self.core.advance(2500)
        self.assertEqual(self.hero.attributes.effective('damage_reduce'), 1)
        self.assertFalse(self.core.heroes[11].buffs)

    def test_zero_duration_refresh_leaves_timer_unchanged(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        before = deepcopy(buff), list(self.core.timers), len(self.combat.events)
        self.core.add_buff(self.hero, 100161, None, 0)
        self.assertEqual((buff, self.core.timers, len(self.combat.events)), before)

    def test_notify_only_refresh_sends_buff_duration_without_inactive_effect_duration(self):
        buff = self.core.add_buff(self.hero, kit_core.GOHOME, None, 1000)
        start = len(self.combat.events)
        self.combat.tick = 500
        self.core.add_buff(self.hero, kit_core.GOHOME, None, 2000)
        got = events(self.combat, start)
        self.assertEqual([name for name, _ in got], ['NotifyModifyBuffDuration'])
        self.assertEqual(got[0][1][1:-1], [kit_core.GOHOME, buff.guid, 2000, 1000])

    def test_unsupported_callback_and_combined_shield_refuse_before_mutation(self):
        for change in ({'callback': {'code': 1}}, {'shield': {'type': 1}}):
            with patch.dict(kit_core.BUFFS[100161], change):
                before = self.combat.guids.next_guid, len(self.combat.events)
                with self.assertRaises(UnsupportedCombat):
                    self.core.add_buff(self.hero, 100161, None, 1000)
                self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
                self.assertFalse(self.core.heroes[11].buffs)
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        old_timer = buff.timer
        with patch.dict(kit_core.BUFFS[100161], is_reset_timer=False):
            replacement = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertTrue(buff.is_released)
        self.assertNotEqual(replacement.guid, buff.guid)
        self.assertIs(self.core.heroes[11].buffs[100161], replacement)
        self.assertNotIn(old_timer, [row[1] for row in self.core.timers])
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)

    def test_stacking_applies_the_amount_delta_and_scales_the_modifier(self):
        with patch.dict(kit_core.BUFFS[100161], {'max_amount': 3}):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual(buff.amount, 1)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)
            self.core.add_buff(self.hero, 100161, None, 1000, amount=1)
            self.assertEqual(buff.amount, 2)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .6)
            self.core.add_buff(self.hero, 100161, None, 1000, amount=5)
            self.assertEqual(buff.amount, 3)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .4)
            self.core.del_buff(self.hero, 100161, buff.guid)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_stacking_refreshes_with_the_buff_maximum_and_notifies_amount(self):
        with patch.dict(kit_core.BUFFS[100161], {'max_amount': 3, 'notify_client': True}):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            self.combat.tick = 500
            start = len(self.combat.events)
            self.core.add_buff(self.hero, 100161, None, 4000, amount=1)
            self.assertEqual((buff.expire, buff.max_duration), (1500, 1000))
            got = events(self.combat, start)
            self.assertIn('NotifyModifyBuffAmount', [name for name, _ in got])
            self.assertEqual([name for name, _ in got].count('NotifyModifyBuffDuration'), 1)

    def test_unknown_timer_types_and_nonpositive_amounts_stay_gated(self):
        for timer_type in (-1, 99):
            with patch.dict(kit_core.BUFFS[100161], {'max_amount': 3, 'amount_timer_type': timer_type}):
                before = self.combat.guids.next_guid, len(self.combat.events)
                with self.assertRaises(UnsupportedCombat):
                    self.core.add_buff(self.hero, 100161, None, 1000)
                self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
                self.assertFalse(self.core.heroes[11].buffs)
        for amount in (0, -1, 1.0, '1'):
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100161, None, 1000, amount=amount)
            self.assertFalse(self.core.heroes[11].buffs)

    def test_initial_stacked_add_scales_the_modifier_by_the_amount(self):
        with patch.dict(kit_core.BUFFS[100161], {'max_amount': 3}):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            self.assertEqual(buff.amount, 2)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .6)
            self.core.del_buff(self.hero, 100161, buff.guid)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_death_after_refresh_cancels_current_timer(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.core.add_buff(self.hero, 100161, None, 2000)
        self.core.died(11)
        self.assertFalse(self.core.timers)
        self.assertEqual(self.hero.attributes.effective('damage_reduce'), 1)
        self.assertNotIn(buff.buff_id, self.core.heroes[11].buffs)


if __name__ == '__main__':
    unittest.main()
