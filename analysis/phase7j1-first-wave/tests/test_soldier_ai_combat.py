"""Independent soldier node, timing, loop-wire and core-missile contracts."""
from types import SimpleNamespace as NS
import unittest

import msgpack

from server.combat_gateway.soldier_ai import SoldierAI, priority
from server.combat_gateway.soldier_combat import SoldierCombat, damage_amount, timing
from server.dev_gateway.protocol import decode


def unit(guid=100, faction=1, x=0, z=0, subtype=42, unit_type=4):
    return NS(guid=guid, faction=faction, x=x, z=z, sub_type=subtype, unit_type=unit_type,
        unit_id=4039 if subtype == 42 else 4040, health=1226, max_health=1226,
        is_dead=False, layer=0, in_different_space=False, model_radius=2.5,
        attack_speed=1.25 if subtype == 42 else .667, attack_damage=24 if subtype == 42 else 60,
        atk_spell=203900 if subtype == 42 else 204000, attack_enabled=True)


def values(frame):
    return msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False)


class Movement:
    def __init__(self):
        self.commands = []

    def move_path(self, guid, points):
        self.commands.append(('path', guid, points))
        return True

    def set_target(self, guid, target, distance=0):
        self.commands.append(('target', guid, target, distance))
        return True

    def move_to(self, guid, x, z, distance=0):
        self.commands.append(('point', guid, x, z, distance))
        return True

    def stop(self, guid):
        self.commands.append(('stop', guid))
        return True

    def _grid(self, owner):
        return NS(line_clear=lambda a, b: True)


class World:
    def __init__(self):
        self.wave_units = {}
        self.heroes = {}
        self.towers = None
        self.tick = 0
        self.game_over = self.closed = False
        self.events = []
        self.event_recipients = {}
        self.ai_movement = Movement()
        self.hits = []
        self.hidden = set()

    def wave_visible(self, faction, target):
        return target.guid not in self.hidden

    def wave_damage(self, attacker, target, damage, spell_id, *, missile=None):
        self.hits.append((attacker.guid, target.guid, damage, spell_id))
        return {'applied': True}


class SoldierCombatTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.owner = unit()
        self.target = unit(101, 2, 10)
        self.world.wave_units = {100: self.owner, 101: self.target}
        self.attacks = SoldierCombat(self.world)
        self.attacks.register(self.owner)

    def test_melee_and_ranged_timing_from_source_condition(self):
        self.assertEqual((800, 1000 / 900, 800), timing(1.25))
        cd, rate, untruncated = timing(.667)
        self.assertEqual(1499, cd)
        self.assertEqual(1, rate)
        self.assertAlmostEqual(1000 / .667, untruncated)

    def test_attack_speed_cap_is_six(self):
        self.assertEqual(timing(6), timing(9))

    def test_damage_indices(self):
        for kind, expected in ((4, 34.6), (6, 21.4), (1, 13)):
            self.target.unit_type = kind
            self.assertAlmostEqual(expected, damage_amount(self.owner, self.target))
        ranged = unit(102, subtype=41)
        for kind, expected in ((4, 61), (6, 52), (1, 31)):
            self.target.unit_type = kind
            self.assertAlmostEqual(expected, damage_amount(ranged, self.target))

    def test_127_shape_uses_unit_refs_and_scaled_untruncated_cooldown(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.assertEqual([msgpack.ExtType(43, b'100'), msgpack.ExtType(43, b'101'),
                          80000, 111, -100000, 127], values(self.world.events[0][1]))

    def test_127_repeats_on_first_sixth_eleventh_cast(self):
        for index in range(11):
            self.assertTrue(self.attacks.cast(self.owner, self.target, index * 1000))
            self.attacks.advance_animations(index * 1000 + 1000)
        loops = [values(frame) for name, frame in self.world.events if name == 'NotifySoldierCastSpell']
        self.assertEqual(3, len(loops))
        self.assertEqual([-100000, -99990, -99980], [row[4] for row in loops])

    def test_new_target_refreshes_127(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.attacks.advance_animations(1000)
        target = unit(102, 2, 10)
        self.world.wave_units[102] = target
        self.assertTrue(self.attacks.cast(self.owner, target, 1000))
        self.assertEqual(2, len(self.world.events))

    def test_foreign_target_identity_is_rejected_without_mutation(self):
        foreign = unit(101, 2, 10)
        before = list(self.world.ai_movement.commands)
        self.assertFalse(self.attacks.cast(self.owner, foreign, 0))
        self.assertEqual(before, self.world.ai_movement.commands)
        self.assertEqual([], self.world.events)
        self.assertEqual({}, self.attacks.casts)
        self.assertEqual({}, self.attacks.cooldowns)

    def test_nonfinite_target_is_rejected_without_mutation(self):
        self.target.x = float('nan')
        self.assertFalse(self.attacks.cast(self.owner, self.target, 0))
        self.assertEqual([], self.world.events)
        self.assertEqual({}, self.attacks.casts)

    def test_unknown_unit_id_is_rejected_at_registration(self):
        self.owner.unit_id = 9999
        other = SoldierCombat(self.world)
        with self.assertRaises(ValueError):
            other.register(self.owner)
        self.assertEqual({}, other.units)

    def test_melee_hit_scaled_414(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.attacks.advance_animations(372)
        self.assertEqual([], self.world.hits)
        self.attacks.advance_animations(373)
        self.assertEqual([(100, 101, 34.599999999999994, 203900)], self.world.hits)

    def test_melee_hit_subtracts_target_radius_and_checks_1point5_range(self):
        self.target.x = 20.5
        self.attacks.cast(self.owner, self.target, 0)
        self.attacks.advance_animations(400)
        self.assertEqual(1, len(self.world.hits))
        self.attacks.advance_animations(1000)
        self.target.x = 20.5001
        self.attacks.cast(self.owner, self.target, 1000)
        self.attacks.advance_animations(1400)
        self.assertEqual(1, len(self.world.hits))

    def test_cast_cooldown_break_allows_next_melee_at_800(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.attacks.advance_animations(733)
        self.assertFalse(self.attacks.ready(self.owner, 799))
        self.assertTrue(self.attacks.ready(self.owner, 800))

    def test_ranged_core_missile_hits_on_arrival_without_601_602(self):
        ranged = unit(102, subtype=41)
        self.world.wave_units[102] = ranged
        self.attacks.register(ranged)
        self.target.x = 30
        self.assertTrue(self.attacks.cast(ranged, self.target, 0))
        self.attacks.advance_animations(255)
        self.assertEqual([], self.attacks.missiles)
        self.attacks.advance_animations(256)
        self.assertEqual(1, len(self.attacks.missiles))
        self.attacks.advance_bullets(755)
        self.assertEqual([], self.world.hits)
        self.attacks.advance_bullets(756)
        self.assertEqual((102, 101, 61.0, 204000), self.world.hits[0])
        self.assertEqual([127], [values(frame)[-1] for _, frame in self.world.events])

    def test_stop_raw_guid_once_cancels_cast_and_timer(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.attacks.stop(100)
        self.attacks.stop(100)
        self.attacks.advance_animations(1000)
        self.assertEqual([100, 128], values(self.world.events[-1][1]))
        self.assertEqual(2, len(self.world.events))
        self.assertEqual({}, self.attacks.timers)
        self.assertEqual([], self.world.hits)

    def test_removal_clears_targeting_casts_and_missiles(self):
        ranged = unit(102, subtype=41)
        self.world.wave_units[102] = ranged
        self.attacks.register(ranged)
        self.attacks.cast(ranged, self.target, 0)
        self.attacks.advance_animations(256)
        self.attacks.remove(101)
        self.assertEqual([], self.attacks.missiles)
        self.assertEqual({}, self.attacks.casts)

    def test_game_over_freezes_every_attack_phase(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.world.game_over = True
        self.attacks.advance_timers(5000)
        self.attacks.advance_bullets(5000)
        self.attacks.advance_animations(5000)
        self.assertEqual(0, self.attacks.casts[100].anim_time)
        self.assertEqual([], self.world.hits)


class SoldierAITests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.owner = unit()
        self.target = unit(101, 2, 30)
        self.world.wave_units = {100: self.owner, 101: self.target}
        self.attacks = SoldierCombat(self.world)
        self.ai = SoldierAI(self.world, self.attacks)
        self.path = [{'x': -100, 'z': 0}, {'x': 100, 'z': 0}]
        self.ai.register(self.owner, self.path)
        self.state = self.ai.states[100]

    def test_priority_order_and_hero_without_subtype(self):
        self.assertEqual(30, priority(self.owner))
        self.assertEqual(40, priority(NS(unit_type=6, sub_type=63)))
        self.assertEqual(60, priority(NS(unit_type=1)))
        self.assertEqual(70, priority(NS(unit_type=6, sub_type=61)))

    def test_creation_without_enemy_sleeps_and_walks(self):
        self.assertFalse(self.state.enabled)
        self.assertEqual([], list(self.ai.active))
        self.assertTrue(any(command[0] == 'path' for command in self.world.ai_movement.commands))

    def test_attack_set_beats_better_priority_sight_target(self):
        hero = unit(102, 2, 10, unit_type=1)
        self.state.enemies = {101: self.target, 102: hero}
        self.state.attack_enemies = {102: hero}
        self.state.target = None
        self.assertIs(hero, self.ai.select_nearest(self.state, 0))

    def test_nearest_priority_tie_and_sticky_current(self):
        near = unit(102, 2, 15)
        self.state.enemies = {101: self.target, 102: near}
        self.assertIs(near, self.ai.select_nearest(self.state, 0))
        self.state.target = self.target
        self.assertIs(self.target, self.ai.select_nearest(self.state, 0))

    def test_invalid_hidden_target_refused(self):
        self.world.hidden.add(101)
        self.state.enemies = {101: self.target}
        self.assertIsNone(self.ai.select_nearest(self.state, 0))

    def test_sight_enter_wakes_and_chases(self):
        self.ai.poll_triggers(100)
        self.assertTrue(self.state.enabled)
        self.ai.tick(100, 100)
        self.assertEqual(('target', 100, 101, 0), self.world.ai_movement.commands[-1])

    def test_attack_trigger_100ms_throttle_and_immediate_tick(self):
        self.ai.poll_triggers(0)
        self.target.x = 10
        self.ai.poll_triggers(99)
        self.assertEqual({}, self.attacks.casts)
        self.ai.poll_triggers(100)
        self.assertIn(100, self.attacks.casts)

    def test_sight_leave_event_wakes_sleeping_state(self):
        self.ai.poll_triggers(0)
        self.target.x = 70
        self.ai.poll_triggers(100)
        self.assertTrue(self.state.enabled)
        self.ai.tick(100, 400)
        self.assertFalse(self.state.enabled)

    def test_periodic_tick_strictly_greater_than_300(self):
        self.ai.poll_triggers(0)
        self.state.last_tick = 0
        self.ai.advance(300)
        self.assertEqual(0, self.state.last_tick)
        self.ai.advance(301)
        self.assertEqual(301, self.state.last_tick)

    def test_len_divided_by_five_queue_budget(self):
        for index in range(1, 10):
            soldier = unit(200 + index, x=index)
            self.world.wave_units[soldier.guid] = soldier
            self.ai.register(soldier, self.path)
        for state in self.ai.states.values():
            self.ai.activate(state, True)
            state.enemies[101] = self.target
            state.last_tick = 0
        self.ai.advance(301)
        self.assertEqual(2, sum(s.last_tick == 301 for s in self.ai.states.values()))

    def test_hate_first_use_notification_and_expiry(self):
        hero = unit(102, 2, 10, unit_type=1)
        friend = unit(103, 1, 10, unit_type=1)
        self.world.heroes = {102: hero, 103: friend}
        self.state.enemies = {101: self.target, 102: hero}
        self.ai.on_damage(hero, friend, 400)
        self.ai.tick(100, 500)
        self.assertIs(hero, self.state.hate)
        self.assertEqual(500, self.state.hate_started)
        self.ai.flush_hate_notifications()
        self.assertEqual([[100], 296], values(self.world.events[-1][1]))
        self.assertEqual(102, self.world.event_recipients[len(self.world.events) - 1])
        self.assertTrue(self.ai._hate_valid(self.state, 2499))
        self.assertFalse(self.ai._hate_valid(self.state, 2500))
        self.ai.tick(100, 2500)
        self.assertIsNone(self.state.hate)

    def test_hero_hate_overrides_soldier_hate(self):
        hero = unit(102, 2, 10, unit_type=1)
        friend = unit(103, 1, 10, unit_type=1)
        self.state.enemies = {101: self.target, 102: hero}
        self.ai.on_damage(self.target, friend, 0)
        self.ai.on_damage(hero, friend, 1)
        self.assertIs(hero, self.state.hate)

    def test_leash_checks_1500_and_returns_to_source_forward_biased_lane_point(self):
        self.owner.z = 80
        self.state.target = self.target
        self.state.enemies = {101: self.target}
        self.ai.tick(100, 1499)
        self.assertIsNone(self.state.close_point)
        self.ai.tick(100, 1500)
        self.assertEqual((0, 0), self.state.close_point)
        self.assertIsNone(self.state.target)
        self.assertEqual(('point', 100, 0, 0, 10), self.world.ai_movement.commands[-1])

    def test_building_target_does_not_trigger_leash(self):
        self.owner.z = 80
        self.state.target = unit(102, 2, 30, subtype=63, unit_type=6)
        self.ai.tick(100, 1500)
        self.assertIsNone(self.state.close_point)

    def test_damage_wakes_sleeping_soldier(self):
        self.ai.on_damage(self.target, self.owner, 1)
        self.assertTrue(self.state.enabled)
        self.assertIn(100, self.ai.active)

    def test_remove_clears_both_trigger_sets_and_queue(self):
        self.ai.poll_triggers(0)
        self.ai.remove(101)
        self.assertEqual({}, self.state.enemies)
        self.assertEqual({}, self.state.attack_enemies)
        self.ai.remove(100)
        self.assertEqual({}, self.ai.states)
        self.assertEqual([], list(self.ai.active))

    def test_two_worlds_are_isolated(self):
        other = World()
        other.wave_units[100] = unit()
        attacks = SoldierCombat(other)
        ai = SoldierAI(other, attacks)
        ai.register(other.wave_units[100], self.path)
        self.ai.poll_triggers(0)
        self.ai.tick(100, 301)
        self.assertFalse(ai.states[100].enabled)
        self.assertEqual({}, ai.states[100].enemies)
        self.assertEqual([], other.events)


if __name__ == '__main__':
    unittest.main()
