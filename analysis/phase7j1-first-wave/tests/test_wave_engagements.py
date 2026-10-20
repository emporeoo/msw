"""Real-map wave engagements; controlled interaction staging is explicit per test."""
from collections import defaultdict
import importlib.util
import math
from pathlib import Path
import struct
import unittest

import msgpack

from server.combat_gateway.collision import StaticMapper
from server.combat_gateway.combat_damage import ActionContext
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.framing import Frame

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('phase7j1_engagement_golden', PHASE / 'golden_wave.py')
golden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(golden)
fixture = golden.fixture


def varint(number):
    result = bytearray()
    while number > 127:
        result.append((number & 127) | 128)
        number >>= 7
    result.append(number)
    return bytes(result)


def expected_create(guid, unit_id, faction, x, rotation, z, melee):
    base = {10: 4, 12: None, 17: 0, 18: 0, 2: 122600 if melee else 76500,
            6: {0: False, 1: 0}, 7: 2, 8: 42 if melee else 41}
    mods = {1: 24000 if melee else 60000, 14: 22000, 15: 0,
            6: 1226000 if melee else 765000, 8: 0, 9: 0}
    arguments = [guid, unit_id, faction, float(x), float(z), round(-math.radians(rotation), 2),
                 [faction == 1, faction == 2], base, mods, False, 0, True, [],
                 None, None, 0, None, 0, True, 0, True, 245]
    packed = msgpack.packb(arguments, use_bin_type=True, use_single_float=True)
    payload = b'\x0a' + varint(len(packed)) + packed
    return struct.pack('<IH', len(payload) + 2, 8) + payload


def spawned():
    combat, runtime = fixture.full_match()
    fixture.drive(runtime, 8066)
    return combat, runtime


def disable_ai(combat, unit):
    combat.soldier_ai.states.pop(unit.guid, None)
    if unit.guid in combat.soldier_ai.active:
        combat.soldier_ai.active.remove(unit.guid)


def stage_soldier(combat, unit, x, z):
    combat.ai_movement.stop(unit.guid)
    unit.x, unit.z = float(x), float(z)
    combat.mapper_units[unit.guid].update(x=unit.x, z=unit.z, moving=False)


def stage_hero(combat, runtime, x, z):
    hero = combat.heroes[11]
    hero.x, hero.z = float(x), float(z)
    hero.pos_snapshot.clear()
    hero.pos_snapshot.append((hero.x, hero.z))
    lane = runtime.lanes[11]
    lane.movement.x, lane.movement.z = hero.x, hero.z
    lane.movement.mapper = StaticMapper(lane.assets.grid(hero.faction, 0), hero.x, hero.z, 36)
    return hero


def force_source_death(combat, attacker, victim):
    context = ActionContext(attacker, 203900, 1, True, False)
    victim.health = 0
    victim.immediate_source, victim.last_damage_spell = attacker.guid, context.spell_id
    combat.death_queue.append((attacker, victim, context))
    combat._drain_deaths()


class NaturalEngagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = golden.simulate()

    def test_full24_walk_and_engage_without_inputs(self):
        summary = self.record['summary']
        self.assertEqual((24, 90000, 1350), (summary['spawned'], summary['duration_ms'], summary['frames']))
        self.assertGreaterEqual(summary['death_kinds']['soldier'], 12)
        self.assertGreater(summary['attack_events']['missile'], 0)
        points = defaultdict(list)
        for tick, units in self.record['positions']:
            for guid, _, _, x, z, _, _ in units:
                points[guid].append((tick, x, z))
        self.assertEqual(24, len(points))
        for rows in points.values():
            self.assertGreaterEqual(rows[-1][0] - rows[0][0], 3000)
            self.assertGreaterEqual(len({(x, z) for _, x, z in rows}), 10)
        self.assertTrue(all(row['gold'] == 0 and row['exp_pool_added'] in (39, 52)
                            for row in self.record['deaths']))

    def test_creation_bytes_from_independent_packer(self):
        source = {}
        for faction, starts, units, positions in (
                (1, (2001, 2007, 2017), ((4124, 4125), (4041, 4042), (4124, 4125)),
                 ((-415, 315, -347), (-344, 0, -344), (-347, 45, -415))),
                (2, (2023, 2029, 2039), ((4122, 4123), (4039, 4040), (4122, 4123)),
                 ((347, 225, 415), (344, 250, 344), (415, 150, 347)))):
            for start, ids, pos in zip(starts, units, positions):
                for offset, unit_id in enumerate((ids[0], ids[0], ids[1], ids[1])):
                    source[start + offset] = (unit_id, faction, *pos, offset < 2)
        create_trace = [row for row in self.record['spawn_trace'] if row['event'] == 'create']
        every_create = [unpack(Frame(8, bytes.fromhex(row[3])[6:]))[0]
                        for row in self.record['journal'] if row[2] == 'NotifyCreateUnit']
        self.assertEqual(len(every_create), len(set(every_create)))
        guids = {row['guid'] for row in create_trace}
        packets = [bytes.fromhex(row[3]) for row in self.record['journal']
                   if row[2] == 'NotifyCreateUnit'
                   and unpack(Frame(8, bytes.fromhex(row[3])[6:]))[0] in guids]
        self.assertEqual(24, len(packets))
        for trace, packet in zip(create_trace, packets):
            self.assertEqual(expected_create(trace['guid'], *source[trace['event_id']]), packet)

    def test_faction_visibility_enter_refresh_leave_and_hidden_suppression(self):
        factions = {row['guid']: row['faction'] for row in self.record['spawn_trace']
                    if row['event'] == 'create'}
        visible = {(faction, guid): faction == own for guid, own in factions.items() for faction in (1, 2)}
        enters = leaves = 0
        refresh_pending = set()
        for _, scope, name, encoded in self.record['journal']:
            if name != 'NotifyAIMovement':
                continue
            self.assertIn(scope, (['FACTION', 1], ['FACTION', 2]))
            faction = scope[1]
            records = unpack(Frame(8, bytes.fromhex(encoded)[6:]))[0]
            for index, record in enumerate(records):
                guid, opcode = record[:2]
                if opcode == 4:
                    if record[4]:
                        self.assertFalse(visible[faction, guid])
                        visible[faction, guid] = True
                        refresh_pending.add((faction, guid))
                        enters += 1
                        self.assertLess(index + 1, len(records))
                        self.assertEqual(guid, records[index + 1][0])
                        self.assertIn(records[index + 1][1], (1, 2))
                    else:
                        self.assertTrue(visible[faction, guid])
                        self.assertNotEqual(faction, factions[guid])
                        visible[faction, guid] = False
                        leaves += 1
                else:
                    self.assertTrue(visible[faction, guid], (faction, guid, record))
                    self.assertIn(opcode, (1, 2))
                    if opcode == 1:
                        self.assertEqual(2200, record[-1])
                    refresh_pending.discard((faction, guid))
        self.assertGreater(enters, 0)
        self.assertFalse(refresh_pending)

    def test_soldier_death_precedes_next_frame_deletion(self):
        deaths = {}
        for frame_index, _, name, encoded in self.record['journal']:
            if name not in ('NotifyUnitDie', 'NotifyDelUnit'):
                continue
            packet = unpack(Frame(8, bytes.fromhex(encoded)[6:]))
            if name == 'NotifyUnitDie':
                deaths[packet[1].data] = frame_index
            elif packet[0].data in deaths:
                self.assertEqual(deaths[packet[0].data] + 1, frame_index)
        alive = sum(unit[5] > 0 for unit in self.record['positions'][-1][1])
        self.assertEqual(24 - alive, len(deaths))

    def test_seal_replays_twice_byte_identically(self):
        self.assertTrue(golden.verify()['matched'])


