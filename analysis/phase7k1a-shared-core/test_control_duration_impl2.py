"""Pinned source duration arithmetic through actual silence ownership and timers."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_control_effects_impl2 import ControlEffects, SILENCE, RESERVED_SILENCE
from test_kit_core_v2 import events
import control_reduce_source_impl2 as evidence


class ControlDuration(unittest.TestCase):
    setUp = ControlEffects.setUp
    tearDown = ControlEffects.tearDown
    add = ControlEffects.add
    sub = ControlEffects.sub
    def test_source_data_regenerates(self):
        self.assertEqual(json.loads(evidence.TARGET.read_text()), evidence.derive())

    def ratio(self, value, trigger=True):
        self.core.attributes.modify(self.hero, 'control_reduce', 'lock', value, trigger=trigger)

    def test_hostile_initial_duration_scales_and_timer_truncates(self):
        self.ratio(.3333)
        buff = self.add()
        self.assertAlmostEqual(buff.max_duration, 333.3)
        self.assertEqual(buff.expire, 333)
        self.combat.tick = 333
        self.core.advance(333)
        self.assertTrue(buff.is_released)

    def test_friendly_spell_skips_initial_reduction(self):
        self.ratio(.5)
        self.spell.caster_guid = self.hero.guid
        self.assertEqual(self.add().max_duration, 1000)

    def test_no_spell_scales_initial_duration(self):
        self.ratio(.5)
        buff = self.core.add_buff(self.hero, SILENCE, None, 0)
        self.assertEqual((buff.max_duration, buff.expire), (500, 500))

    def test_zero_ratio_keeps_positive_duration_at_minimum_one(self):
        self.ratio(0)
        self.assertEqual(self.add().expire, 1)

    def test_permanent_zero_duration_stays_permanent(self):
        self.ratio(.5)
        buff = self.add(RESERVED_SILENCE)
        self.assertEqual(buff.max_duration, 0)
        self.assertIsNone(buff.expire)

    def test_neutral_ratio_preserves_fractional_metadata_below_one(self):
        buff = self.add(duration=.4)
        self.assertEqual((buff.max_duration, buff.expire), (.4, 1))

    def test_explicit_ignore_keeps_initial_and_later_duration(self):
        buff = self.core.add_buff(self.hero, SILENCE, self.spell, 0, ignore_control_reduce=True)
        self.ratio(.5)
        self.assertEqual((buff.expire, buff.max_duration), (1000, 1000))

    def test_retime_scales_remaining_but_restores_origin_maximum(self):
        buff = self.add()
        old_timer = buff.timer
        self.combat.tick = 200
        self.ratio(.5)
        self.assertEqual((buff.expire, buff.max_duration, buff.max_duration_origin), (600, 1000, 1000))
        self.assertNotEqual(buff.timer, old_timer)
        self.combat.tick = 600
        self.core.advance(600)
        self.assertTrue(buff.is_released)

    def test_friendly_spell_is_still_retimed_after_creation(self):
        self.spell.caster_guid = self.hero.guid
        buff = self.add()
        self.ratio(.5)
        self.assertEqual(buff.expire, 500)

    def test_old_zero_skips_retime(self):
        self.ratio(0, trigger=False)
        buff = self.add()
        self.core.attributes.modify(self.hero, 'control_reduce', 'lock', 0, is_add=False)
        self.assertEqual(buff.expire, 1)

    def test_zero_new_ratio_deletes_effect_and_timer(self):
        buff = self.add()
        self.ratio(0)
        self.assertTrue(buff.is_released)
        self.assertFalse(self.kit.effects)
        self.assertIsNone(buff.timer)

    def test_retime_callback_and_wire_report_actual_remaining_and_origin(self):
        seen = []
        self.sub('ON_MODIFY_EFFECT_DURATION', lambda cb, unit, args: seen.append(dict(args)))
        self.add()
        self.combat.tick = 200
        self.ratio(.5)
        self.assertEqual(seen, [dict(left_duration=400, event_effect_name='silence', event_effect_val=None)])
        rows = [args for name, args in events(self.combat) if name == 'NotifyModifyEffectDuration']
        self.assertEqual(rows[-1][1:], ['silence', 400, 1000, True, 668])


del ControlEffects

if __name__ == '__main__':
    unittest.main()
