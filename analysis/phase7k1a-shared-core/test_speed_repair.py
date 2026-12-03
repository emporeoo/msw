"""Guarded speed successor: historical fountain adapter, locks and lane ownership."""
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_speed_k1a as original
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.fountain import Fountain

assert hashlib.sha256((HERE / 'test_speed_k1a.py').read_bytes()).hexdigest() == \
    'f39a62d304ca2558dad1b6a9519c0ff02bd10612d5f08d3d66904c609f60b036'


class SpeedSource(original.SpeedSource):
    def test_rounding_finite_large_values_does_not_raise_decimal_context_errors(self):
        self.assertEqual(original.kit_speed.mover_speed(1e100), 1e100)

    def test_fountain_baseline_is_byte_identical(self):
        path = HERE.parents[1] / 'server/combat_gateway/fountain.py'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         '5a6ffad17fb8f50bf11e091c0ace8171642c6436f962baccdd631c0b1e39fdb5')


class SpeedPath(original.SpeedPath):
    def test_kit_fountain_routes_damping_into_one_speed_owner(self):
        lane = self.combat.runtime.lanes[11]
        lane.fountain = Fountain(self.hero.faction, 36)
        start = len(self.combat.events)
        frames = self.core.speed.update_fountain(lane, 200)
        self.assertEqual([name for name, _ in frames], ['NotifyQuanshuiStatus'])
        self.assertEqual(self.movement.speed, 56.6)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        self.assertEqual(self.movement.speed, 62.9)
        self.core.del_buff(self.hero, 1001111)
        self.combat.economy.flush_mods()
        frame = [args for name, args in original.events(self.combat, start)
                 if name == 'NotifyCombineUnitMod'][-1]
        self.assertEqual(frame[0], [[11, [[14, [36000, 56599]]]]])
        self.movement.x, self.movement.z = -400, -400
        for tick in (900, 3900):
            self.core.speed.update_fountain(lane, tick)
        self.assertEqual(self.movement.speed, 48.6)
        self.core.speed.update_fountain(lane, 6900)
        self.assertAlmostEqual(self.speeds()[0], 36.0, places=9)
        self.assertEqual(self.speeds()[1:], (36.0, 36.0))
        self.assertEqual(self.core.speed.fountain, {})

    def snapshot(self):
        return (deepcopy(self.hero.attributes.mods), self.speeds(), len(self.combat.events),
                self.combat.guids.next_guid, list(self.core.timers),
                dict(self.core.heroes[11].buffs), deepcopy(self.core.speed.fountain))

    def test_unknown_fountain_refuses_attribute_and_buff_before_mutation(self):
        self.combat.runtime.lanes[11].fountain = SimpleNamespace()
        before = self.snapshot()
        with self.assertRaises(UnsupportedCombat):
            self.core.attributes.modify(self.hero, 'speed', 'pct', .2, key='test')
        self.assertEqual(self.snapshot(), before)
        with self.assertRaises(UnsupportedCombat):
            self.core.add_buff(self.hero, 1001111, self.spell, 0)
        self.assertEqual(self.snapshot(), before)

    def test_non_neutral_fountain_refuses_before_fountain_clock_or_attribute_changes(self):
        lane = self.combat.runtime.lanes[11]
        lane.fountain = Fountain(self.hero.faction, 36)
        self.hero.time_scaling = .5
        before, fountain = self.snapshot(), deepcopy(lane.fountain)
        with self.assertRaises(UnsupportedCombat):
            self.core.speed.update_fountain(lane, 200)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(lane.fountain, fountain)

    def test_speed_locks_apply_special_modify_then_round_without_double_application(self):
        for value, expected in ((72, 62), (18, 20), (0, 11), (36.125, 36.13)):
            self.core.attributes.modify(self.hero, 'speed', 'lock', value)
            self.assertEqual(self.speeds()[1:], (expected, expected))
            self.assertEqual(self.hero.attributes.effective('speed'),
                             36.125 if value == 36.125 else expected)
            self.core.attributes.modify(self.hero, 'speed', 'val', 2)
            self.assertEqual(self.speeds()[1:], (expected, expected))
            self.core.attributes.modify(self.hero, 'speed', 'lock', value, is_add=False)
            self.core.attributes.modify(self.hero, 'speed', 'val', 2, is_add=False)
            self.assertEqual(self.speeds(), (36, 36, 36))

    def test_late_and_reconnected_lanes_use_current_attribute_speed(self):
        runtime = self.combat.runtime
        runtime.unregister_lane(11)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        runtime.register_lane(self.movement, self.hero.faction, fountain=Fountain(self.hero.faction, 36))
        self.assertEqual(self.speeds(), (48.6, 48.6, 48.6))
        runtime.unregister_lane(11)
        self.core.del_buff(self.hero, 1001111)
        runtime.register_lane(self.movement, self.hero.faction)
        self.assertEqual(self.speeds(), (36, 36, 36))

    def test_lane_refusal_does_not_register_or_change_mover(self):
        runtime = self.combat.runtime
        runtime.unregister_lane(11)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        before = self.snapshot(), dict(runtime.journal_consumers), set(runtime.bound_humans)
        with self.assertRaises(UnsupportedCombat):
            runtime.register_lane(self.movement, self.hero.faction, fountain=SimpleNamespace())
        self.assertNotIn(11, runtime.lanes)
        self.assertEqual((self.snapshot(), runtime.journal_consumers, runtime.bound_humans), before)

    def test_newly_supported_group_speed_replacement_has_positive_coverage(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=9000), \
                patch.dict(kit_core.BUFFS[100162], group_id=9000, attr=[dict(id=1012, value=.2)]):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            new = self.core.add_buff(self.hero, 100162, None, 2000)
            self.assertTrue(old.is_released)
            self.assertIs(self.core.heroes[11].buffs[100162], new)
            self.assertEqual(self.speeds(), (43.199999999999996, 43.2, 43.2))

    def test_runtime_fountain_keeps_buff_speed_and_only_shared_attribute_notifications(self):
        runtime = self.combat.runtime
        runtime.lanes[11].fountain = Fountain(self.hero.faction, 36)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        start = len(runtime.journal)
        with patch.object(self.combat.attacks, 'update_movement', return_value=None):
            for tick, speed in ((200, 62.9), (267, 62.9), (334, 62.62)):
                runtime.total_tick = tick
                runtime._lanes(67)
                self.assertEqual(self.speeds()[1:], (speed, speed))
        self.assertFalse(any(row[2] == 'NotifyCombineUnitMod' for row in runtime.journal[start:]))
        self.combat.economy.flush_mods()
        frame = [args for name, args in original.events(self.combat)
                 if name == 'NotifyCombineUnitMod'][-1]
        self.assertEqual(frame[0], [[11, [[14, [36000, 62618]]]]])


if __name__ == '__main__':
    unittest.main()
