"""Source REFRESH_TIMER decrement, zero-delete and once-only extra attributes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class BuffAmounts(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.proto = patch.dict(kit_core.BUFFS[100161], max_amount=3, notify_client=True)
        self.proto.start()

    def tearDown(self):
        self.proto.stop()
        self.combat.close()

    def test_decrement_restores_only_removed_stack_and_refreshes_source_maximum(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
        self.combat.tick = 500
        self.core.modify_buff_amount(self.hero, 100161, add_amount=-1)
        self.assertEqual((buff.amount, buff.expire), (2, 1500))
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .6)
        self.core.del_buff(self.hero, 100161)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_zero_amount_notifies_before_delete_and_cancels_timer(self):
        self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
        mark = len(self.combat.events)
        self.assertIsNone(self.core.modify_buff_amount(self.hero, 100161, add_amount=-2))
        self.assertFalse(self.core.heroes[11].buffs)
        self.assertFalse(self.core.timers)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)
        got = events(self.combat, mark)
        self.assertEqual([name for name, _ in got], ['NotifyModifyBuffAmount', 'NotifyDelBuff'])
        self.assertEqual(got[0][1][-2], 0)

    def test_set_amount_and_no_refresh_preserve_deadline(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=3)
        self.combat.tick = 500
        timer = buff.timer
        self.core.modify_buff_amount(self.hero, 100161, amount=1, refresh_timer=False)
        self.assertEqual((buff.amount, buff.expire, buff.timer), (1, 1000, timer))
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)

    def test_extra_value_applies_once_and_is_removed_only_at_zero(self):
        attr = dict(kit_core.BUFFS[100161]['attr'][0], extra_value=.1)
        with patch.dict(kit_core.BUFFS[100161], attr=[attr]):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .5)
            self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual(buff.amount, 3)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .3)
            self.core.modify_buff_amount(self.hero, 100161, amount=2)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .5)
            self.core.modify_buff_amount(self.hero, 100161, amount=0)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_negative_result_and_ambiguous_change_refuse_without_mutation(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        before = deepcopy(buff), list(self.core.timers), len(self.combat.events)
        for kwargs in (dict(add_amount=-2), dict(add_amount=1, amount=2), dict(amount=1.5)):
            with self.assertRaises(UnsupportedCombat):
                self.core.modify_buff_amount(self.hero, 100161, **kwargs)
            self.assertEqual((buff, self.core.timers, len(self.combat.events)), before)

    def test_amount_hook_registration_refuses_while_attribute_buff_is_active(self):
        self.core.add_buff(self.hero, 100161, None, 1000)
        with self.assertRaises(UnsupportedCombat):
            self.core.subscribe(self.core.heroes[11], 'ON_BUFF_AMOUNT_MODYFY', 'x', lambda **_: None)

    def test_zero_duration_increment_still_refreshes_existing_maximum(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.combat.tick = 500
        self.core.add_buff(self.hero, 100161, None, 0)
        self.assertEqual((buff.amount, buff.expire), (2, 1500))


if __name__ == '__main__':
    unittest.main()
