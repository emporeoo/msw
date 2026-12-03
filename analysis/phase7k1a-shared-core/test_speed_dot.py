"""Guarded DOT successor plus source slow-count and human mover integration."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_dot_callbacks_c3 as original
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.match_runtime import MatchRuntime
import speed_dot_source as evidence

assert hashlib.sha256((HERE / 'test_dot_callbacks_c3.py').read_bytes()).hexdigest() == \
    'b36c25f755090630494c2e478e8780e674d06f82c503bcb0dd3b7f3c85e66a5d'


class DotCallbacks(original.DotCallbacks):
    def test_source_rows_regenerate_and_speed_rows_stay_unloaded(self):
        old, new = original.evidence.derive(), evidence.derive()
        self.assertEqual(new, json.loads(evidence.TARGET.read_text()))
        self.assertEqual(json.loads(evidence.PRODUCTION.read_text()), dict(buffs=new['buffs']))
        self.assertEqual(set(new['buffs']), set(old['blocked']))
        self.assertTrue(all(kit_core.BUFFS[int(key)] == row for key, row in new['buffs'].items()))
        self.assertTrue(all(kit_core.BUFFS[int(key)] == row for key, row in old['buffs'].items()))


class SpeedDot(unittest.TestCase):
    setUp = original.DotCallbacks.setUp
    sub = original.DotCallbacks.sub
    advance = original.DotCallbacks.advance

    def lane(self):
        runtime = MatchRuntime(self.combat, 0)
        self.combat.runtime = runtime
        movement = SimpleNamespace(unit_guid=12, actor_guid=2, speed=36.,
                                   mapper=SimpleNamespace(speed=36.), x=0., z=10., direction=None)
        runtime.register_lane(movement, self.victim.faction)
        return movement

    def add(self, buff_id=1010041101):
        return self.core.add_buff(self.victim, buff_id, self.spell, 0)

    def neutral_damage(self):
        self.core.attributes.modify(self.attacker, 'atk_damage', 'lock', 100)
        self.core.attributes.modify(self.victim, 'phy_armor', 'lock', 0)

    def test_both_source_rows_tick_five_times_and_restore_speed_on_expiry(self):
        self.neutral_damage()
        movement = self.lane()
        for buff_id, damage in ((1010041101, 20), (1010041201, 30)):
            with self.subTest(buff_id=buff_id):
                offset, before = self.combat.tick, self.victim.health
                buff = self.add(buff_id)
                self.assertEqual(self.victim.buff_reduce_speed_count, 1)
                self.assertEqual((movement.speed, movement.mapper.speed), (23.4, 23.4))
                for tick in (300, 600, 900, 1200):
                    self.advance(offset + tick)
                self.assertEqual(before - self.victim.health, 5 * damage)
                self.advance(offset + 1500)
                self.assertTrue(buff.is_released)
                self.assertEqual(before - self.victim.health, 5 * damage)
                self.assertEqual(self.victim.buff_reduce_speed_count, 0)
                self.assertEqual((movement.speed, movement.mapper.speed), (36., 36.))

    def test_replacement_preserves_one_slow_and_restarts_only_new_tick_phase(self):
        self.neutral_damage()
        movement = self.lane()
        old = self.add()
        self.advance(300)
        self.advance(500)
        new = self.add(1010041201)
        self.assertTrue(old.is_released)
        self.assertEqual(self.victim.buff_reduce_speed_count, 1)
        self.assertEqual(movement.speed, 23.4)
        before = self.victim.health
        self.advance(600)
        self.assertEqual(self.victim.health, before)
        self.advance(800)
        self.assertEqual(before - self.victim.health, 30)
        self.core.del_buff(self.victim, new.buff_id)
        self.assertEqual(self.victim.buff_reduce_speed_count, 0)

    def test_refresh_does_not_duplicate_slow_count_or_immediate_damage(self):
        buff = self.add()
        self.advance(200)
        before = self.victim.health
        self.assertIs(self.add(), buff)
        self.assertEqual((self.victim.health, self.victim.buff_reduce_speed_count), (before, 1))
        self.advance(300)
        self.assertLess(self.victim.health, before)

    def test_debuff_veto_has_no_slow_or_damage_side_effect(self):
        self.sub(12, 'ON_BEFORE_DEBUFF', lambda args: args['event_proxy_list'].append(False))
        before = self.victim.health, deepcopy(self.victim.attributes.mods), self.combat.guids.next_guid
        self.assertIsNone(self.add())
        self.assertEqual((self.victim.health, self.victim.attributes.mods, self.combat.guids.next_guid), before)
        self.assertEqual(self.victim.buff_reduce_speed_count, 0)

    def test_unknown_fountain_and_clock_refuse_before_counter_health_or_buff_mutation(self):
        self.lane()
        lane = self.combat.runtime.lanes[12]
        for fountain, rate in ((SimpleNamespace(), 1), (None, .5)):
            lane.fountain, self.victim.time_rate = fountain, rate
            before = (self.victim.health, deepcopy(self.victim.attributes.mods), self.combat.guids.next_guid,
                      len(self.combat.events), list(self.core.timers))
            with self.assertRaises(UnsupportedCombat):
                self.add()
            self.assertEqual((self.victim.health, self.victim.attributes.mods, self.combat.guids.next_guid,
                              len(self.combat.events), self.core.timers), before)
            self.assertEqual(self.victim.buff_reduce_speed_count, 0)
            self.assertFalse(self.core.heroes[12].buffs)

    def test_immediate_death_cleanup_removes_slow_and_restores_mover(self):
        movement = self.lane()
        self.victim.health = 1
        buff = self.add()
        self.combat._drain_deaths()
        self.assertTrue(self.victim.is_dead)
        self.assertTrue(buff.is_released)
        self.assertEqual(self.victim.buff_reduce_speed_count, 0)
        self.assertEqual(movement.speed, 36)

    def test_source_counter_tracks_all_slow_amounts_even_when_mutex_masks_weaker_buff(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=9001, attr=[dict(id=1012, value=-.2)], max_amount=3), \
                patch.dict(kit_core.BUFFS[100162], group_id=9002, attr=[dict(id=1012, value=-.35)]):
            weak = self.core.add_buff(self.victim, 100161, None, 1000, amount=2)
            strong = self.core.add_buff(self.victim, 100162, None, 1000)
            self.assertEqual(self.victim.buff_reduce_speed_count, 3)
            self.core.modify_buff_amount(self.victim, weak.buff_id, add_amount=-1)
            self.assertEqual(self.victim.buff_reduce_speed_count, 2)
            self.assertAlmostEqual(self.victim.attributes.effective('speed'), 23.4)
            self.core.del_buff(self.victim, weak.buff_id)
            self.assertEqual(self.victim.buff_reduce_speed_count, 1)
            self.assertAlmostEqual(self.victim.attributes.effective('speed'), 23.4)
            self.core.modify_buff_amount(self.victim, strong.buff_id, add_amount=-1)
            self.assertEqual(self.victim.buff_reduce_speed_count, 0)
            self.assertAlmostEqual(self.victim.attributes.effective('speed'), 36)


if __name__ == '__main__':
    unittest.main()
