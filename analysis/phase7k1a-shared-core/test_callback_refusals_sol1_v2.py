"""Coverage refusals must reach the caller through animation and coroutine actions."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.combat_damage import UnsupportedCombat


class CallbackRefusals(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.calls = []

    def tearDown(self):
        self.combat.close()

    def advance(self, now):
        self.combat.tick = now
        self.core.advance(now)

    def animate(self, callback):
        hero = self.combat.heroes[11]
        spell = Spell(100111, 'spl1', 900, caster_guid=11)
        self.core.animations.play(hero, spell, 'magic1')
        self.core.animations.register_action(hero, spell, 'magic1', 'missile', callback)
        self.core.animations.register_action(hero, spell, 'magic1', 'break',
                                              lambda: self.calls.append('later'))

    @staticmethod
    def refuse():
        raise UnsupportedCombat('unapproved action consumer')

    def test_regular_animation_action_refusal_propagates_and_stops_later_events(self):
        self.animate(self.refuse)
        with self.assertRaisesRegex(UnsupportedCombat, 'unapproved'):
            self.advance(600)
        self.assertFalse(self.calls)

    def test_malformed_unit_bound_yield_propagates_through_animation_bridge(self):
        def action():
            yield [10, None]  # arity refusal; the well-formed BIND_UNIT wait is supported
        self.animate(action)
        with self.assertRaisesRegex(UnsupportedCombat, 'unit-bound'):
            self.advance(600)
        self.assertFalse(self.calls)

    def test_generator_body_refusal_propagates_without_successful_completion(self):
        def action():
            self.refuse()
            yield 10
        with self.assertRaisesRegex(UnsupportedCombat, 'unapproved'):
            self.core.coroutines.call(action)
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_delayed_child_refusal_keeps_parent_unfinished_and_cancels_timer(self):
        def child():
            yield 10
            self.refuse()
        def parent():
            yield child()
            self.calls.append('parent completed')
        task = self.core.coroutines.call(parent)
        child_task = self.core.coroutines.tasks[task.wait_guid]
        with self.assertRaisesRegex(UnsupportedCombat, 'unapproved'):
            self.advance(10)
        self.assertFalse(self.calls)
        self.assertFalse(task.is_stop)
        self.assertFalse(child_task.is_stop)
        self.assertNotIn(child_task.guid, self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_generator_refusal_propagates_through_animation_bridge(self):
        def action():
            self.refuse()
            yield 10
        self.animate(action)
        with self.assertRaisesRegex(UnsupportedCombat, 'unapproved'):
            self.advance(600)
        self.assertFalse(self.calls)


if __name__ == '__main__':
    unittest.main()
