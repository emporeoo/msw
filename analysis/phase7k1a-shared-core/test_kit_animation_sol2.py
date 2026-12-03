"""Source animation clocks as a dependency for authentic skill lifecycle dispatch."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway.kit_core import Spell, DATA
from server.combat_gateway.combat_damage import UnsupportedCombat
from animation_source_sol2 import derive, TARGET


class KitAnimation(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.clock = self.core.animations
        self.spell = Spell(100111, 'spl1', 900, caster_guid=11)

    def tearDown(self):
        self.combat.close()

    def advance(self, now):
        self.combat.tick = now
        self.clock.advance(now)

    def test_source_record_regenerates(self):
        self.assertEqual(derive(), json.loads(TARGET.read_text()))

    def test_actual_missile_event_fires_once_crossing_201ms_and_stops_at_1000(self):
        calls = []
        self.assertTrue(self.clock.play(self.hero, self.spell, 'magic1'))
        self.assertTrue(self.clock.register(self.hero, self.spell, 'magic1', 'missile',
                                           lambda par, args: calls.append((par, args)), ('missile',)))
        self.advance(200)
        self.assertFalse(calls)
        self.advance(201)
        self.advance(501)
        self.assertEqual(calls, [('', ('missile',))])
        self.advance(1000)
        self.assertIsNone(self.clock.passed(self.hero, self.spell, 'magic1'))
        self.assertFalse(self.clock.active)

    def test_repeated_hit_events_sort_by_time_and_reregistration_replaces_callback(self):
        calls = []
        self.clock.play(self.hero, self.spell, 'magic2')
        self.clock.register(self.hero, self.spell, 'magic2', 'hit', lambda *_: calls.append('old'))
        self.clock.register(self.hero, self.spell, 'magic2', 'hit', lambda *_: calls.append(self.clock.passed(self.hero, self.spell, 'magic2')))
        self.advance(266)
        self.advance(645)
        self.assertEqual(calls, [266, 645])

    def test_zero_time_event_does_not_fire_from_initial_zero(self):
        calls = []
        self.clock.play(self.hero, self.spell, 'magic1')
        self.clock.register(self.hero, self.spell, 'magic1', 'start', lambda *_: calls.append(1))
        self.advance(1)
        self.assertFalse(calls)

    def test_event_exceptions_log_and_later_events_continue(self):
        calls = []
        self.clock.play(self.hero, self.spell, 'magic1')
        def broken(*_):
            raise RuntimeError('animation callback failure')
        self.clock.register(self.hero, self.spell, 'magic1', 'missile', broken)
        self.clock.register(self.hero, self.spell, 'magic1', 'break', lambda *_: calls.append('break'))
        with self.assertLogs('server.combat_gateway.kit_animation', level='ERROR'):
            self.advance(600)
        self.assertEqual(calls, ['break'])

    def test_source_integer_step_and_zero_rate_force_one_ms(self):
        self.clock.play(self.hero, self.spell, 'magic1', rate=.001)
        self.advance(66)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 1)
        self.clock.set_rate(self.hero, self.spell, 0)
        self.advance(132)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 2)

    def test_nonzero_play_time_uses_movement_clock_delta(self):
        self.combat.tick = 1000
        self.clock.play(self.hero, self.spell, 'magic1', rate=2)
        self.advance(1066)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 132)

    def test_range_rate_crossing_retains_source_end_arithmetic(self):
        self.clock.play(self.hero, self.spell, 'magic1')
        self.clock.set_rate(self.hero, self.spell, 2, 100, 200)
        self.advance(150)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 200)
        self.advance(200)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 300)
        self.advance(250)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 350)

    def test_scale_and_stop_callback_distinguish_natural_and_early_stop(self):
        calls = []
        self.clock.play(self.hero, self.spell, 'magic1', callback=calls.append)
        self.clock.set_scale(self.hero, self.spell, 2)
        self.advance(100)
        self.clock.stop(self.hero, self.spell, 'magic1')
        self.assertEqual(calls, [200])
        self.clock.play(self.hero, self.spell, 'magic1', callback=calls.append)
        self.advance(600)
        self.assertEqual(calls, [200, 0])

    def test_play_reentry_clears_old_events_and_new_animation_survives(self):
        calls = []
        self.clock.play(self.hero, self.spell, 'magic1')
        def replaced(*_):
            calls.append('missile')
            self.clock.play(self.hero, self.spell, 'magic2')
        self.clock.register(self.hero, self.spell, 'magic1', 'missile', replaced)
        self.clock.register(self.hero, self.spell, 'magic1', 'break', lambda *_: calls.append('stale'))
        self.advance(600)
        self.assertEqual(calls, ['missile'])
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic2'), 0)

    def test_main_then_parallel_and_parallel_created_in_main_callback_updates_same_frame(self):
        other = Spell(100121, 'spl2', 901, caster_guid=11, parallel_type=1)
        calls = []
        self.clock.play(self.hero, self.spell, 'magic1')
        def main(*_):
            calls.append('main')
            self.clock.play(self.hero, other, 'magic2')
            self.clock.register(self.hero, other, 'magic2', 'hit', lambda *_: calls.append('parallel'))
        self.clock.register(self.hero, self.spell, 'magic1', 'missile', main)
        self.advance(600)
        self.assertEqual(calls, ['main'])
        self.assertEqual(self.clock.passed(self.hero, other, 'magic2'), 1)
        self.advance(900)
        self.assertEqual(calls, ['main', 'parallel'])

    def test_fast_mode_and_missing_anim_event_return_false_without_new_playback(self):
        fast = Spell(100111, 'spl1', 902, parallel_type=2)
        self.assertFalse(self.clock.play(self.hero, fast, 'magic1'))
        self.assertFalse(self.clock.register(self.hero, self.spell, 'magic1', 'missing', lambda *_: None))
        self.assertFalse(self.clock.active)
        self.assertFalse(self.clock.pending)

    def test_dead_units_do_not_run_events_and_close_does_not_execute_stop_callback(self):
        calls = []
        self.clock.play(self.hero, self.spell, 'magic1', callback=calls.append)
        self.clock.register(self.hero, self.spell, 'magic1', 'missile', lambda *_: calls.append(1))
        self.hero.is_dead = True
        self.advance(600)
        self.assertFalse(calls)
        self.clock.close()
        self.assertFalse(calls)

    def test_recall_cast_binds_clock_and_source_play_hook_then_interruption_clears_it(self):
        calls = []
        self.core.subscribe(self.core.heroes[11], 'ON_PLAY_SPELL_ANIM', 'play',
                            lambda event_spell_slot, spell_guid: calls.append((event_spell_slot, spell_guid)))
        self.core.command(11, 'common10000', None)
        spell = self.core.heroes[11].cur_spell
        self.assertEqual(calls, [('common10000', spell.guid)])
        self.assertEqual(spell.spell_anim_name, 'return')
        self.combat.tick = 100
        self.core.advance(100)
        self.assertEqual(self.clock.passed(self.hero, spell, 'return'), 100)
        self.core.move_input(11)
        self.assertIsNone(self.clock.passed(self.hero, spell, 'return'))

    def test_invalid_active_clock_and_owner_refuse_without_event_mutation(self):
        self.clock.play(self.hero, self.spell, 'magic1')
        self.advance(100)
        with self.assertRaises(UnsupportedCombat):
            self.clock.advance(99)
        self.assertEqual(self.clock.passed(self.hero, self.spell, 'magic1'), 100)
        foreign = Spell(100111, 'spl1', 903, caster_guid=16)
        with self.assertRaises(UnsupportedCombat):
            self.clock.play(self.hero, foreign, 'magic1')


if __name__ == '__main__':
    unittest.main()
