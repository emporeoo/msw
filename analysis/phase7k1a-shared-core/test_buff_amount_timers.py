"""Source per-amount timers on the existing neutral match clock."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class BuffAmountTimers(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]

    def tearDown(self):
        self.combat.close()

    def advance(self, tick):
        self.combat.tick = tick
        self.core.advance(tick)

    def test_bytecode_branch_proof_regenerates(self):
        import json
        import verify_buff_timer_branches as proof
        self.assertEqual(proof.derive(), json.loads(proof.TARGET.read_text()))
        import verify_buff_timer_runtime as runtime
        self.assertEqual(runtime.derive(), json.loads(runtime.TARGET.read_text()))

    def test_multi_loop_staggered_expiries_remove_only_their_stacks(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=3):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            self.assertIsNone(buff.timer)
            self.assertEqual(len(buff.each_amount_timers), 2)
            self.advance(500)
            self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual((buff.amount, buff.expire), (3, 1500))
            self.advance(1000)
            self.assertEqual(buff.amount, 1)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)
            self.advance(1500)
            self.assertFalse(self.core.heroes[11].buffs)
            self.assertFalse(self.core.timers)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_multi_loop_at_cap_refreshes_oldest_timer_only(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=3):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
            self.advance(500)
            self.core.add_buff(self.hero, 100161, None, 2000)
            self.advance(1000)
            self.assertEqual(buff.amount, 1)
            self.assertEqual(buff.expire, 2500)
            self.advance(2500)
            self.assertFalse(self.core.heroes[11].buffs)

    def test_multi_loop_manual_decrement_removes_oldest_deadline(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=3):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            self.advance(500)
            self.core.add_buff(self.hero, 100161, None, 2000)
            self.core.modify_buff_amount(self.hero, 100161, add_amount=-1)
            self.assertEqual((buff.amount, buff.expire), (1, 2500))
            self.advance(1000)
            self.assertIn(100161, self.core.heroes[11].buffs)
            self.advance(2500)
            self.assertFalse(self.core.heroes[11].buffs)

    def test_decrement_refresh_keeps_one_timer_and_drops_one_stack_each_period(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=4):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
            self.assertEqual(len(self.core.timers), 1)
            self.advance(1000)
            self.assertEqual((buff.amount, buff.expire), (2, 2000))
            self.advance(2000)
            self.assertEqual((buff.amount, buff.expire), (1, 3000))
            self.advance(3000)
            self.assertFalse(self.core.heroes[11].buffs)
            self.assertFalse(self.core.timers)

    def test_decrement_refresh_at_cap_uses_requested_duration_then_original_period(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=4):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
            self.advance(500)
            self.core.add_buff(self.hero, 100161, None, 250)
            self.assertEqual(buff.expire, 750)
            self.advance(750)
            self.assertEqual((buff.amount, buff.expire), (2, 1750))

    def test_remain_and_none_keep_original_deadline_on_additions(self):
        for mode in (0, 2):
            with self.subTest(mode=mode), patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=mode):
                self.combat.tick = 0
                buff = self.core.add_buff(self.hero, 100161, None, 1000)
                self.advance(500)
                self.core.add_buff(self.hero, 100161, None, 2000, amount=2)
                self.core.add_buff(self.hero, 100161, None, 2000)
                self.assertEqual((buff.amount, buff.expire), (3, 1000))
                self.advance(1000)
                self.assertFalse(self.core.heroes[11].buffs)

    def test_death_cancels_all_per_amount_callbacks(self):
        for mode in (3, 4):
            with self.subTest(mode=mode), patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=mode):
                self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
                self.core.died(11)
                self.assertFalse(self.core.timers)
                self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_scaled_buff_clock_refuses_before_guid_timer_or_attribute_mutation(self):
        for field in ('time_rate', 'time_scaling', 'buff_update_scale'):
            setattr(self.hero, field, .5)
            before = self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers)
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)
            setattr(self.hero, field, 1)

    def test_multi_loop_same_amount_assignment_does_not_refresh_or_notify(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=3, notify_client=True):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            before = dict(buff.each_amount_timers), len(self.combat.events)
            self.advance(500)
            self.core.modify_buff_amount(self.hero, 100161, amount=2, left_duration=5000)
            self.assertEqual((buff.each_amount_timers, len(self.combat.events)), before)

    def test_multi_loop_zero_duration_addition_can_leave_an_untimed_stack(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=3):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            self.advance(500)
            self.core.add_buff(self.hero, 100161, None, 0)
            self.advance(1000)
            self.assertEqual(buff.amount, 1)
            self.assertEqual(list(buff.each_amount_timers.values()), [1000])
            self.assertEqual(buff.expire, 1000)
            self.assertFalse(self.core.timers)

    def test_new_amount_timer_truncates_duration_with_one_millisecond_minimum(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=3):
            buff = self.core.add_buff(self.hero, 100161, None, .5)
            self.assertEqual(buff.expire, 1)
            self.advance(1)
            self.assertFalse(self.core.heroes[11].buffs)

    def test_reset_can_leave_a_nonfuture_timer_inactive_without_reallocating_its_id(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3, amount_timer_type=4):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
            timer = buff.timer
            self.advance(500)
            self.core.add_buff(self.hero, 100161, None, .5)
            self.assertEqual((buff.timer, buff.expire), (timer, 500))
            self.assertFalse(self.core.timers)
            self.advance(1500)
            self.assertEqual(buff.amount, 3)

    def test_foreign_hero_copy_cannot_add_or_modify_match_buff(self):
        from dataclasses import replace
        foreign = replace(self.hero)
        with self.assertRaises(UnsupportedCombat):
            self.core.add_buff(foreign, 100161, None, 1000)
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        with self.assertRaises(UnsupportedCombat):
            self.core.modify_buff_amount(foreign, 100161, amount=0)
        self.assertEqual(buff.amount, 1)


if __name__ == '__main__':
    unittest.main()
