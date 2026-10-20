from copy import deepcopy
import json
from pathlib import Path
import sys
import struct
import unittest

import msgpack

PHASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PHASE))
from replay_movement import fixture, replay
from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.tests.test_selection_accept import unpack

PATH = [{'x': -442., 'z': -340.}, {'x': -472., 'z': -340.}, {'x': -472., 'z': -370.}]


class MovementTests(unittest.TestCase):
    def test_all_eleven_native_trajectories_and_own_records_are_exact(self):
        result = replay()
        self.assertEqual(result['exact_cases'], 11, result)
        self.assertEqual(result['own_records'], 34)

    def test_refusals_are_atomic(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        before = (deepcopy(combat.snapshot()), deepcopy(move.__dict__ | {'combat': None}))
        invalid = [None, [], (), [None], [(1, 2)], [{'x': 1}], [{'x': 1, 'z': 2, 'y': 0}]]
        invalid += [[{'x': bad, 'z': -340}] for bad in (True, '1', float('nan'), float('inf'), 1e300)]
        invalid += [[{'x': -10000, 'z': -10000}]]
        for points in invalid:
            self.assertFalse(move.move_path(target.guid, points), points)
            self.assertEqual(combat.snapshot(), before[0])
            self.assertEqual(move.__dict__ | {'combat': None}, before[1])
        for guid in (True, None, 11, 999999):
            self.assertFalse(move.move_path(guid, PATH))
        target.is_dead = True
        self.assertFalse(move.move_path(target.guid, PATH))
        combat.close()

    def test_visibility_entry_has_control_then_aoi_then_fresh_walk(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        self.assertTrue(move.move_path(target.guid, PATH))
        for i in range(4):
            move.step((i + 1) * 1000 // 15 - i * 1000 // 15)
        self.assertTrue(move.grant_visibility(target.guid, 11))
        self.assertEqual(unpack(combat.events[-1][1]), [target.guid, 1, 143])
        rows = dict(move.step(67))[1]
        self.assertEqual(rows[0], [target.guid, 4, int(target.x * 100), int(target.z * 100), 1])
        self.assertEqual(rows[1], [target.guid, 1, int(target.x * 100), int(target.z * 100),
                                 -44200, -34000, -47200, -34000, 2200])
        self.assertEqual(rows[0][-1], 1)
        self.assertEqual(dict(move.step(67)).get(1, []), [])
        self.assertTrue(move.grant_visibility(target.guid, 11))
        self.assertEqual(dict(move.step(66)).get(1, []), [])
        combat.close()

    def test_stopped_entry_has_aoi_then_stop(self):
        combat, target, runtime = fixture()
        self.assertTrue(combat.ai_movement.grant_visibility(target.guid, 11))
        self.assertEqual(dict(combat.ai_movement.step(66))[1], [
            [target.guid, 4, -44200, -36000, 1], [target.guid, 2, -44200, -36000]])
        combat.close()

    def test_no_entitlement_means_no_enemy_or_neutral_output(self):
        combat, target, runtime = fixture()
        combat.ai_movement.move_path(target.guid, PATH)
        self.assertEqual(set(dict(combat.ai_movement.step(66))), {2})
        combat.close()

    def test_runtime_orders_and_scopes_delivery_with_independent_cursors(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        move.grant_visibility(target.guid, 11)
        move.move_path(target.guid, PATH)
        runtime.advance_to(66)
        _, a = runtime.drain(0, 1, 11)
        _, b = runtime.drain(0, 1, 12)
        packets = [f for n, f in a if n == 'NotifyAIMovement']
        self.assertEqual(packets, [f for n, f in b if n == 'NotifyAIMovement'])
        self.assertEqual(len(packets), 1)
        names = [n for n, _ in a]
        self.assertLess(names.index('NotifyCreateUnit'), names.index('NotifyUnitSight'))
        self.assertLess(names.index('NotifyUnitSight'), names.index('NotifyAIMovement'))
        wire = unpack(packets[0])
        self.assertEqual(wire[-1], 6)
        self.assertEqual([r[1] for r in wire[0]], [4, 1])
        packed = msgpack.packb([wire[0], 6], use_bin_type=True)
        self.assertLess(len(packed), 128)
        payload = bytes([10, len(packed)]) + packed
        self.assertEqual(packets[0].encode(), struct.pack('<IH', len(payload) + 2, 8) + payload)
        count = len(runtime.journal)
        runtime.advance_to(66)
        self.assertEqual(len(runtime.journal), count)
        other, _, other_runtime = fixture()
        self.assertEqual(other_runtime.drain(0, 1, 11)[1], [])
        other.close()
        combat.close()

    def test_stop_repeat_and_replacement(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        move.move_path(target.guid, PATH)
        move.step(66)
        self.assertTrue(move.move_path(target.guid, deepcopy(PATH)))
        self.assertEqual(move.step(67), [])
        self.assertTrue(move.stop(target.guid))
        self.assertTrue(move.stop(target.guid))
        rows = dict(move.step(67))[2]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], 2)
        combat.close()

    def test_over_close_and_teardown_clear_or_freeze(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        move.move_path(target.guid, PATH)
        move.step(66)
        before = (target.x, target.z)
        combat.game_over = True
        self.assertFalse(move.move_path(target.guid, PATH))
        self.assertFalse(move.grant_visibility(target.guid, 11))
        self.assertEqual(move.step(67), [])
        self.assertEqual((target.x, target.z), before)
        runtime.close()
        self.assertFalse(move.movers)
        combat.close()
        self.assertFalse(move.stop(target.guid))

    def test_authoritative_state_and_immediate_removal(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        move.move_path(target.guid, PATH)
        runtime.advance_to(66)
        self.assertEqual((target.x, target.z), (combat.mapper_units[target.guid]['x'], combat.mapper_units[target.guid]['z']))
        self.assertNotEqual(target.z, -360)
        move.remove(target.guid)
        self.assertFalse(move.movers)
        self.assertEqual(move.step(67), [])
        combat.close()

    def test_actual_death_path_removes_mover_before_next_tick(self):
        combat, target, runtime = fixture()
        move = combat.ai_movement
        move.move_path(target.guid, PATH)
        move.step(66)
        combat.schedule_damage('death', 66, combat.context(11), target, 1226)
        combat.advance(66)
        self.assertTrue(target.is_dead)
        self.assertNotIn(target.guid, combat.mapper_units)
        self.assertNotIn(target.guid, move.movers)
        self.assertEqual(move.step(67), [])
        combat.close()

    def test_attack_range_uses_moving_authoritative_position(self):
        from server.combat_gateway.combat_damage import UnsupportedCombat
        combat, target, runtime = fixture()
        hero = combat.heroes[11]
        hero.x, hero.z = target.x, target.z - 26.8
        self.assertTrue(combat.attacks.validate(hero, target))
        combat.ai_movement.move_path(target.guid, PATH)
        combat.ai_movement.step(66)
        with self.assertRaisesRegex(UnsupportedCombat, 'out of range'):
            combat.attacks.validate(hero, target)
        combat.close()

    def test_trimmed_shortcut_cannot_cross_a_blocked_cell(self):
        from unittest.mock import patch
        from server.combat_gateway.collision import MapGrid
        cells = bytearray(100)
        cells[44] = 128
        grid = MapGrid(0, 0, 1, 10, 10, bytes(cells))
        origin, a, b = (1.5, 5.5), (7.5, 6.5), (5.5, 4.5)
        self.assertTrue(grid.line_clear(origin, a) and grid.line_clear(a, b))
        self.assertFalse(grid.line_clear(origin, b))
        combat, target, runtime = fixture(*origin)
        move = combat.ai_movement
        before = deepcopy(combat.snapshot())
        with patch.object(move, '_grid', return_value=grid):
            self.assertFalse(move.move_path(target.guid, [dict(x=x, z=z) for x, z in (a, b)]))
        self.assertEqual(combat.snapshot(), before)
        self.assertFalse(move.movers or move.queued)
        combat.close()
