"""Neutral source coroutine semantics, lifetime and authentic animation action bridge."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway.kit_core import Spell, E
from server.combat_gateway.combat_damage import UnsupportedCombat
from coroutine_source_sol2 import derive, TARGET


class KitCoroutines(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.service = self.core.coroutines
        self.calls = []

    def tearDown(self):
        self.combat.close()

    def advance(self, now):
        self.combat.tick = now
        self.core.advance(now)

    def test_source_and_bytecode_records_regenerate(self):
        self.assertEqual(derive(), json.loads(TARGET.read_text()))

    def test_regular_return_preserves_result_and_regular_exception_propagates(self):
        self.assertEqual(self.service.call(lambda x, y=0: x + y, 4, y=3), 7)
        def broken():
            raise ValueError('before generator creation')
        with self.assertRaises(ValueError):
            self.service.call(broken)
        self.assertFalse(self.service.tasks)

    def test_numeric_wait_truncates_and_continues_from_actual_resume_tick(self):
        def routine():
            self.calls.append(self.combat.tick)
            yield 10.9
            self.calls.append(self.combat.tick)
            yield 10
            self.calls.append(self.combat.tick)
        task = self.service.call(routine)
        self.advance(9)
        self.assertEqual(self.calls, [0])
        self.advance(15)
        self.assertEqual(self.calls, [0, 15])
        self.advance(24)
        self.assertFalse(task.is_stop)
        self.advance(25)
        self.assertEqual(self.calls, [0, 15, 25])
        self.assertTrue(task.is_stop)
        self.assertFalse(self.service.tasks)

    def test_nonzero_submillisecond_and_negative_delays_use_source_one_ms_minimum(self):
        def routine():
            yield .1
            self.calls.append(1)
            yield -5
            self.calls.append(2)
        task = self.service.call(routine)
        self.advance(1)
        self.assertEqual(self.calls, [1])
        self.advance(2)
        self.assertEqual(self.calls, [1, 2])
        self.assertTrue(task.is_stop)

    def test_zero_wait_logs_and_remains_unfinished_without_timer(self):
        def routine():
            yield 0
            self.calls.append('continued')
        with self.assertLogs('server.combat_gateway.kit_coroutines', level='ERROR'):
            task = self.service.call(routine)
        self.assertIn(task.guid, self.service.tasks)
        self.assertFalse(task.is_stop)
        self.assertFalse(self.service.waiting(task))
        self.advance(5000)
        self.assertFalse(self.calls)

    def test_none_and_unknown_yields_resume_immediately(self):
        def routine():
            yield None
            self.calls.append(1)
            yield 'unknown'
            self.calls.append(2)
        with self.assertLogs('server.combat_gateway.kit_coroutines', level='ERROR'):
            task = self.service.call(routine)
        self.assertEqual(self.calls, [1, 2])
        self.assertTrue(task.is_stop)

    def test_raw_nested_generator_resumes_parent_only_after_child_completion(self):
        def child():
            self.calls.append('child start')
            yield 5
            self.calls.append('child end')
        def parent():
            yield child()
            self.calls.append('parent end')
        task = self.service.call(parent)
        self.assertEqual(self.calls, ['child start'])
        self.advance(5)
        self.assertEqual(self.calls, ['child start', 'child end', 'parent end'])
        self.assertTrue(task.is_stop)
        self.assertFalse(self.service.callbacks)

    def test_existing_handle_and_already_completed_handle_waits(self):
        def child():
            yield 5
        child_task = self.service.call(child)
        def parent():
            yield child_task
            self.calls.append('after pending')
            yield child_task
            self.calls.append('after stopped')
        task = self.service.call(parent)
        self.advance(5)
        self.assertEqual(self.calls, ['after pending', 'after stopped'])
        self.assertTrue(task.is_stop)

    def test_child_error_logs_and_does_not_falsely_resume_waiting_parent(self):
        def child():
            yield 5
            raise ValueError('child failure')
        def parent():
            yield child()
            self.calls.append('not reached')
        task = self.service.call(parent)
        child_task = self.service.tasks[task.wait_guid]
        with self.assertLogs('server.combat_gateway.kit_coroutines', level='ERROR'):
            self.advance(5)
        self.assertFalse(self.calls)
        self.assertNotIn(child_task.guid, self.service.tasks)
        self.assertFalse(child_task.is_stop)
        self.assertIn(task.guid, self.service.tasks)
        self.assertIn(child_task.guid, self.service.callbacks)

    def test_stop_child_resumes_parent_and_runs_child_finally_once(self):
        def child():
            try:
                yield 50
            finally:
                self.calls.append('child finally')
        def parent():
            yield child()
            self.calls.append('parent end')
        parent_task = self.service.call(parent)
        child_task = self.service.tasks[parent_task.wait_guid]
        self.service.stop(child_task)
        self.service.stop(child_task)
        self.assertEqual(self.calls, ['child finally', 'parent end'])
        self.assertTrue(parent_task.is_stop)
        self.advance(50)
        self.assertEqual(len(self.calls), 2)

    def test_stop_parent_cascades_to_child_without_resuming_parent(self):
        def child():
            try:
                yield 50
            finally:
                self.calls.append('child finally')
        def parent():
            try:
                yield child()
                self.calls.append('not reached')
            finally:
                self.calls.append('parent finally')
        task = self.service.call(parent)
        self.service.stop(task)
        self.assertEqual(self.calls, ['child finally', 'parent finally'])
        self.assertFalse(self.service.tasks)
        self.assertFalse(self.core.timers)
        self.assertTrue(task.force_stop)
        self.assertFalse(task.is_stop)

    def test_stop_without_callback_leaves_waiting_parent_and_removes_binding(self):
        def child():
            yield 50
        def parent():
            yield child()
            self.calls.append('not reached')
        task = self.service.call(parent)
        self.service.stop(self.service.tasks[task.wait_guid], run_callback=False)
        self.assertFalse(self.calls)
        self.assertIn(task.guid, self.service.tasks)
        self.assertFalse(self.service.callbacks)

    def test_pause_resume_sends_value_and_cancels_old_deadline(self):
        def routine():
            answer = yield 50
            self.calls.append(answer)
        task = self.service.call(routine)
        self.service.pause(task)
        self.assertFalse(self.service.waiting(task))
        self.advance(50)
        self.assertFalse(self.calls)
        self.service.resume(task, 'answer')
        self.assertEqual(self.calls, ['answer'])
        self.assertTrue(task.is_stop)

    def test_immediate_run_removes_old_timer_before_next_wait(self):
        def routine():
            yield 50
            self.calls.append(1)
            yield 100
            self.calls.append(2)
        task = self.service.call(routine)
        self.advance(5)
        self.service.immediate(task)
        self.advance(50)
        self.assertEqual(self.calls, [1])
        self.advance(105)
        self.assertEqual(self.calls, [1, 2])

    def test_foreign_handle_refuses_and_unit_bound_waits_follow_source_yield(self):
        other, _ = match()
        try:
            def routine():
                yield 10
            foreign = other.kits.coroutines.call(routine)
            with self.assertRaises(UnsupportedCombat):
                self.service.stop(foreign)
        finally:
            other.close()
        # ``unit.YieldTime`` is the source BIND_UNIT yield: scaled delay plus start/end
        # callbacks that register and unregister the timer on the unit.
        hero = self.combat.heroes[11]
        def scaled():
            yield self.service.unit_wait(hero, 10)
            self.calls.append('resumed')
        task = self.service.call(scaled)
        self.assertIsNotNone(task.wait_timer)
        self.assertIs(self.service.bindings[task.guid], task.wait_timer)
        self.advance(10)
        self.assertEqual(self.calls, ['resumed'])
        self.assertTrue(task.is_stop)
        self.assertFalse(self.service.bindings)

    def test_unit_bound_wait_refuses_invalid_delay_callback_and_arity(self):
        for payload, message in (([float('nan'), None, None], 'invalid unit-bound coroutine delay'),
                                 ([10, None], 'invalid unit-bound coroutine wait'),
                                 ([10, 1, None], 'invalid unit-bound coroutine callback')):
            with self.subTest(payload=payload):
                def routine(value=payload):
                    yield value
                with self.assertRaisesRegex(UnsupportedCombat, message):
                    self.service.call(routine)
                self.assertFalse(self.service.tasks)
                self.assertFalse(self.core.timers)

    def test_unit_bound_wait_honours_unit_time_scaling(self):
        hero = self.combat.heroes[11]
        hero.time_scaling = .5
        def routine():
            yield self.service.unit_wait(hero, 20)
            self.calls.append(self.combat.tick)
        self.service.call(routine)
        self.advance(9)
        self.assertFalse(self.calls)
        self.advance(10)
        self.assertEqual(self.calls, [10])

    def test_tuple_time_supported_but_other_yield_modes_fail_closed(self):
        def routine():
            yield E['EYieldType']['TIME'], 5
            self.calls.append(1)
        self.service.call(routine)
        self.advance(5)
        self.assertEqual(self.calls, [1])
        def unsupported():
            yield E['EYieldType']['ASYNC'], 1
        with self.assertRaises(UnsupportedCombat):
            self.service.call(unsupported)

    def test_real_missile_animation_event_bridges_args_and_delayed_action(self):
        hero = self.combat.heroes[11]
        spell = Spell(100111, 'spl1', 900, caster_guid=11)
        def callback(value):
            self.calls.append((value, self.combat.tick))
            yield 20
            self.calls.append(('resumed', self.combat.tick))
        self.core.animations.play(hero, spell, 'magic1')
        self.assertTrue(self.core.animations.register_action(hero, spell, 'magic1', 'missile', callback, ('launch',)))
        self.advance(201)
        self.assertEqual(self.calls, [('launch', 201)])
        self.advance(221)
        self.assertEqual(self.calls, [('launch', 201), ('resumed', 221)])
        self.assertFalse(self.service.tasks)

    def test_animation_action_unregister_and_missing_event_returns(self):
        hero = self.combat.heroes[11]
        spell = Spell(100111, 'spl1', 900, caster_guid=11)
        clock = self.core.animations
        clock.play(hero, spell, 'magic1')
        self.assertFalse(clock.register_action(hero, spell, 'magic1', 'absent', self.calls.append, (1,)))
        self.assertFalse(clock.unregister(hero, spell, 'magic1', 'absent'))
        clock.register_action(hero, spell, 'magic1', 'missile', self.calls.append, (1,))
        self.assertTrue(clock.unregister(hero, spell, 'magic1', 'missile'))
        self.advance(201)
        self.assertFalse(self.calls)
        clock.register_action(hero, spell, 'magic1', 'break', self.calls.append, (2,))
        self.advance(600)
        self.assertEqual(self.calls, [2])

    def test_combat_close_finalizes_tasks_and_releases_callbacks_without_future_work(self):
        def routine():
            try:
                yield 50
                self.calls.append('not reached')
            finally:
                self.calls.append('finally')
        task = self.service.call(routine)
        self.combat.close()
        self.assertEqual(self.calls, ['finally'])
        self.assertIsNone(task.func)
        self.assertFalse(self.service.tasks)
        self.assertFalse(self.core.timers)
        self.assertFalse(self.core.animations.controls)
        self.assertIsNone(self.service.call(lambda: self.calls.append('not called')))
        self.assertEqual(self.calls, ['finally'])


if __name__ == '__main__':
    unittest.main()