class StagedInteractionTests(unittest.TestCase):
    def test_real_tower_kills_source_soldier(self):
        combat, runtime = spawned()
        try:
            victim = next(unit for unit in combat.wave_units.values() if unit.faction == 2)
            disable_ai(combat, victim)
            tower = combat.towers.buildings.units[23]
            hero = stage_hero(combat, runtime, tower['x'] + 30, tower['z'])
            stage_soldier(combat, victim, tower['x'] + 20, tower['z'])
            victim.health = 50
            fixture.drive(runtime, 12000)
            self.assertTrue(victim.is_dead)
            death = next(row for row in combat.deaths if row['victim'] == victim.guid)
            self.assertEqual(('tower', 23), (death['killer_kind'], death['attacker']))
            self.assertEqual((324, 52), (hero.gold, hero.total_exp))
            self.assertEqual((11, 24, 52), (death['rewards'][0]['guid'],
                              death['rewards'][0]['gold'], death['rewards'][0]['exp']))
            self.assertTrue(any(row['event'] == 'hit' and row.get('victim') == victim.guid
                                for row in combat.towers.results))
        finally:
            combat.close()

    def test_human_chases_moving_wave_soldier_and_direct_kills(self):
        combat, runtime = spawned()
        try:
            hero = stage_hero(combat, runtime, -20, -20)
            victim = next(unit for unit in combat.wave_units.values() if unit.faction == 2)
            disable_ai(combat, victim)
            stage_soldier(combat, victim, 20, 20)
            victim.health = 100
            self.assertTrue(combat.ai_movement.move_path(victim.guid,
                            [dict(x=20., z=20.), dict(x=70., z=70.)]))
            combat.wave_sight.advance(combat.tick + 100)
            movement = runtime.lanes[11].movement
            self.assertTrue(combat.attacks.enqueue(movement, 'attack', victim))
            fixture.drive(runtime, 14000)
            self.assertTrue(victim.is_dead, combat.attacks.results)
            self.assertTrue(any(row.get('result') == 'chasing' for row in combat.attacks.results))
            self.assertGreater(victim.x, 20)
            self.assertGreater(hero.x, -20)
            death = next(row for row in combat.deaths if row['victim'] == victim.guid)
            self.assertEqual((11, 'hero'), (death['attacker'], death['killer_kind']))
            self.assertEqual((38, 52), (death['rewards'][0]['gold'], death['rewards'][0]['exp']))
        finally:
            combat.close()

    def test_source_soldier_kills_hero_without_hero_credit(self):
        combat, runtime = spawned()
        try:
            hero = stage_hero(combat, runtime, 0, 0)
            hero.health = 1
            attacker = next(unit for unit in combat.wave_units.values() if unit.faction == 2)
            disable_ai(combat, attacker)
            stage_soldier(combat, attacker, 8, 0)
            self.assertTrue(combat.soldier_combat.cast(attacker, hero, combat.tick))
            fixture.drive(runtime, 10000)
            self.assertTrue(hero.is_dead)
            death = next(row for row in combat.deaths if row['victim'] == hero.guid)
            self.assertEqual(attacker.guid, death['attacker'])
            self.assertEqual(0, death['gold'])
            self.assertTrue(any(name == 'NotifyRegisterUnitReborn' for name, _ in combat.events))
        finally:
            combat.close()

    def test_death_clears_moving_casting_and_inflight_states(self):
        for state in ('walk', 'cast', 'missile'):
            with self.subTest(state=state):
                combat, runtime = spawned()
                try:
                    if state == 'missile':
                        fixture.drive(runtime, 10133)
                    victim = next(unit for unit in combat.wave_units.values()
                                  if unit.faction == 2 and (unit.sub_type == 41 if state == 'missile' else True))
                    killer = next(unit for unit in combat.wave_units.values() if unit.faction == 1)
                    if state != 'walk':
                        disable_ai(combat, victim)
                        stage_soldier(combat, victim, 0, 0)
                        stage_soldier(combat, killer, 10, 0)
                        self.assertTrue(combat.soldier_combat.cast(victim, killer, combat.tick))
                        self.assertIn(victim.guid, combat.soldier_combat.casts)
                        if state == 'missile':
                            fixture.drive(runtime, combat.tick + 400)
                            self.assertTrue(any(m.unit is victim for m in combat.soldier_combat.missiles))
                    else:
                        self.assertTrue(combat.ai_movement.movers[victim.guid].moving)
                    force_source_death(combat, killer, victim)
                    self.assertTrue(victim.is_dead)
                    self.assertNotIn(victim.guid, combat.mapper_units)
                    self.assertNotIn(victim.guid, combat.ai_movement.movers)
                    self.assertNotIn(victim.guid, combat.soldier_ai.states)
                    self.assertNotIn(victim.guid, combat.soldier_combat.casts)
                    self.assertNotIn(victim.guid, combat.wave_sight.masks)
                    self.assertFalse(any(victim.guid == m.target.guid for m in combat.soldier_combat.missiles))
                    if state == 'missile':
                        self.assertTrue(any(m.unit is victim for m in combat.soldier_combat.missiles))
                    fixture.drive(runtime, combat.tick + 67)
                    self.assertNotIn(victim.guid, combat.wave_units)
                    if state == 'missile':
                        fixture.drive(runtime, combat.tick + 1000)
                        self.assertTrue(any(row['event'] == 'hit' and row['guid'] == victim.guid
                            and row['target'] == killer.guid and row['tick'] > victim.death_tick
                            for row in combat.soldier_combat.results))
                finally:
                    combat.close()


if __name__ == '__main__':
    unittest.main()
