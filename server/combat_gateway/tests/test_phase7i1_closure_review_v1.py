"""Independent closure-review contracts (Opus); earlier 7I-1 test modules stay unchanged."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

import msgpack

from server.combat_gateway.tests.test_phase7i1_tower import (
    FIXTURE, HUMAN, ENEMY_HERO, ENEMY_TOWER, TOWER, frame, drive, human_at_tower, near,
    send_attack, until)
from server.combat_gateway.tests.test_phase7i1_rewards_v1 import args
from server.combat_gateway.tower_combat import DATA, calc_lambda

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7i1-tower-combat'


def unit(guid):
    return msgpack.ExtType(43, str(guid).encode())


class KillTowerWireTests(unittest.TestCase):
    def test_462_units_are_ext_refs_through_the_production_journal(self):
        """``NotifyUIKillTowerEvent`` has no ``PackParms``: ``bson_msgpack`` packs units as 43."""
        engine, runtime = FIXTURE.full_match()
        drive(runtime, 15000)
        hero, movement = human_at_tower(engine, runtime)
        frame(engine, runtime)
        target = engine.tower_target(ENEMY_TOWER)
        target.health = 10  # Integration fixture only, never installed on a device.
        start = len(runtime.journal)
        self.assertTrue(send_attack(engine, movement, ENEMY_TOWER)['queued'])
        until(runtime, lambda: target.is_dead, 20000)
        frame(engine, runtime)
        banners = [f for _, _, n, f in runtime.journal[start:] if n == 'NotifyUIKillTowerEvent']
        self.assertEqual(len(banners), 1)
        attacker, victim, data, opcode = args(banners[0])
        self.assertEqual((attacker, victim, opcode), (unit(HUMAN), unit(ENEMY_TOWER), 462))
        self.assertEqual((data[1], data[2]), (1, 0))
        # The tower's 248 names the same units in the same encoding.
        dies = [args(f) for _, _, n, f in runtime.journal[start:] if n == 'NotifyUnitDie']
        self.assertEqual(dies[-1][:2], [unit(HUMAN), unit(ENEMY_TOWER)])

    def test_destroyed_tower_cannot_be_reattacked_or_resettled(self):
        engine, runtime = FIXTURE.full_match()
        drive(runtime, 15000)
        hero, movement = human_at_tower(engine, runtime)
        frame(engine, runtime)
        target = engine.tower_target(ENEMY_TOWER)
        target.health = 10
        self.assertTrue(send_attack(engine, movement, ENEMY_TOWER)['queued'])
        until(runtime, lambda: target.is_dead, 20000)
        gold = {g: h.gold for g, h in engine.heroes.items()}
        self.assertIsNone(engine.tower_target(ENEMY_TOWER))
        # Input admission queues an unresolved target as None (existing behaviour for any
        # unknown GUID); the frame's ``_command`` then rejects it without a hit.
        mark = len(engine.attacks.results)
        send_attack(engine, movement, ENEMY_TOWER)
        for _ in range(20):
            frame(engine, runtime)
        later = engine.attacks.results[mark:]
        commands = [r for r in later if r.get('event') == 'command']
        self.assertEqual(len(commands), 1)
        self.assertIsInstance(commands[0]['result'], str)
        self.assertFalse([r for r in later if r.get('event') == 'hit'])
        rewards = [r for r in engine.towers.results if r.get('event') == 'tower_rewards']
        self.assertEqual(len(rewards), 1)
        self.assertEqual(hero.destroy_building_count, 1)
        self.assertEqual(engine.towers.faction_kill_building_info, {1: 1, 2: 0})
        # Salary may still accrue; no second tower payment (>= 30 team gold) arrives.
        self.assertTrue(all(h.gold - gold[g] < 30 for g, h in engine.heroes.items()))


class TowerKillsHeroUnchangedTests(unittest.TestCase):
    def test_461_keeps_its_custom_guid_packing(self):
        """``NotifyUIKillHeroEvent.PackParms`` sends plain GUIDs; the 462 repair leaves it."""
        engine, runtime = FIXTURE.full_match()
        hero = near(engine, TOWER, ENEMY_HERO)
        hero.health = 1
        start = len(runtime.journal)
        until(runtime, lambda: hero.is_dead, 40000)
        kills = [f for _, _, n, f in runtime.journal[start:] if n == 'NotifyUIKillHeroEvent']
        self.assertEqual(len(kills), 1)
        attacker, victim, assists, data, opcode = args(kills[0])
        self.assertEqual((attacker, victim, assists, opcode), (TOWER, ENEMY_HERO, [], 461))
        self.assertNotIn('NotifyUIKillTowerEvent',
                         [n for _, _, n, _ in runtime.journal[start:]])


class AssistRadiusSourceTests(unittest.TestCase):
    def test_aggregate_radius_is_the_inherited_spell_distance(self):
        """``ExtractBuildingAssistsInfo`` reads ``atk_spell.distance``; it equals ``shape[1]``.

        The value is resolved by the hash-locked restricted-AST extractor; no recovered code
        runs. Only the native circle-edge semantics remain INFERRED.
        """
        spec = importlib.util.spec_from_file_location('tower_extract', PHASE / 'extract_tower_data.py')
        module = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(PHASE))
        try:
            spec.loader.exec_module(module)
            table, consts = module.spell_table()
            distances = {uid: module.expand(row['atk1'], table, consts).get('distance')
                         for uid, row in DATA['towers'].items()}
        finally:
            sys.path.remove(str(PHASE))
        self.assertEqual(len(distances), 18)
        for uid, row in DATA['towers'].items():
            shape = DATA['spells'][str(row['atk1'])]['shape'][1]['data1']
            self.assertEqual(distances[uid], calc_lambda(shape, None), uid)
        engine, _ = FIXTURE.full_match()
        for guid, spell in engine.towers.spells.items():
            unit_id = str(engine.towers.buildings.units[guid]['unit_id'])
            self.assertEqual(spell.attack_radius, distances[unit_id])


if __name__ == '__main__':
    unittest.main()
