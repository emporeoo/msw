"""Source pre-add callbacks precede lookup and keep lifetime/display duration distinct."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
import preadd_source_sol2 as evidence


class BuffPreAdd(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.core = self.combat.kits
        self.hero = self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def before(self, callback):
        self.core.subscribe(self.kit, 'ON_BEFORE_ADDED_BUFF', 'duration', callback)

    def test_source_functions_reproduce(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_callback_order_arguments_and_positive_duration_sum(self):
        seen = []
        self.core.subscribe(self.kit, 'ON_BEFORE_BUFF', 'before', lambda **kw: seen.append(('before', kw)))
        def adjust(**kw):
            self.assertFalse(self.kit.buffs)
            seen.append(('duration', kw.copy()))
            kw['extra_duration_list'].extend([350, -100])
        self.before(adjust)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'after', lambda **kw: seen.append(('after', kw)))
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual([name for name, _ in seen], ['before', 'duration', 'after'])
        self.assertEqual(seen[0][1], dict(event_spell=None, event_buff_id=100161))
        self.assertEqual((seen[1][1]['left_duration'], seen[1][1]['max_duration']), (1000, 1000))
        self.assertEqual((buff.expire, buff.max_duration), (1250, 1250))
        self.combat.tick = 1249
        self.core.advance(1249)
        self.assertFalse(buff.is_released)
        self.combat.tick = 1250
        self.core.advance(1250)
        self.assertTrue(buff.is_released)

    def test_shortened_lifetime_keeps_initial_display_maximum(self):
        self.before(lambda **kw: kw['extra_duration_list'].append(-300))
        with patch.dict(kit_core.BUFFS[100161], notify_client=True):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual((buff.expire, buff.max_duration), (700, 1000))
        wire = next(args for name, args in events(self.combat) if name == 'NotifyAddBuff')
        self.assertEqual(wire[4:6], [700, 1000])

    def test_same_buff_refresh_uses_adjusted_lifetime_and_original_maximum(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.before(lambda **kw: kw['extra_duration_list'].append(500))
        self.combat.tick = 100
        self.assertIs(self.core.add_buff(self.hero, 100161, None, 1000), buff)
        self.assertEqual((buff.expire, buff.max_duration), (1600, 1000))

    def test_zero_adjusted_creation_has_no_expiry_but_keeps_display_maximum(self):
        self.before(lambda **kw: kw['extra_duration_list'].append(-1000))
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertIsNone(buff.expire)
        self.assertIsNone(buff.timer)
        self.assertEqual(buff.max_duration, 1000)
        self.assertFalse(self.core.timers)
        self.core.del_buff(self.hero, 100161)
        self.assertTrue(buff.is_released)

    def test_zero_adjusted_refresh_retains_existing_expiry(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        old_timer = buff.timer
        self.before(lambda **kw: kw['extra_duration_list'].append(-1000))
        self.combat.tick = 100
        self.assertIs(self.core.add_buff(self.hero, 100161, None, 1000), buff)
        self.assertEqual((buff.expire, buff.timer, buff.max_duration), (1000, old_timer, 1000))

    def test_preadd_subscriber_added_during_publication_waits_for_next_add(self):
        seen = []
        def first(**kw):
            self.before(lambda **args: seen.append('late'))
            seen.append('first')
        self.core.subscribe(self.kit, 'ON_BEFORE_ADDED_BUFF', 'first', first)
        self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual(seen, ['first'])
        self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual(seen, ['first', 'first', 'late'])

    def test_preliminary_callback_runs_before_dead_eligibility_but_duration_does_not(self):
        seen = []
        self.core.subscribe(self.kit, 'ON_BEFORE_BUFF', 'before', lambda **kw: seen.append('before'))
        self.before(lambda **kw: seen.append('duration'))
        self.hero.is_dead = True
        with patch.dict(kit_core.BUFFS[100161], max_duration=1000, force_reserve_on_died=False):
            self.assertIsNone(self.core.add_buff(self.hero, 100161, None, 1000))
        self.assertEqual(seen, ['before'])
        self.assertFalse(self.kit.buffs)

    def test_callback_refusal_propagates_before_buff_allocation(self):
        def refused(**kw):
            raise UnsupportedCombat('unsupported duration consumer')
        self.before(refused)
        before = self.combat.guids.next_guid, list(self.combat.events)
        with self.assertRaisesRegex(UnsupportedCombat, 'duration consumer'):
            self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual((self.combat.guids.next_guid, self.combat.events), before)
        self.assertFalse(self.kit.buffs)

    def test_ordinary_callback_error_logs_and_retains_preceding_duration_change(self):
        def broken(**kw):
            kw['extra_duration_list'].append(50)
            raise RuntimeError('ordinary source callback error')
        self.before(broken)
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual((buff.expire, buff.max_duration), (1050, 1050))

    def test_invalid_adjusted_duration_refuses_without_creating_buff(self):
        for value in (float('nan'), -2000, 'bad'):
            with self.subTest(value=value):
                self.before(lambda **kw: kw['extra_duration_list'].append(value))
                before = self.combat.guids.next_guid, len(self.combat.events)
                with self.assertRaises(UnsupportedCombat):
                    self.core.add_buff(self.hero, 100161, None, 1000)
                self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
                self.assertFalse(self.kit.buffs)

    def test_stacked_duration_adjustments_remain_explicitly_gated(self):
        self.before(lambda **kw: kw['extra_duration_list'].append(50))
        with patch.dict(kit_core.BUFFS[100161], max_amount=3):
            with self.assertRaisesRegex(UnsupportedCombat, 'stacked pre-add'):
                self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertFalse(self.kit.buffs)


if __name__ == '__main__':
    unittest.main()
