"""Source amount hooks for shield/notify-only buffs, with explicit reentry boundaries."""
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_damage import attribute
from shield_amount_source_sol2 import derive, TARGET


class ShieldAmountCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.patch = patch.dict(kit_core.BUFFS[1001512], max_amount=3, shield=dict(type=1, base=100))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.combat.close()

    def add(self, amount=1):
        return self.core.add_buff(self.hero, 1001512, None, 1000, amount=amount)

    def test_pinned_source_record_regenerates(self):
        self.assertEqual(derive(), json.loads(TARGET.read_text()))

    def test_local_callback_precedes_shields_then_event_then_notify(self):
        buff = self.add()
        calls = []
        buff.on_amount_change_callback = lambda tag: calls.append((tag, buff.amount, attribute(self.hero, 'shield')))
        buff.on_amount_change_callbackargs = ('local',)
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount',
            lambda event_buff, event_old_amount, event_new_amount:
                calls.append(('event', event_old_amount, event_new_amount,
                              event_buff.amount, attribute(self.hero, 'shield'))))
        mark = len(self.combat.events)
        self.core.modify_buff_amount(self.hero, 1001512, add_amount=1)
        self.assertEqual(calls, [('local', 2, 100), ('event', 1, 2, 2, 200)])
        self.assertEqual([name for name, _ in events(self.combat, mark)],
                         ['NotifyModifyBuffAmount', 'NotifyModifyBuffDuration'])

    def test_amount_event_can_be_installed_before_creating_shield(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount', lambda **kw: calls.append(kw))
        buff = self.add()
        self.core.modify_buff_amount(self.hero, 1001512, amount=2, refresh_timer=False)
        self.assertEqual(calls, [dict(event_buff=buff, event_old_amount=1, event_new_amount=2)])

    def test_cap_refresh_runs_neither_local_nor_global_amount_callback(self):
        buff = self.add(3)
        calls = []
        buff.on_amount_change_callback = lambda: calls.append('local')
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount', lambda **_: calls.append('event'))
        self.core.modify_buff_amount(self.hero, 1001512, add_amount=1)
        self.assertEqual(calls, [])
        self.assertEqual(attribute(self.hero, 'shield'), 300)

    def test_local_callback_deletion_returns_before_new_effect_or_notify(self):
        buff = self.add()
        buff.on_amount_change_callback = lambda: self.core.del_buff(self.hero, buff.buff_id, buff.guid)
        mark = len(self.combat.events)
        self.assertIsNone(self.core.modify_buff_amount(self.hero, buff.buff_id, amount=2))
        self.assertTrue(buff.is_released)
        self.assertFalse(self.kit.buffs)
        self.assertEqual(attribute(self.hero, 'shield'), 0)
        self.assertNotIn('NotifyModifyBuffAmount', [name for name, _ in events(self.combat, mark)])

    def test_zero_event_runs_after_residual_shield_removal_before_deletion(self):
        buff = self.add(2)
        calls = []
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount',
            lambda **_: calls.append((buff.amount, attribute(self.hero, 'shield'), buff.is_released)))
        self.core.modify_buff_amount(self.hero, buff.buff_id, amount=0)
        self.assertEqual(calls, [(0, 0, False)])
        self.assertTrue(buff.is_released)
        self.assertIsNone(buff.on_amount_change_callback)

    def test_partial_absorption_publishes_amount_after_effect_cleanup(self):
        buff = self.add(2)
        calls = []
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount',
            lambda event_buff, event_old_amount, event_new_amount:
                calls.append((event_old_amount, event_new_amount,
                              len(event_buff.shield_effects), attribute(self.hero, 'shield'))))
        self.core.shields.absorb(self.combat.heroes[16], self.hero, 3, 120, commit=True)
        self.assertEqual(calls, [(2, 1, 1, 80)])
        self.assertEqual(buff.amount, 1)

    def test_non_notified_break_has_no_source_amount_event(self):
        with patch.dict(kit_core.BUFFS[1001512], notify_client=False):
            self.add(2)
            calls = []
            self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount', lambda **_: calls.append(1))
            self.core.shields.absorb(self.combat.heroes[16], self.hero, 3, 120, commit=True)
            self.assertFalse(calls)

    def test_ordinary_non_notified_amount_change_still_publishes(self):
        with patch.dict(kit_core.BUFFS[1001512], notify_client=False):
            self.add(2)
            calls = []
            self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount', lambda **_: calls.append(1))
            self.core.modify_buff_amount(self.hero, 1001512, amount=1)
            self.assertEqual(calls, [1])

    def test_local_callback_error_retains_source_amount_but_no_new_effect(self):
        buff = self.add()
        def broken():
            raise RuntimeError('amount callback failure')
        buff.on_amount_change_callback = broken
        with self.assertRaisesRegex(RuntimeError, 'amount callback failure'):
            self.core.modify_buff_amount(self.hero, buff.buff_id, amount=2)
        self.assertEqual((buff.amount, len(buff.shield_effects), attribute(self.hero, 'shield')), (2, 1, 100))
        self.assertFalse(buff.amount_callback_active)
        self.core.del_buff(self.hero, buff.buff_id)
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_reentrant_event_replacement_refuses_and_preserves_replacement(self):
        buff = self.add()
        created = []
        def replaced(**_):
            self.core.del_buff(self.hero, buff.buff_id)
            created.append(self.add())
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount', replaced)
        with self.assertRaises(UnsupportedCombat):
            self.core.modify_buff_amount(self.hero, buff.buff_id, amount=2)
        self.assertTrue(buff.is_released)
        self.assertIs(self.kit.buffs[buff.buff_id], created[0])
        self.assertEqual(attribute(self.hero, 'shield'), 100)

    def test_attribute_buffs_remain_refused_with_amount_subscriber(self):
        self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount', lambda **_: None)
        before = self.combat.guids.next_guid, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
        self.assertFalse(self.kit.buffs)

    def test_break_effect_retains_source_scalar_metadata_after_release(self):
        buff = self.add()
        effect = buff.shield_effects[0]
        observed = []
        self.core.subscribe(self.kit, 'ON_SHIELD_BREAK', 'break',
            lambda event_attacker, event_buff, event_effect:
                observed.append((event_effect.guid, event_effect.attr_type,
                                 event_effect.attr_value, event_effect.buff)))
        self.core.shields.absorb(self.combat.heroes[16], self.hero, 3, 100, commit=True)
        self.assertEqual(observed, [(effect.guid, 'val', 0, None)])


if __name__ == '__main__':
    unittest.main()
