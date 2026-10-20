"""Opus review regressions: source 128 senders, retained retick, node-level AI decisions."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

import msgpack

from server.combat_gateway.soldier_ai import SoldierAI
from server.combat_gateway.soldier_combat import SoldierCombat
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import decode

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('j1_opus_review_golden', PHASE / 'golden_wave.py')
golden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(golden)


def unit(guid, faction, x=0, z=0, subtype=42, unit_type=4):
    return NS(guid=guid, faction=faction, x=x, z=z, sub_type=subtype, unit_type=unit_type,
        unit_id=4039 if subtype == 42 else 4040, health=1226, max_health=1226,
        is_dead=False, layer=0, in_different_space=False, model_radius=2.5,
        attack_speed=1.25 if subtype == 42 else .667, attack_damage=24 if subtype == 42 else 60,
        atk_spell=203900 if subtype == 42 else 204000, attack_enabled=True)


def opcodes(world):
    return [msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False)[-1]
            for _, frame in world.events]


class Movement:
    def __init__(self):
        self.commands = []

    def move_path(self, guid, points):
        self.commands.append(('path', guid))
        return True

    def set_target(self, guid, target, distance=0):
        self.commands.append(('target', guid, target))
        return True

    def move_to(self, guid, x, z, distance=0):
        self.commands.append(('point', guid, x, z))
        return True

    def stop(self, guid):
        self.commands.append(('stop', guid))
        return True

    def _grid(self, owner):
        return NS(line_clear=lambda a, b: True)


class World:
    def __init__(self):
        self.wave_units, self.heroes, self.towers = {}, {}, None
        self.tick = 0
        self.game_over = self.closed = False
        self.events, self.event_recipients = [], {}
        self.ai_movement = Movement()
        self.hidden = set()
        self.hits = []

    def wave_visible(self, faction, target):
        return target.guid not in self.hidden

    def wave_damage(self, attacker, target, damage, spell_id, *, missile=None):
        self.hits.append((attacker.guid, target.guid))
        return {'applied': True}


class DeathPathStopCastTests(unittest.TestCase):
    """Source 128 senders are AI nodes and move commands only, never KillUnit/_DeathRemove."""

    def setUp(self):
        self.world = World()
        self.owner, self.target = unit(100, 1), unit(101, 2, 10)
        self.world.wave_units = {100: self.owner, 101: self.target}
        self.attacks = SoldierCombat(self.world)
        self.attacks.register(self.owner)

    def test_victim_death_keeps_attacker_loop_and_cooldown_retick_without_128(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.target.is_dead = True
        self.attacks.remove(101)
        self.assertEqual([127], opcodes(self.world))
        self.assertEqual(101, self.attacks.loops[100])
        self.assertEqual(800, self.attacks.timers[100])
        self.assertNotIn(100, self.attacks.casts)

    def test_dying_caster_sends_no_128(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.owner.is_dead = True
        self.attacks.remove(100)
        self.assertEqual([127], opcodes(self.world))
        self.assertEqual({}, self.attacks.loops)
        self.assertEqual({}, self.attacks.timers)

    def test_dead_target_ends_animation_without_128_or_hit(self):
        self.attacks.cast(self.owner, self.target, 0)
        self.target.is_dead = True
        self.attacks.advance_animations(500)
        self.assertEqual([127], opcodes(self.world))
        self.assertEqual([], self.world.hits)
        self.assertNotIn(100, self.attacks.casts)
        self.assertIn(100, self.attacks.timers)

    def test_cooldown_retick_retargets_with_127_and_no_128(self):
        ai = SoldierAI(self.world, self.attacks)
        ai.register(self.owner, [{'x': -100, 'z': 0}, {'x': 100, 'z': 0}])
        other = unit(102, 2, 8)
        self.world.wave_units[102] = other
        ai.poll_triggers(0)
        ai.tick(100, 0)
        self.assertEqual([127], opcodes(self.world))
        first = self.attacks.loops[100]
        victim = self.world.wave_units[first]
        victim.is_dead = True
        ai.remove(first)
        self.attacks.remove(first)
        self.attacks.advance_timers(800)
        self.assertEqual([127, 127], opcodes(self.world))
        self.assertNotEqual(first, self.attacks.loops[100])


class SourceNodeDecisionTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.owner, self.target = unit(100, 1), unit(101, 2, 30)
        self.world.wave_units = {100: self.owner, 101: self.target}
        self.attacks = SoldierCombat(self.world)
        self.ai = SoldierAI(self.world, self.attacks)
        self.ai.register(self.owner, [{'x': -100, 'z': 0}, {'x': 100, 'z': 0}])
        self.state = self.ai.states[100]

    def test_attack_enter_priority_pk_applies_to_out_of_range_current_target(self):
        hero = unit(102, 2, 5, subtype=11, unit_type=1)
        near = unit(103, 2, 6)
        self.state.target = self.target
        self.state.enemies = {101: self.target, 102: hero, 103: near}
        self.state.attack_enemies = {102: hero, 103: near}
        self.state.last_tick = 7
        self.ai._attack_enter(self.state, hero, 50)
        self.assertEqual(7, self.state.last_tick)
        self.state.target = hero
        self.ai._attack_enter(self.state, near, 60)
        self.assertEqual(60, self.state.last_tick)

    def test_failed_sight_selection_keeps_valid_blackboard_target(self):
        retained = unit(105, 2, 70)
        self.world.wave_units[105] = retained
        self.world.hidden.add(101)
        self.state.target = retained
        self.state.enemies = {101: self.target}
        self.assertIsNone(self.ai.select_nearest(self.state, 0))
        self.assertIs(retained, self.state.target)
        self.state.enemies = {}
        self.assertIsNone(self.ai.select_nearest(self.state, 0))
        self.assertIsNone(self.state.target)

    def test_unexpired_invalid_hate_is_kept_and_resumes(self):
        hero = unit(102, 2, 40, subtype=11, unit_type=1)
        self.world.heroes = {102: hero}
        self.state.enemies = {101: self.target, 102: hero}
        self.state.hate, self.state.hate_started = hero, 500
        self.world.hidden.add(102)
        self.ai.tick(100, 600)
        self.assertIs(hero, self.state.hate)
        self.assertEqual(('target', 100, 101), self.world.ai_movement.commands[-1])
        self.world.hidden.discard(102)
        self.ai.tick(100, 1000)
        self.assertEqual(('target', 100, 102), self.world.ai_movement.commands[-1])
        self.ai.tick(100, 2500)
        self.assertIsNone(self.state.hate)


class GoldenStopCastTests(unittest.TestCase):
    def test_no_128_names_a_soldier_in_or_after_its_death_frame(self):
        record = golden.simulate()
        deaths, stops = {}, []
        for frame_index, _, name, encoded in record['journal']:
            packet = unpack(Frame(8, bytes.fromhex(encoded)[6:]))
            if name == 'NotifyUnitDie':
                deaths.setdefault(packet[1].data, frame_index)
            elif name == 'NotifySoldierStopCastSpell':
                stops.append((frame_index, packet[0]))
        self.assertTrue(stops)
        self.assertEqual(20, len(deaths))
        for frame_index, guid in stops:
            self.assertLess(frame_index, deaths.get(guid, frame_index + 1), guid)


if __name__ == '__main__':
    unittest.main()
