"""Unaccepted v3 successor: pre-add events now ported; original and v2 preserved."""
"""Bounded post-delete callbacks on supported neutral buffs."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class BuffDeleteCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_delete_callback_sees_removed_buff_restored_attributes_and_notification(self):
        with patch.dict(kit_core.BUFFS[100161], notify_client=True):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            calls = []
            mark = len(self.combat.events)
            def deleted(argument):
                calls.append((argument, buff.is_released, 100161 in self.kit.buffs,
                              self.hero.attributes.effective('damage_reduce'),
                              [name for name, _ in events(self.combat, mark)], list(self.core.timers)))
            buff.on_del_callback, buff.on_del_callbackargs = deleted, (buff,)
            self.core.del_buff(self.hero, 100161)
            self.assertEqual(calls, [(buff, False, False, 1, ['NotifyDelBuff'], [])])
            self.assertTrue(buff.is_released)

    def test_deleted_event_follows_local_callback_with_source_arguments_before_release(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        calls = []
        buff.on_del_callback = lambda: calls.append('local')
        self.core.subscribe(self.kit, 'ON_DELETED_BUFF', 'event',
                            lambda event_buff_id, event_buff:
                            calls.append((event_buff_id, event_buff, event_buff.is_released)))
        self.core.del_buff(self.hero, 100161)
        self.assertEqual(calls, ['local', (100161, buff, False)])
        self.assertTrue(buff.is_released)

    def test_expiration_calls_once_and_repeat_delete_does_nothing(self):
        buff = self.core.add_buff(self.hero, kit_core.GOHOME, None, 1000)
        calls = []
        buff.on_del_callback = lambda: calls.append('expired')
        self.combat.tick = 1000
        self.core.advance(1000)
        self.core.del_buff(self.hero, kit_core.GOHOME, buff.guid)
        self.core.advance(2000)
        self.assertEqual(calls, ['expired'])

    def test_same_id_readd_in_callback_survives_old_release_and_stale_delete(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        created = []
        buff.on_del_callback = lambda: created.append(self.core.add_buff(self.hero, 100161, None, 2000))
        self.core.del_buff(self.hero, 100161)
        replacement = created[0]
        self.assertIs(self.kit.buffs[100161], replacement)
        self.assertNotEqual(buff.guid, replacement.guid)
        self.assertTrue(buff.is_released)
        self.assertFalse(replacement.is_released)
        self.core.del_buff(self.hero, 100161, buff.guid)
        self.assertIs(self.kit.buffs[100161], replacement)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)

    def test_deleted_event_can_be_subscribed_before_attribute_buff_is_created(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_DELETED_BUFF', 'event', lambda **args: calls.append(args))
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.core.del_buff(self.hero, 100161)
        self.assertEqual(calls, [dict(event_buff_id=100161, event_buff=buff)])

    def test_zero_amount_delete_delivers_post_delete_callback_once(self):
        with patch.dict(kit_core.BUFFS[100161], max_amount=3):
            buff = self.core.add_buff(self.hero, 100161, None, 1000, amount=2)
            calls = []
            buff.on_del_callback = lambda: calls.append(buff.amount)
            self.core.modify_buff_amount(self.hero, 100161, amount=0)
            self.assertEqual(calls, [0])
            self.assertTrue(buff.is_released)
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_death_cleans_ordinary_buff_and_retains_reserved_buff_callback(self):
        ordinary = self.core.add_buff(self.hero, 100161, None, 1000)
        calls = []
        ordinary.on_del_callback = lambda: calls.append('ordinary')
        with patch.dict(kit_core.BUFFS[kit_core.GOHOME], force_reserve_on_died=True):
            reserved = self.core.add_buff(self.hero, kit_core.GOHOME, None, 2000)
            reserved.on_del_callback = lambda: calls.append('reserved')
            self.hero.is_dead = True
            self.core.died(self.hero.guid)
            self.assertEqual(calls, ['ordinary'])
            self.assertTrue(ordinary.is_released)
            self.assertFalse(reserved.is_released)
            self.assertIs(self.kit.buffs[kit_core.GOHOME], reserved)
            self.combat.tick = 2000
            self.core.advance(2000)
            self.assertEqual(calls, ['ordinary', 'reserved'])

    def test_throwing_local_callback_leaves_removed_state_and_skips_deleted_event(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        def broken():
            raise RuntimeError('delete callback failure')
        buff.on_del_callback = broken
        self.core.subscribe(self.kit, 'ON_DELETED_BUFF', 'event', lambda **args: self.fail('later event'))
        with self.assertRaisesRegex(RuntimeError, 'delete callback failure'):
            self.core.del_buff(self.hero, 100161)
        self.assertNotIn(100161, self.kit.buffs)
        self.assertFalse(self.core.timers)
        self.assertFalse(buff.is_released)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_preadd_lifecycle_event_now_runs_before_creation(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_BEFORE_ADDED_BUFF', 'event', lambda **args: calls.append(args))
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertIs(self.kit.buffs[100161], buff)
        self.assertEqual(calls, [dict(event_spell=None, event_buff_id=100161,
                                     left_duration=1000, max_duration=1000, extra_duration_list=[])])


if __name__ == '__main__':
    unittest.main()
