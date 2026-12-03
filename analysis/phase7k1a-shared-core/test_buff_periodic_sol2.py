"""The actual level-up buff expires before its first periodic zero-cure tick."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
import periodic_source_sol2 as evidence


class BuffPeriodic(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.spell = kit_core.Spell(10013, 'common10013', 900, caster_guid=11)

    def advance(self, now):
        self.combat.tick = now
        self.core.advance(now)

    def extend(self, extra):
        self.core.subscribe(self.kit, 'ON_BEFORE_ADDED_BUFF', 'duration',
                            lambda **kw: kw['extra_duration_list'].append(extra))

    def test_source_data_reproduces_without_recovered_execution(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertEqual({key: value[key] for key in ('buffs', 'callbacks')},
                         json.loads(evidence.PRODUCTION.read_text()))

    def test_source_expiry_precedes_first_tick_and_never_heals(self):
        self.hero.health -= 100
        before = self.hero.health
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        calls = []
        buff.on_tick_callback = lambda: calls.append(self.combat.tick)
        self.advance(999)
        self.assertFalse(buff.is_released)
        self.advance(1000)
        self.assertTrue(buff.is_released)
        self.assertTrue(self.core.coroutines.tasks)
        self.advance(5000)
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)
        self.assertEqual(self.hero.health, before)
        self.assertFalse(calls)
        self.assertNotIn('NotifyUnitCure', [name for name, _ in events(self.combat)])

    def test_extended_lifetime_runs_repeated_zero_cure_and_local_callback(self):
        self.extend(11000)
        self.hero.health -= 100
        before = self.hero.health
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        calls = []
        buff.on_tick_callback = lambda value: calls.append((value, self.combat.tick))
        buff.on_tick_callbackargs = ('tick',)
        self.advance(4999)
        self.assertFalse(calls)
        self.advance(5000)
        self.advance(10000)
        self.assertEqual(calls, [('tick', 5000), ('tick', 10000)])
        self.assertEqual(self.hero.health, before)
        self.advance(12000)
        self.assertTrue(buff.is_released)
        self.advance(15000)
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_refresh_does_not_restart_periodic_clock_or_duplicate_generator(self):
        self.extend(6000)
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        calls = []
        buff.on_tick_callback = lambda: calls.append(self.combat.tick)
        self.advance(900)
        self.assertIs(self.core.add_buff(self.hero, 100130, self.spell, 0), buff)
        self.assertEqual(len(self.core.coroutines.tasks), 1)
        self.advance(5000)
        self.assertEqual(calls, [5000])
        self.assertEqual(buff.expire, 7900)

    def test_delete_during_tick_prevents_later_effects_and_retains_source_final_wait(self):
        self.extend(11000)
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        calls = []
        def deleted():
            calls.append(self.combat.tick)
            self.core.del_buff(self.hero, 100130)
        buff.on_tick_callback = deleted
        self.advance(5000)
        self.assertTrue(buff.is_released)
        self.assertTrue(self.core.coroutines.tasks)
        self.advance(10000)
        self.assertEqual(calls, [5000])
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_death_release_is_observed_at_next_periodic_wakeup(self):
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        self.hero.is_dead = True
        self.core.died(11)
        self.assertTrue(buff.is_released)
        self.advance(5000)
        self.assertFalse(self.core.coroutines.tasks)

    def test_periodic_callback_refusal_propagates_without_future_ticks(self):
        self.extend(11000)
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        def refused():
            raise UnsupportedCombat('periodic consumer refused')
        buff.on_tick_callback = refused
        with self.assertRaisesRegex(UnsupportedCombat, 'periodic consumer refused'):
            self.advance(5000)
        self.assertFalse(self.core.coroutines.tasks)
        self.assertEqual(len(self.core.timers), 1)
        self.advance(12000)
        self.assertTrue(buff.is_released)
        self.assertFalse(self.core.timers)

    def test_ordinary_periodic_callback_error_keeps_source_unfinished_state(self):
        self.extend(11000)
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        task = next(iter(self.core.coroutines.tasks.values()))
        def broken():
            raise RuntimeError('ordinary callback failure')
        buff.on_tick_callback = broken
        with self.assertLogs('server.combat_gateway.kit_coroutines', level='ERROR'):
            self.advance(5000)
        self.assertFalse(task.is_stop)
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(buff.is_released)
        self.advance(12000)
        self.assertTrue(buff.is_released)

    def test_delayed_frame_schedules_next_wait_from_actual_resume_tick(self):
        self.extend(15000)
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        seen = []
        buff.on_tick_callback = lambda: seen.append(self.combat.tick)
        self.advance(5500)
        self.advance(10000)
        self.assertEqual(seen, [5500])
        self.advance(10500)
        self.assertEqual(seen, [5500, 10500])

    def test_unrepresented_callback_configuration_refuses_before_buff_creation(self):
        before = self.combat.guids.next_guid, len(self.combat.events)
        with patch.dict(kit_core.BUFFS[100130], callback=dict(code='cb_buff_tick_no_first', cd=1000)):
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100130, self.spell, 0)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
        self.assertFalse(self.kit.buffs)
        self.assertFalse(self.core.coroutines.tasks)

    def test_close_cancels_expiry_and_suspended_periodic_generator(self):
        self.core.add_buff(self.hero, 100130, self.spell, 0)
        self.combat.close()
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_falsy_callback_arguments_take_source_no_arguments_branch(self):
        self.extend(30000)
        buff = self.core.add_buff(self.hero, 100130, self.spell, 0)
        calls = []
        buff.on_tick_callback = lambda: calls.append(self.combat.tick)
        for index, arguments in enumerate((None, [], (), False, 0), 1):
            buff.on_tick_callbackargs = arguments
            self.advance(index * 5000)
            self.assertEqual(calls[-1], index * 5000)
            self.assertEqual(len(calls), index)
        buff.on_tick_callback = False
        self.advance(30000)
        self.assertEqual(len(calls), 5)
        self.assertTrue(self.core.coroutines.tasks)


if __name__ == '__main__':
    unittest.main()
