"""Source grouped-buff rank replacement and neutral inherited timer shapes."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class BuffGroups(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.patches = [patch.dict(kit_core.BUFFS[bid], group_id=9000, max_amount=3)
                        for bid in (100161, 100162)]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.combat.close()

    def advance(self, tick):
        self.combat.tick = tick
        self.core.advance(tick)

    def test_same_id_refresh_keeps_group_mapping_and_guid(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual(self.kit.buff_groups, {9000: 100161})
        self.assertIs(self.core.add_buff(self.hero, 100161, None, 2000), buff)
        self.assertEqual(self.kit.buff_groups, {9000: 100161})

    def test_higher_id_replaces_attributes_combines_amount_and_releases_old_guid(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
        new = self.core.add_buff(self.hero, 100162, None, 2000)
        self.assertTrue(old.is_released)
        self.assertEqual((new.amount, new.expire), (3, 2000))
        self.assertNotEqual(old.guid, new.guid)
        self.assertEqual(self.kit.buff_groups, {9000: 100162})
        self.assertEqual(set(self.kit.buffs), {100162})
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .4)
        self.core.del_buff(self.hero, 100162)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_lower_id_is_ignored_without_mutation(self):
        current = self.core.add_buff(self.hero, 100162, None, 1000)
        before = self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers)
        self.assertIsNone(self.core.add_buff(self.hero, 100161, None, 2000))
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)
        self.assertIs(self.kit.buffs[100162], current)

    def test_remain_replacement_inherits_old_remaining_whole_buff_lifetime(self):
        self.core.add_buff(self.hero, 100161, None, 1000)
        self.advance(300)
        with patch.dict(kit_core.BUFFS[100162], amount_timer_type=2):
            new = self.core.add_buff(self.hero, 100162, None, 2000)
            self.assertEqual((new.expire, new.max_duration), (1000, 2000))
            self.advance(1000)
            self.assertFalse(self.kit.buffs)
            self.assertFalse(self.kit.buff_groups)

    def test_refresh_replacement_uses_new_duration(self):
        self.core.add_buff(self.hero, 100161, None, 1000)
        self.advance(300)
        new = self.core.add_buff(self.hero, 100162, None, 2000)
        self.assertEqual(new.expire, 2300)

    def test_multi_loop_replacement_inherits_matching_timer_count(self):
        with patch.dict(kit_core.BUFFS[100161], amount_timer_type=3, max_amount=2), \
                patch.dict(kit_core.BUFFS[100162], amount_timer_type=3, max_amount=2):
            self.core.add_buff(self.hero, 100161, None, 1000)
            self.advance(100)
            self.core.add_buff(self.hero, 100161, None, 2000)
            self.advance(300)
            new = self.core.add_buff(self.hero, 100162, None, 3000)
            self.assertEqual(sorted(new.each_amount_timers.values()), [1000, 2100])
            self.advance(1000)
            self.assertEqual(new.amount, 1)
            self.advance(2100)
            self.assertFalse(self.kit.buffs)
            self.assertFalse(self.kit.buff_groups)

    def test_multi_loop_mismatched_count_falls_back_to_new_duration(self):
        with patch.dict(kit_core.BUFFS[100161], amount_timer_type=3), \
                patch.dict(kit_core.BUFFS[100162], amount_timer_type=3):
            self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            self.advance(300)
            new = self.core.add_buff(self.hero, 100162, None, 2000)
            self.assertEqual(new.amount, 3)
            self.assertEqual(sorted(new.each_amount_timers.values()), [2300, 2300, 2300])

    def test_single_amount_new_variant_caps_combined_amount_at_one(self):
        self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
        with patch.dict(kit_core.BUFFS[100162], max_amount=1):
            new = self.core.add_buff(self.hero, 100162, None, 1000)
            self.assertEqual(new.amount, 1)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)

    def test_unsupported_new_attribute_refuses_before_old_buff_is_removed(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000)
        before = self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers)
        with patch.dict(kit_core.BUFFS[100162], attr=[dict(id=1012, value=.2)]):
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100162, None, 2000)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)
        self.assertIs(self.kit.buffs[100161], old)
        self.assertFalse(old.is_released)

    def test_group_mapping_clears_on_death_and_stale_guid_preserves_replacement(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000)
        new = self.core.add_buff(self.hero, 100162, None, 1000)
        self.core.del_buff(self.hero, 100162, old.guid)
        self.assertEqual(self.kit.buff_groups, {9000: 100162})
        self.assertIs(self.kit.buffs[100162], new)
        self.core.died(11)
        self.assertFalse(self.kit.buff_groups)

    def test_real_sfx_only_buff_uses_buff_notification_without_server_fx_handler(self):
        mark = len(self.combat.events)
        buff = self.core.add_buff(self.hero, 1001117, None, 0)
        self.assertEqual((buff.expire, self.kit.buff_groups[1001117]), (4000, 1001117))
        self.assertEqual([name for name, _ in events(self.combat, mark)], ['NotifyAddBuff'])
        self.advance(4000)
        self.assertFalse(self.kit.buff_groups)
        self.assertEqual([name for name, _ in events(self.combat, mark)], ['NotifyAddBuff', 'NotifyDelBuff'])


if __name__ == '__main__':
    unittest.main()
