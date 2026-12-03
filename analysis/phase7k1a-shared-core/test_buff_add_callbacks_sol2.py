"""Source caster/target add events on currently supported neutral-clock buffs."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.kit_damage import attribute
from server.combat_gateway.combat_damage import UnsupportedCombat
from buff_add_source_sol2 import derive, TARGET


class BuffAddCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.spell = kit_core.Spell(100121, 'spl2', 999, caster_guid=11)
        self.calls = []

    def tearDown(self):
        self.combat.close()

    def listen(self):
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'caster',
                            lambda **args: self.calls.append(('caster', args)))
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'target',
                            lambda **args: self.calls.append(('target', args)))

    def test_source_and_bytecode_records_regenerate(self):
        self.assertEqual(derive(), json.loads(TARGET.read_text()))

    def test_new_shield_publishes_after_effects_timers_and_notify_in_source_order(self):
        def caster(event_spell, event_buff_id, event_target):
            buff = self.kit.buffs[event_buff_id]
            self.calls.append(('caster', event_spell, event_target, buff.expire,
                               bool(buff.shield_effects), attribute(self.hero, 'shield'),
                               [name for name, _ in events(self.combat)]))
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'caster', caster)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'target', lambda **args: self.calls.append(('target', args)))
        with patch.dict(kit_core.BUFFS[1001512], notify_client=True):
            buff = self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        first = self.calls[0]
        self.assertEqual(first[:5], ('caster', self.spell, self.hero, 1000, True))
        self.assertGreater(first[5], 0)
        self.assertIn('NotifyAddBuff', first[6])
        self.assertEqual(self.calls[1], ('target', dict(event_spell=self.spell, event_buff_id=1001512)))
        self.assertIs(self.kit.buffs[1001512], buff)

    def test_no_spell_publishes_only_target_event(self):
        self.listen()
        self.core.add_buff(self.hero, kit_core.GOHOME, None, 1000)
        self.assertEqual(self.calls, [('target', dict(event_spell=None, event_buff_id=kit_core.GOHOME))])

    def test_cross_caster_event_goes_to_source_owner_then_target(self):
        self.core.heroes[16] = kit_core.HeroKit(16, {})
        self.core.subscribe(self.core.heroes[16], 'ON_ADD_BUFF', 'caster', lambda **args: self.calls.append(('caster16', args)))
        self.listen()
        self.spell.caster_guid = 16
        buff = self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.assertEqual(buff.caster, 16)
        self.assertEqual([row[0] for row in self.calls], ['caster16', 'target'])
        self.assertIs(self.calls[0][1]['event_target'], self.hero)

    def test_single_stack_refresh_publishes_target_only_after_duration_refresh(self):
        buff = self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.listen()
        self.combat.tick = 200
        result = self.core.add_buff(self.hero, 100161, self.spell, 1500)
        self.assertIs(result, buff)
        self.assertEqual(buff.expire, 1700)
        self.assertEqual([row[0] for row in self.calls], ['target'])

    def test_amount_add_publishes_amount_event_before_target_only(self):
        with patch.dict(kit_core.BUFFS[kit_core.GOHOME], max_amount=3):
            buff = self.core.add_buff(self.hero, kit_core.GOHOME, self.spell, 1000)
            self.listen()
            self.core.subscribe(self.kit, 'ON_BUFF_AMOUNT_MODYFY', 'amount',
                                lambda **args: self.calls.append(('amount', args)))
            result = self.core.add_buff(self.hero, kit_core.GOHOME, self.spell, 2000)
            self.assertIs(result, buff)
            self.assertEqual(buff.amount, 2)
            self.assertEqual([row[0] for row in self.calls], ['amount', 'target'])

    def test_nonreset_replacement_publishes_new_instance_events(self):
        with patch.dict(kit_core.BUFFS[100161], is_reset_timer=False):
            old = self.core.add_buff(self.hero, 100161, self.spell, 1000)
            self.listen()
            new = self.core.add_buff(self.hero, 100161, self.spell, 2000)
        self.assertTrue(old.is_released)
        self.assertIsNot(old, new)
        self.assertEqual([row[0] for row in self.calls], ['caster', 'target'])

    def test_rejected_lower_group_does_not_publish_post_add_events(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=99), patch.dict(kit_core.BUFFS[100162], group_id=99):
            old = self.core.add_buff(self.hero, 100162, self.spell, 1000)
            self.listen()
            self.assertIsNone(self.core.add_buff(self.hero, 100161, self.spell, 1000))
            self.assertIs(self.kit.buffs[100162], old)
        self.assertFalse(self.calls)

    def test_caster_callback_delete_returns_none_and_skips_target_event(self):
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'delete',
                            lambda event_buff_id, **_: self.core.del_buff(self.hero, event_buff_id))
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'later', lambda **_: self.calls.append('unexpected target'))
        result = self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        self.assertIsNone(result)
        self.assertFalse(self.kit.buffs)
        self.assertFalse(self.core.timers)
        self.assertEqual(attribute(self.hero, 'shield'), 0)
        self.assertFalse(self.calls)

    def test_target_callback_delete_returns_source_released_buff_object(self):
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'delete',
                            lambda event_buff_id, **_: self.core.del_buff(self.hero, event_buff_id))
        result = self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        self.assertTrue(result.is_released)
        self.assertFalse(self.kit.buffs)
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_refresh_target_callback_delete_still_returns_original_object(self):
        buff = self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'delete',
                            lambda event_buff_id, **_: self.core.del_buff(self.hero, event_buff_id))
        result = self.core.add_buff(self.hero, 100161, self.spell, 2000)
        self.assertIs(result, buff)
        self.assertTrue(buff.is_released)

    def test_throwing_caster_callback_logs_continues_and_reaches_target_event(self):
        def broken(**_):
            raise RuntimeError('post-add failure')
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'broken', broken)
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'next', lambda **_: self.calls.append('next caster'))
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'later', lambda **_: self.calls.append('target'))
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
            result = self.core.add_buff(self.hero, 1001512, self.spell, 1000)
        buff = self.kit.buffs[1001512]
        self.assertIs(result, buff)
        self.assertEqual(self.calls, ['next caster', 'target'])
        self.assertFalse(buff.is_released)
        self.assertGreater(attribute(self.hero, 'shield'), 0)
        self.assertEqual(len(self.core.timers), 1)

    def test_throwing_target_callback_logs_continues_and_returns_created_buff(self):
        def broken(**_):
            raise RuntimeError('target event failure')
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'broken', broken)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'next', lambda **_: self.calls.append('next target'))
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
            result = self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.assertIs(result, self.kit.buffs[100161])
        self.assertEqual(self.calls, ['next target'])
        self.assertIn(100161, self.kit.buffs)
        self.assertAlmostEqual(attribute(self.hero, 'damage_reduce'), .8)

    def test_caster_callback_replacement_survives_outer_released_check(self):
        def replace(**_):
            self.core.unsubscribe(self.kit, 'ON_ADD_BUFF', 'replace')
            self.core.del_buff(self.hero, 100161)
            self.core.add_buff(self.hero, 100161, self.spell, 2000)
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'replace', replace)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'target', lambda **args: self.calls.append(args))
        self.assertIsNone(self.core.add_buff(self.hero, 100161, self.spell, 1000))
        self.assertEqual(self.kit.buffs[100161].expire, 2000)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(self.core.timers), 1)

    def test_removed_subscriber_is_skipped_and_new_subscriber_waits_for_next_event(self):
        def change(**_):
            self.core.unsubscribe(self.kit, 'ON_ADDED_BUFF', 'removed')
            self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'new', lambda **_: self.calls.append('new'))
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'change', change)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'removed', lambda **_: self.calls.append('removed'))
        self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.assertFalse(self.calls)
        self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.assertEqual(self.calls, ['new'])

    def test_unsupported_consumer_refuses_instead_of_becoming_callback_success(self):
        def unsupported(**_):
            raise UnsupportedCombat('unapproved geometry consumer')
        self.core.subscribe(self.kit, 'ON_ADD_BUFF', 'unsupported', unsupported)
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'target', lambda **_: self.calls.append('later'))
        with self.assertRaisesRegex(UnsupportedCombat, 'unapproved geometry'):
            self.core.add_buff(self.hero, 100161, self.spell, 1000)
        self.assertFalse(self.calls)
        self.assertIn(100161, self.kit.buffs)


if __name__ == '__main__':
    unittest.main()
