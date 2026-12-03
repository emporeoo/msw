"""A refused coroutine cannot remain runnable or resume its waiting caller."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway.combat_damage import UnsupportedCombat


class RefusalLifecycle(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.manager = self.combat.kits.coroutines

    def test_invalid_unit_bound_yield_removes_failed_task(self):
        # ``[delay, start, end]`` is now the supported source BIND_UNIT yield; a malformed
        # or non-finite variant still refuses terminally.
        for payload in ([float('nan'), None, None], [10, None], [10, 1, None]):
            with self.subTest(payload=payload):
                def action(value=payload):
                    yield value
                with self.assertRaises(UnsupportedCombat):
                    self.manager.call(action)
                self.assertFalse(self.manager.tasks)
                self.assertFalse(self.combat.kits.timers)
                self.assertFalse(self.manager.bindings)

    def test_invalid_delay_removes_failed_task(self):
        def action():
            yield float('nan')
        with self.assertRaises(UnsupportedCombat):
            self.manager.call(action)
        self.assertFalse(self.manager.tasks)

    def test_failed_child_handle_cannot_resume_parent(self):
        seen = []
        def child():
            yield 10
            raise UnsupportedCombat('child refused')
        def parent():
            yield child()
            seen.append('parent continued')
        parent_task = self.manager.call(parent)
        child_task = self.manager.tasks[parent_task.wait_guid]
        self.combat.tick = 10
        with self.assertRaises(UnsupportedCombat):
            self.combat.kits.advance(10)
        self.manager.immediate(child_task)
        self.assertFalse(seen)
        self.assertFalse(parent_task.is_stop)
        self.assertFalse(child_task.is_stop)
        self.assertNotIn(child_task.guid, self.manager.callbacks)
        self.assertNotIn(parent_task.guid, self.manager.callback_parents)
        self.assertFalse(self.manager.tasks)
        self.assertTrue(parent_task.force_stop)
        self.assertTrue(child_task.force_stop)

    def test_yield_refusal_closes_generator_without_continuation(self):
        seen = []
        def action():
            try:
                yield [10, None]  # malformed unit-bound wait refuses terminally
                seen.append('continued')
            finally:
                seen.append('closed')
        with self.assertRaises(UnsupportedCombat):
            self.manager.call(action)
        self.assertEqual(seen, ['closed'])

    def test_refusal_during_stop_propagates_without_parent_completion(self):
        seen = []
        def child():
            try:
                yield 10
            finally:
                raise UnsupportedCombat('cleanup refused')
        def parent():
            yield child()
            seen.append('parent continued')
        task = self.manager.call(parent)
        child_task = self.manager.tasks[task.wait_guid]
        with self.assertRaisesRegex(UnsupportedCombat, 'cleanup refused'):
            self.manager.stop(child_task)
        self.assertFalse(seen)
        self.assertFalse(self.combat.kits.timers)
        self.assertNotIn(child_task.guid, self.manager.tasks)
        self.assertNotIn(child_task.guid, self.manager.callbacks)

    def test_nested_yield_refusal_detaches_entire_waiting_chain(self):
        closed = []
        def child():
            try:
                yield 10
                yield [10, None]  # malformed unit-bound wait refuses at depth
            finally:
                closed.append('child')
        def parent():
            try:
                yield child()
                self.fail('refused child resumed its parent')
            finally:
                closed.append('parent')
        def root():
            try:
                yield parent()
                self.fail('refused descendant resumed its ancestor')
            finally:
                closed.append('root')
        task = self.manager.call(root)
        self.combat.tick = 10
        with self.assertRaises(UnsupportedCombat):
            self.combat.kits.advance(10)
        self.assertEqual(closed, ['child', 'parent', 'root'])
        self.assertFalse(task.is_stop)
        self.assertFalse(self.manager.tasks)
        self.assertFalse(self.manager.callbacks)
        self.assertFalse(self.manager.callback_parents)
        self.assertFalse(self.combat.kits.timers)

    def test_stopping_parent_propagates_child_cleanup_refusal(self):
        def child():
            try:
                yield 10
            finally:
                raise UnsupportedCombat('descendant cleanup refused')
        def parent():
            yield child()
            self.fail('refused cleanup resumed its parent')
        task = self.manager.call(parent)
        with self.assertRaisesRegex(UnsupportedCombat, 'descendant cleanup refused'):
            self.manager.stop(task)
        self.assertFalse(task.is_stop)
        self.assertFalse(self.manager.tasks)
        self.assertFalse(self.manager.callbacks)
        self.assertFalse(self.manager.callback_parents)
        self.assertFalse(self.combat.kits.timers)


if __name__ == '__main__':
    unittest.main()
