"""``kit_triggers`` unit-trigger model against the static ARM64 chain (STATIC_BINDING_K1B.md).

These pin the replacement's own arithmetic and refusals; they are not native evidence. The
native tier is ``trigger_oracle_k1b.py``.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.combat_gateway import kit_triggers
from server.combat_gateway.kit_triggers import (TriggerMapper, UnsupportedTrigger, building_radius, f32,
                                                unit_radius)


class Radii(unittest.TestCase):
    def test_unit_model_radius_falls_back_only_when_not_positive(self):
        self.assertEqual(unit_radius(5.5, 2.0), 5.5)
        self.assertEqual(unit_radius(0.0, 2.0), 2.0)
        self.assertEqual(unit_radius(-1.0, 3.0), 3.0)

    def test_building_model_radius_falls_back_below_the_native_epsilon(self):
        self.assertEqual(building_radius(15.0, 6.0), 15.0)
        self.assertEqual(building_radius(0.0, 6.0), 6.0)
        self.assertEqual(building_radius(0.0005, 6.0), 6.0)
        self.assertEqual(building_radius(-1.0, 40.0), -1.0)
        self.assertEqual(building_radius(0.001, 6.0), f32(0.001))

    def test_values_are_binary32(self):
        self.assertEqual(f32(0.1), 0.10000000149011612)
        with self.assertRaises(UnsupportedTrigger):
            f32(float('nan'))


class Membership(unittest.TestCase):
    def mapper(self):
        model = TriggerMapper()
        model.add_unit(1, 0.0, 0.0, 5.5, 2.0, 1)
        return model

    def test_boundary_is_strict_and_owner_is_excluded(self):
        model = self.mapper()
        model.add_unit(2, 5.5, 0.0, 5.5, 2.0, 1)
        model.add_unit(3, 5.499, 0.0, 5.5, 2.0, 1)
        model.add_unit_trigger(10, 1, 0)
        self.assertEqual(model.update(0), [(10, [3], [])])

    def test_trigger_radius_adds_to_candidate_radius_not_owner_radius(self):
        model = TriggerMapper()
        model.add_unit(1, 0.0, 0.0, 30.0, 9.0, 1)
        # Reach is 6 + 2.5 = 8.5; the owner's own 30.0 model radius plays no part.
        model.add_unit(2, 8.4, 0.0, 2.5, 1.0, 1)
        model.add_unit(3, 8.6, 0.0, 2.5, 1.0, 1)
        model.add_unit_trigger(10, 1, 6)
        self.assertEqual(model.update(0), [(10, [2], [])])

    def test_float32_rounding_decides_a_diagonal_boundary(self):
        # 3-4-5 at 5.5 does not land exactly on the float32 boundary, so the result follows
        # the native operation order rather than real arithmetic.
        model = self.mapper()
        model.add_unit(2, 3.3, 4.4, 5.5, 2.0, 1)
        model.add_unit_trigger(10, 1, 0)
        dx, dz = f32(f32(3.3) - 0.0), f32(f32(4.4) - 0.0)
        inside = f32(f32(dx * dx) + f32(dz * dz)) < f32(f32(5.5) * f32(5.5))
        self.assertEqual(model.update(0), [(10, [2], [])] if inside else [])

    def test_units_and_buildings_both_count_and_ids_are_ascending(self):
        model = self.mapper()
        model.add_building(50, 10.0, 0.0, 15.0, 6.0, 1)
        model.add_unit(40, 1.0, 0.0, 5.5, 2.0, 2)
        model.add_unit(30, -1.0, 0.0, 5.5, 2.0, 2)
        model.add_unit_trigger(10, 1, 0)
        self.assertEqual(model.update(0), [(10, [30, 40, 50], [])])

    def test_faction_bits_filter_against_the_clamped_owner_faction(self):
        for sub_type, expected in ((kit_triggers.FRIENDLY_BIT, [2]), (kit_triggers.HOSTILE_BIT, [3, 4])):
            with self.subTest(sub_type=sub_type):
                model = TriggerMapper()
                model.add_unit(1, 0.0, 0.0, 5.5, 2.0, 1)
                model.add_unit(2, 1.0, 0.0, 5.5, 2.0, 1)
                model.add_unit(3, 2.0, 0.0, 5.5, 2.0, 2)
                model.add_unit(4, 3.0, 0.0, 5.5, 2.0, 9)
                model.add_unit_trigger(10, 1, 0, sub_type=sub_type)
                self.assertEqual(model.update(0), [(10, expected, [])])

    def test_both_bits_act_as_friendly_and_negative_factions_are_not_clamped(self):
        model = TriggerMapper()
        model.add_unit(1, 0.0, 0.0, 5.5, 2.0, -1)
        model.add_unit(2, 1.0, 0.0, 5.5, 2.0, -1)
        model.add_unit(3, 2.0, 0.0, 5.5, 2.0, 0)
        model.add_unit_trigger(10, 1, 0, sub_type=kit_triggers.FRIENDLY_BIT | kit_triggers.HOSTILE_BIT)
        self.assertEqual(model.update(0), [(10, [2], [])])

    def test_enter_and_leave_diff_and_unchanged_triggers_are_omitted(self):
        model = self.mapper()
        model.add_unit(2, 1.0, 0.0, 5.5, 2.0, 1)
        model.add_unit(3, 40.0, 0.0, 5.5, 2.0, 1)
        model.add_unit(4, 41.0, 0.0, 5.5, 2.0, 1)
        model.add_unit_trigger(20, 3, 0)
        model.add_unit_trigger(10, 1, 0)
        self.assertEqual(model.update(0), [(20, [4], []), (10, [2], [])])
        self.assertEqual(model.update(1), [])
        model.units[2] = kit_triggers.Candidate(2, 30.0, 0.0, 5.5, 1)
        self.assertEqual(model.update(2), [(10, [], [2])])

    def test_missing_owner_empties_the_membership(self):
        model = self.mapper()
        model.add_unit(2, 1.0, 0.0, 5.5, 2.0, 1)
        model.add_unit_trigger(10, 1, 0)
        model.update(0)
        model.units.pop(1)
        self.assertEqual(model.update(1), [(10, [], [2])])


class Refusals(unittest.TestCase):
    def test_unmeasured_arguments_refuse(self):
        model = TriggerMapper()
        for kwargs in (dict(interval=100), dict(sub_type=1), dict(sub_type=3 << 8 | 1)):
            with self.subTest(**kwargs):
                with self.assertRaises(UnsupportedTrigger):
                    model.add_unit_trigger(10, 1, 0, **kwargs)
        for args in ((10, 1, 0.5), (10.0, 1, 0), (10, '1', 0)):
            with self.subTest(args=args):
                with self.assertRaises(UnsupportedTrigger):
                    model.add_unit_trigger(*args)
        for args in ((10, 1, -1), (2 ** 31, 1, 0), (10, -2 ** 31 - 1, 0)):
            with self.subTest(args=args):
                with self.assertRaises(UnsupportedTrigger):
                    model.add_unit_trigger(*args)
        self.assertIs(model.add_unit_trigger(10, 1, 0), True)
        # A duplicate id is a CONFIRMED native refusal (False, nothing created), not UNKNOWN.
        self.assertIs(model.add_unit_trigger(10, 2, 0), False)
        self.assertEqual([t.owner for t in model.triggers], [1])
        with self.assertRaises(UnsupportedTrigger):
            model.update(1.5)

    def test_remove_trigger_preserves_order_and_reports_presence(self):
        model = TriggerMapper()
        for trigger_id in (3, 1, 2):
            model.add_unit_trigger(trigger_id, 1, 0)
        self.assertIs(model.remove_trigger(1), True)
        self.assertIs(model.remove_trigger(1), False)
        self.assertEqual([t.id for t in model.triggers], [3, 2])

    def test_unit_and_building_ids_and_factions_are_int32(self):
        model = TriggerMapper()
        for args in ((2 ** 31, 0.0, 0.0, 5.5, 2.0, 1), (1, 0.0, 0.0, 5.5, 2.0, 1.0), ('1', 0.0, 0.0, 5.5, 2.0, 1)):
            with self.subTest(args=args):
                with self.assertRaises(UnsupportedTrigger):
                    model.add_unit(*args)
                with self.assertRaises(UnsupportedTrigger):
                    model.add_building(*args)

    def test_gather_cap_refuses(self):
        model = TriggerMapper()
        model.add_unit(1, 0.0, 0.0, 5.5, 2.0, 1)
        for guid in range(2, 2 + kit_triggers.GATHER_LIMIT + 1):
            model.add_unit(guid, 0.01 * guid, 0.0, 5.5, 2.0, 1)
        model.add_unit_trigger(10, 1, 0)
        with self.assertRaises(UnsupportedTrigger):
            model.update(0)

    def test_wide_candidate_outside_the_broadphase_span_refuses(self):
        model = TriggerMapper()
        model.add_unit(1, 0.0, 0.0, 5.5, 2.0, 1)
        model.add_building(2, 70.0, 0.0, 80.0, 6.0, 1)
        model.add_unit_trigger(10, 1, 0)
        with self.assertRaises(UnsupportedTrigger):
            model.update(0)
        inside = TriggerMapper()
        inside.add_unit(1, 0.0, 0.0, 5.5, 2.0, 1)
        inside.add_building(2, 60.0, 0.0, 80.0, 6.0, 1)
        inside.add_unit_trigger(10, 1, 0)
        self.assertEqual(inside.update(0), [(10, [2], [])])


if __name__ == '__main__':
    unittest.main()
