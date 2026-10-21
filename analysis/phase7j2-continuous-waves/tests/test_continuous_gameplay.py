"""Independent schedule, packet, special-soldier and lifecycle acceptance checks."""
from collections import deque
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import unittest

from server.combat_gateway.combat_damage import ActionContext, UnsupportedCombat
from server.combat_gateway.soldier_combat import damage_amount, timing
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.wave_schedule import DATA
from server.combat_gateway import wave_rewards

PHASE = Path(__file__).resolve().parents[1]
ROOT = PHASE.parents[1]
spec = importlib.util.spec_from_file_location('j2_gameplay_base', ROOT / 'analysis/phase7j1-first-wave/fixture.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
ORACLE = json.loads((PHASE / 'wave2_research_tables.json').read_text(encoding='utf-8'))


def match():
    combat, runtime = base.full_match(enabled=False)
    combat.enable_waves(schedule='continuous')
    combat.towers.start_objectives()
    return combat, runtime


def create(combat, unit_id=4124, level=0, faction=1, way=1):
    event = dict(event_id=2001, unit_id=unit_id, faction=faction, way_point_id=way,
                 pos=[-415, 315, -347], last_due_ms=8000)
    combat.waves.scheduler.level = level
    return combat.waves.create(event, combat.tick)


def kill(combat, attacker, victim):
    context = ActionContext(attacker, getattr(attacker, 'atk_spell', 100101), 1, True, False)
    victim.health = 0
    victim.immediate_source, victim.last_damage_spell = attacker.guid, context.spell_id
    combat.death_queue.append((attacker, victim, context))
    combat._drain_deaths()


def pause(combat, unit):
    state = combat.soldier_ai.states.pop(unit.guid, None)
    if unit.guid in combat.soldier_ai.active:
        combat.soldier_ai.active.remove(unit.guid)
    combat.ai_movement.stop(unit.guid)
    return state


class ScheduleAcceptance(unittest.TestCase):
    def test_every_30_minute_push_matches_independent_oracle(self):
        combat, _ = match()
        try:
            actual = []
            for now in range(0, 1808001, 1000):
                combat.waves.push_due(now)
                actual += [{key: row[key] for key in ('event_id', 'due_ms', 'unit_id', 'faction', 'way')}
                           | dict(soldier_level=row['level']) for row in combat.waves.trace]
                combat.waves.trace.clear()
                for queue in combat.waves.queues:
                    queue.clear()
            expected = [{key: row[key] for key in ('event_id', 'due_ms', 'unit_id', 'faction', 'way', 'soldier_level')}
                        for row in ORACLE['pushes']]
            self.assertEqual(actual, expected)
            self.assertEqual(combat.waves.scheduler.level, 60)
            self.assertEqual(len(combat.waves.events), 18)
        finally:
            combat.close()

    def test_completed_mid_and_limited_events_are_removed_without_drift(self):
        combat, _ = match()
        for now in range(0, 340001, 1000):
            combat.waves.push_due(now)
            for queue in combat.waves.queues:
                queue.clear()
        self.assertTrue(all(key not in combat.waves.events for key in (2007, 2029, 2002, 2003, 2004, 2012, 2013, 2014)))
        self.assertEqual(combat.waves.events[2001]['due_ms'], 368000)
        self.assertFalse(any('replace' in row for row in DATA['events']))
        combat.close()

    def test_stale_repeated_frame_and_optin(self):
        combat, runtime = match()
        base.drive(runtime, 8067)
        before = (deepcopy(combat.waves.trace), combat.guids.next_guid, len(combat.wave_units))
        self.assertEqual(runtime.advance_to(8000), 0)
        self.assertEqual(runtime.advance_to(runtime.last_seen_ms), 0)
        self.assertEqual(before, (combat.waves.trace, combat.guids.next_guid, len(combat.wave_units)))
        combat.enable_waves(schedule='continuous')
        with self.assertRaises(UnsupportedCombat):
            combat.enable_waves()
        combat.close()


class CreationAcceptance(unittest.TestCase):
    def test_created_attributes_and_independently_packed_mods_all_levels(self):
        combat, _ = match()
        try:
            for level in range(51):
                for uid, oracle in ORACLE['stats'].items():
                    with self.subTest(level=level, unit=uid):
                        unit = create(combat, int(uid), level)
                        stat = oracle['levels'][level]
                        self.assertEqual(unit.level, level)
                        for key, actual in (('max_health', unit.max_health), ('atk_damage', unit.attack_damage),
                                            ('phy_armor', unit.armor), ('mgc_resist', unit.resist), ('speed', unit.speed)):
                            self.assertEqual(actual, stat[key])
                        frame = next(frame for name, frame in reversed(combat.events) if name == 'NotifyCreateUnit')
                        args = unpack(frame)
                        self.assertEqual(args[7][2], stat['max_health'] * 100)
                        expected = {1: int(stat['atk_damage'] * 1000), 6: int(stat['max_health'] * 1000),
                                    8: int(stat['phy_armor'] * 1000), 9: int(stat['mgc_resist'] * 1000),
                                    14: 22000, 15: 0}
                        self.assertEqual(args[8], expected)
                        if level > 9:
                            self.assertEqual(unit.attributes.mods['speed'].notify_data(), (22000, int(stat['speed'] * 1000)))
                        pause(combat, unit)
                        combat.soldier_combat.remove(unit.guid)
                        combat.wave_sight.remove(unit.guid)
                        combat.waves.scheduler.remove(unit.guid)
                        combat.ai_movement.remove(unit.guid)
                        combat.units.pop(unit.guid)
                        combat.wave_units.pop(unit.guid)
                        combat.economy.mod_queue.pop(unit.guid, None)
        finally:
            combat.close()

    def test_speed_261_walk_and_472_once_per_kind(self):
        combat, runtime = match()
        try:
            for uid in (4124, 4124, 4125, 4120, 4120, 4126, 4126):
                create(combat, uid, 10)
            events = [unpack(frame) for name, frame in combat.events if name == 'NotifySoldierEvent']
            self.assertEqual(len(events), 4)
            combat.economy.flush_mods()
            mods = unpack(combat.events[-1][1])[0]
            self.assertEqual(len(mods), 7)
            self.assertTrue(all([14, [22000, 22400]] in row[1] for row in mods))
            rows = combat.ai_movement.step(67)
            walks = [row for _, records in rows for row in records if row[1] == 1]
            self.assertTrue(walks)
            self.assertTrue(all(row[-1] == 2240 for row in walks))
            self.assertEqual(combat.waves.direct_kill_damage, 29)
            create(combat, 4126, 50)
            self.assertEqual(combat.waves.direct_kill_damage, 29)
        finally:
            combat.close()


class SuperAcceptance(unittest.TestCase):
    def test_all_six_death_triggers_only_switch_matching_lane_permanently(self):
        for trigger, event_id, uid in ((4068, 2001, 4126), (4061, 2011, 4043), (4074, 2017, 4126),
                                       (4065, 2023, 4127), (4053, 2033, 4044), (4071, 2039, 4127)):
            with self.subTest(trigger=trigger):
                combat, _ = match()
                scheduler = combat.waves.scheduler
                before = {key: row['unit_id'] for key, row in scheduler.events.items()}
                guid = next(g for g, r in combat.towers.buildings.units.items() if r['unit_id'] == trigger)
                combat.towers.buildings.kill_tower(guid, 11)
                changed = {key for key, row in scheduler.events.items() if row['unit_id'] != before[key]}
                expected = {event_id} | ({2007} if trigger == 4061 else {2029} if trigger == 4053 else set())
                self.assertEqual(changed, expected)
                self.assertEqual(scheduler.events[event_id]['unit_id'], uid)
                self.assertIn(guid, combat.towers.structures.dead)
                for now in range(0, 70001, 1000):
                    combat.waves.push_due(now)
                    for queue in combat.waves.queues:
                        queue.clear()
                self.assertEqual(scheduler.events[event_id]['unit_id'], uid)
                combat.close()

    def test_nontrigger_and_already_removed_mid_event(self):
        combat, _ = match()
        for now in range(0, 17000, 1000):
            combat.waves.push_due(now)
        before = {key: row['unit_id'] for key, row in combat.waves.events.items()}
        guid = next(g for g, r in combat.towers.buildings.units.items() if combat.towers.buildings.catalog[g]['sub_type'] == 631)
        combat.towers.buildings.kill_tower(guid, 11)
        self.assertEqual(before, {key: row['unit_id'] for key, row in combat.waves.events.items()})
        mid = next(g for g, r in combat.towers.buildings.units.items() if r['unit_id'] == 4061)
        combat.towers.buildings.kill_tower(mid, 11)
        self.assertNotIn(2007, combat.waves.events)
        self.assertEqual(combat.waves.events[2011]['unit_id'], 4043)
        combat.close()

    def test_buff_only_after_all_three_tier3_dead_and_keeps_full_health(self):
        combat, _ = match()
        towers = combat.towers.buildings
        tier3 = [g for g, r in towers.units.items() if r['faction'] == 2 and towers.catalog[g]['sub_type'] == 633]
        for count in range(4):
            unit = create(combat, 4126, 10)
            self.assertEqual(unit.super_enhanced, count == 3)
            self.assertEqual(unit.max_health, 3460 * (1.3 if count == 3 else 1))
            self.assertEqual(unit.health, unit.max_health)
            self.assertEqual(unit.attack_damage, 190 * (2 if count == 3 else 1))
            if count < 3:
                towers.kill_tower(tier3[count], 11)
        self.assertFalse(any(name == 'NotifyAddBuff' for name, _ in combat.events))
        self.assertTrue(any(name == 'NotifyUnitHealth' for name, _ in combat.events))
        combat.economy.flush_mods()
        changes = unpack(combat.events[-1][1])[0][-1][1]
        self.assertIn([6, [3460000, 4498000]], changes)
        self.assertIn([1, [190000, 380000]], changes)
        combat.close()


class EnhanceAcceptance(unittest.TestCase):
    def test_all_ratio_branches_are_once_and_one_frame_delayed(self):
        for buildings, levels, expected, reduce in ((0, 0, 1, 1), (1, 0, 1.1, .95),
                (0, 1, 1.1, .95), (1, 1, 1.2, .9), (2, 2, 1.9, .7), (-1, 2, 1.1, .95)):
            with self.subTest(buildings=buildings, levels=levels):
                combat, _ = match()
                for guid, row in combat.towers.buildings.units.items():
                    if buildings > 0 and row['faction'] == 2 and DATA['way_buildings'].get(str(row['unit_id']), {}).get('waypoint_id') == 1:
                        row['is_dead'] = True
                        buildings -= 1
                    elif buildings < 0 and row['faction'] == 1 and DATA['way_buildings'].get(str(row['unit_id']), {}).get('waypoint_id') == 1:
                        row['is_dead'] = True
                        buildings += 1
                combat.economy.hero_average_level_f1 = 1 + levels
                combat.economy.hero_average_level_f2 = 1
                unit = create(combat)
                scheduler = combat.waves.scheduler
                scheduler.advance_passives(0)
                self.assertEqual(unit.enhance_ratio, 1)
                scheduler.advance_passives(66)
                self.assertEqual((unit.enhance_ratio, unit.reduce_ratio), (expected, reduce))
                combat.economy.hero_average_level_f1 = 1
                scheduler.advance_passives(133)
                self.assertEqual(unit.enhance_ratio, expected)
                combat.close()

    def test_born_and_died_is_skipped_and_deletion_clears_subscription(self):
        combat, _ = match()
        unit = create(combat, faction=2)
        kill(combat, combat.heroes[11], unit)
        combat.waves.scheduler.advance_passives(66)
        self.assertEqual(unit.enhance_ratio, 1)
        self.assertNotIn(unit.guid, combat.waves.scheduler.pending_enhance)
        combat.close()

    def test_make_multiplier_nonhero_only_and_no_take_reduction(self):
        combat, _ = match()
        attacker = create(combat)
        victim = create(combat, 4122, faction=2)
        for unit in (attacker, victim):
            pause(combat, unit)
        attacker.enhance_ratio = 1.9
        victim.reduce_ratio = .7
        result = combat.wave_damage(attacker, victim, 100, attacker.atk_spell)
        self.assertEqual(result['reduction'], 190)
        hero = combat.heroes[16]
        before = hero.health
        expected = max(int(100 * (1 - hero.armor / (hero.armor + 500))), 1)
        result = combat.wave_damage(attacker, hero, 100, attacker.atk_spell)
        self.assertEqual(result['reduction'], expected)
        self.assertEqual(before - hero.health, expected)
        combat.close()


class SpecialCombatAcceptance(unittest.TestCase):
    def test_siege_spell_building_power_and_missile_timing(self):
        combat, _ = match()
        unit = create(combat, 4120, 10)
        target = create(combat, 4122, faction=2)
        pause(combat, unit)
        pause(combat, target)
        target.x, target.z = unit.x + 30, unit.z
        self.assertEqual(timing(1), (1000, 1000 / 1100, 1000))
        self.assertTrue(combat.soldier_combat.cast(unit, target, 0))
        combat.soldier_combat.advance_animations(200)
        self.assertFalse(combat.soldier_combat.missiles)
        combat.soldier_combat.advance_animations(266)
        missile = combat.soldier_combat.missiles[0]
        self.assertEqual(missile.due, 766)
        target.unit_type = 6
        self.assertEqual(damage_amount(unit, target), 331)
        target.unit_type = 4
        combat.soldier_combat.advance_bullets(765)
        self.assertEqual(target.health, target.max_health)
        combat.soldier_combat.advance_bullets(766)
        self.assertLess(target.health, target.max_health)
        combat.close()

    def test_super_melee_266_and_one_point_five_range(self):
        for distance, hits in ((25, True), (25.1, False)):
            combat, _ = match()
            unit = create(combat, 4126, 10)
            target = create(combat, 4122, faction=2)
            pause(combat, unit)
            pause(combat, target)
            target.x, target.z = unit.x + distance, unit.z
            combat.soldier_combat.cast(unit, target, 0)
            combat.soldier_combat.advance_animations(292)
            self.assertEqual(target.health, target.max_health)
            combat.soldier_combat.advance_animations(293)
            self.assertEqual(target.health < target.max_health, hits)
            combat.close()

    def test_siege_and_super_tower_priority_and_ai_priority(self):
        from server.combat_gateway.tower_combat import CONSTS
        from server.combat_gateway.soldier_ai import priority
        self.assertEqual(CONSTS['SELECT_SOLDIER_PRIORITY']['44'], 9)
        self.assertEqual(CONSTS['SELECT_SOLDIER_PRIORITY']['43'], 10)
        self.assertEqual(CONSTS['DAMAGE_PROTO_INDEX']['44'], 2)
        self.assertEqual(CONSTS['DAMAGE_PROTO_INDEX']['43'], 3)
        combat, _ = match()
        self.assertEqual(priority(create(combat, 4126)), 10)
        combat.close()

    def test_missile_identity_collision_does_not_authorize_other_shooter(self):
        from server.combat_gateway.soldier_combat import Missile
        combat, _ = match()
        first = create(combat, 4120)
        second = create(combat, 4120)
        second.guid = first.guid + 10000
        attacks = combat.soldier_combat
        self.assertEqual(attacks._next_magic_guid(first), attacks._next_magic_guid(second))
        target = create(combat, faction=2)
        missile = Missile(-1000, first, target, 10)
        attacks.missiles.append(missile)
        attacks._resolving = missile
        self.assertTrue(attacks.authorizes_missile(missile, first, target))
        self.assertFalse(attacks.authorizes_missile(missile, second, target))
        self.assertFalse(attacks.authorizes_missile(Missile(missile.guid, first, target, 10), first, target))
        combat.close()


class RewardsAndLifetimeAcceptance(unittest.TestCase):
    def test_human_last_hit_level_rows_melee_siege_super(self):
        for uid, level, gold, exp in ((4122, 1, 39, 57), (4121, 10, 100, 204), (4127, 10, 75, 244)):
            combat, _ = match()
            victim = create(combat, uid, level, faction=2)
            hero = combat.heroes[11]
            hero.x, hero.z = victim.x, victim.z
            before = hero.gold, hero.total_exp
            kill(combat, hero, victim)
            self.assertEqual((hero.gold - before[0], hero.total_exp - before[1]), (gold, exp))
            self.assertTrue(victim.is_dead)
            combat.close()

    def test_scaled_soldier_kill_pool_and_sharing(self):
        for nearby in (False, True):
            combat, _ = match()
            attacker = create(combat, level=10)
            victim = create(combat, 4121, 10, faction=2)
            if nearby:
                hero = combat.heroes[11]
                hero.x, hero.z = victim.x, victim.z
            kill(combat, attacker, victim)
            self.assertEqual(combat.exp_soldier_pool[1], 0 if nearby else 204)
            if nearby:
                self.assertGreater(combat.heroes[11].total_exp, 0)
            self.assertNotIn(victim.guid, combat.soldier_combat.units)
            self.assertNotIn(victim.guid, combat.soldier_ai.states)
            self.assertNotIn(victim.guid, combat.wave_sight.masks)
            self.assertNotIn(victim.guid, combat.ai_movement.movers)
            combat.close()

    def test_over_freezes_active_queue_cast_flight_and_rewards_then_fresh_match(self):
        combat, runtime = match()
        base.drive(runtime, 8067)
        before = (deepcopy(combat.waves.trace), len(combat.soldier_combat.results), deepcopy(combat.exp_soldier_pool))
        combat._game_over = True
        base.drive(runtime, 42000)
        self.assertEqual(before, (combat.waves.trace, len(combat.soldier_combat.results), combat.exp_soldier_pool))
        combat.close()
        self.assertFalse(combat.waves.events)
        self.assertTrue(all(not q for q in combat.waves.queues))
        self.assertFalse(combat.soldier_combat.missiles)
        self.assertFalse(combat.soldier_ai.states)
        fresh, rt = match()
        self.assertEqual(fresh.waves.scheduler.level, 0)
        self.assertFalse(fresh.wave_units)
        self.assertEqual(fresh.waves.notified, set())
        base.drive(rt, 8067)
        self.assertTrue(all(unit.level == 0 for unit in fresh.wave_units.values()))
        fresh.close()
