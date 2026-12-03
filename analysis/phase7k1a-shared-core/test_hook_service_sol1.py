"""Source registry semantics through the match-owned event dispatcher and recall consumer."""
import json
from pathlib import Path
import sys
from types import MethodType
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k2-roster-shell'))
import extract_hook_service_sol1 as evidence
import test_roster_runtime as roster_fixture
from test_kit_core_v2 import match
from server.combat_gateway.kit_hooks import DATA, EventCallback
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage


class SourceHooks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.kit = self.core.heroes[11]
        self.calls = []
        self.event = 'ON_TAKE_DAMAGE'

    def tearDown(self):
        self.combat.close()

    def sub(self, key, function=None, duration=0, **kwargs):
        function = function or (lambda cb, target, args: self.calls.append((cb.guid, dict(args))))
        return self.core.event_subscribe(11, key, self.event, duration, function, **kwargs)

    def fire(self, **kwargs):
        self.core.publish(11, self.event, **kwargs)

    def test_data_and_callback_fields_match_pinned_source(self):
        self.assertEqual(DATA, evidence.derive())
        self.assertEqual(EventCallback._fields, tuple(DATA['callback_fields']))

    def test_callback_record_unit_and_static_arguments_reach_the_source_handler(self):
        seen = []
        hook = self.sub(123, lambda cb, target, args: seen.append((cb, target, dict(args))), marker=7)
        self.fire(event_real_damage=10)
        self.assertIs(seen[0][0], hook)
        self.assertIs(seen[0][1], self.combat.heroes[11])
        self.assertEqual(seen[0][2], {'event_real_damage': 10, 'marker': 7})

    def test_source_numeric_event_alias_reaches_the_same_named_registry(self):
        self.core.event_subscribe(11, 1, DATA['events'][self.event], 0,
                                  lambda cb, target, args: self.calls.append(cb.guid))
        self.fire()
        self.assertEqual(self.calls, [1])
        self.core.event_unsubscribe(11, DATA['events'][self.event], 1)
        self.assertFalse(self.kit.hooks)

    def test_expiry_is_strictly_after_deadline_and_zero_duration_never_expires(self):
        self.sub('timed', duration=10)
        self.sub('forever')
        self.combat.tick = 10
        self.fire()
        self.assertEqual([key for key, _ in self.calls], ['timed', 'forever'])
        self.calls.clear()
        self.combat.tick = 11
        self.fire()
        self.assertEqual([key for key, _ in self.calls], ['forever'])
        self.assertNotIn('timed', self.kit.hooks[self.event])

    def test_negative_duration_is_lazily_expired_without_invocation(self):
        self.sub('expired', duration=-1)
        self.fire()
        self.assertFalse(self.calls)

    def test_priorities_descend_and_equal_priorities_reverse_registration_order(self):
        self.sub('ordinary')
        self.sub('low', event_priority=-1)
        self.sub('first high', event_priority=5)
        self.sub('last high', event_priority=5)
        self.fire()
        self.assertEqual([key for key, _ in self.calls], ['last high', 'first high', 'low', 'ordinary'])

    def test_swallow_stops_priority_callbacks_but_source_still_runs_ordinary_callbacks(self):
        def swallow(cb, target, args):
            self.calls.append(cb.guid)
            args['is_swallow_list'].append(True)
        self.sub('ordinary', lambda cb, target, args: self.calls.append(cb.guid))
        self.sub('low', event_priority=1)
        self.sub('high', swallow, event_priority=2)
        self.fire()
        self.assertEqual(self.calls, ['high', 'ordinary'])

    def test_last_priority_expiry_defers_ordinary_callbacks_until_next_publication(self):
        self.sub('expired', duration=-1, event_priority=1)
        self.sub('ordinary')
        self.fire()
        self.assertFalse(self.calls)
        self.assertFalse(self.core.events.priorities)
        self.fire()
        self.assertEqual([key for key, _ in self.calls], ['ordinary'])

    def test_unsubscribe_and_replace_are_observed_during_dispatch(self):
        def first(cb, target, args):
            self.core.event_unsubscribe(11, self.event, 'removed')
            self.sub('replaced', lambda cb, target, args: self.calls.append('new'))
        self.sub('first', first)
        self.sub('removed', lambda *args: self.calls.append('removed'))
        self.sub('replaced', lambda *args: self.calls.append('old'))
        self.fire()
        self.assertEqual(self.calls, ['new'])

    def test_new_plain_subscriptions_are_deferred_and_static_arguments_accumulate(self):
        def first(cb, target, args):
            self.sub('new', lambda cb, target, args: self.calls.append(('new', dict(args))))
        self.sub('first', first, marker=7)
        self.sub('last')
        self.fire()
        self.assertEqual(self.calls, [('last', {'marker': 7})])
        self.calls.clear()
        self.fire()
        self.assertEqual([key for key, _ in self.calls], ['last', 'new'])

    def test_duplicate_priority_registration_keeps_source_duplicate_key_behavior(self):
        self.sub('same', lambda *args: self.calls.append('old'), event_priority=1)
        self.sub('same', lambda *args: self.calls.append('new'), event_priority=2)
        self.fire()
        self.assertEqual(self.calls, ['new', 'new'])

    def test_direct_adapter_replacement_detaches_source_priority_metadata(self):
        self.sub('same', event_priority=1)
        self.sub('same', event_priority=2)
        self.core.subscribe(self.kit, self.event, 'same', lambda **args: self.calls.append('direct'))
        self.assertFalse(self.core.events.priorities)
        self.fire()
        self.assertEqual(self.calls, ['direct'])

    def test_ordinary_source_error_logs_and_later_callbacks_run(self):
        def broken(cb, target, args):
            raise RuntimeError('ordinary source error')
        self.sub('bad', broken)
        self.sub('good')
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
            self.fire()
        self.assertEqual([key for key, _ in self.calls], ['good'])

    def test_source_coverage_refusal_propagates_and_legacy_direct_error_policy_is_retained(self):
        def refused(cb, target, args):
            raise UnsupportedCombat('unported source consumer')
        self.sub('bad', refused)
        with self.assertRaisesRegex(UnsupportedCombat, 'unported source consumer'):
            self.fire()
        self.core.event_unsubscribe(11, self.event, 'bad')
        def direct(**args):
            raise RuntimeError('direct callback')
        self.core.subscribe(self.kit, self.event, 'direct', direct)
        with self.assertRaisesRegex(RuntimeError, 'direct callback'):
            self.fire()

    def test_invalid_event_duration_priority_and_callback_refuse_without_registration(self):
        for event, duration, callback, kwargs in (('made_up', 0, lambda *args: None, {}),
                 (self.event, float('nan'), lambda *args: None, {}),
                 (self.event, 0, None, {}),
                 (self.event, 0, lambda *args: None, {'event_priority': float('inf')})):
            with self.subTest(event=event, duration=duration), self.assertRaises(UnsupportedCombat):
                self.core.event_subscribe(11, 1, event, duration, callback, **kwargs)
            self.assertFalse(self.kit.hooks)
            self.assertFalse(self.core.events.priorities)

    def test_bound_unit_release_unsubscribes_foreign_event_and_close_clears_retained_kit(self):
        combat = roster_fixture.combat_for([1001, 1001])
        try:
            combat.enable_kits()
            core = combat.kits
            owner = combat.heroes[12]
            callback = MethodType(lambda self, cb, target, args: None, owner)
            core.event_subscribe(11, 1, self.event, 0, callback)
            self.assertIn(12, core.events.bound)
            core.events.release(12)
            self.assertFalse(core.heroes[11].hooks)
            self.assertFalse(core.events.bound)
            retained = core.heroes[11]
            core.subscribe(retained, 'ON_TAKE_DAMAGE', 'empty', lambda **args: None)
            core.unsubscribe(retained, 'ON_TAKE_DAMAGE', 'empty')
            self.assertEqual(retained.hooks['ON_TAKE_DAMAGE'], {})
            core.event_subscribe(11, 2, self.event, 0, lambda *args: None, event_priority=1)
            core.close()
            self.assertFalse(retained.hooks)
            self.assertFalse(core.events.bound)
            self.assertFalse(core.events.priorities)
        finally:
            combat.close()

    def test_real_recall_uses_source_records_and_removing_its_handler_refuses_before_damage(self):
        self.core.command(11, 'common10000', None)
        spell = self.kit.cur_spell
        record = self.kit.hooks[self.event][spell.guid]
        self.assertIsInstance(record, EventCallback)
        self.core.event_unsubscribe(11, self.event, spell.guid)
        hero, attacker = self.combat.heroes[11], self.combat.heroes[16]
        before = hero.health, len(self.combat.events)
        with self.assertRaisesRegex(UnsupportedCombat, 'recall channel handler was replaced or removed'):
            KitDamage(self.core).deal_damage(dict(type=3, base=10), attacker, Spell(100121, 'spl2', 999), [hero])
        self.assertEqual((hero.health, len(self.combat.events)), before)
        self.assertTrue(self.kit.in_channel)


if __name__ == '__main__':
    unittest.main()
