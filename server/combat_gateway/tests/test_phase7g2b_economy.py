"""Phase 7G-2B: passive economy, hero level-up, regeneration and spell points.

New tests only. No accepted test file is edited.
"""
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import msgpack

from server.combat_gateway.basic_attack import COOLDOWN, DATA as ATTACK, RATE, timing
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import CombatDamage, UnsupportedCombat
from server.combat_gateway.hero_attributes import (HeroAttributes, growth_factor,
                                                   parse_attr_type)
from server.combat_gateway.match_economy import DATA as ECONOMY, MatchEconomy
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway.static_world import DATA as STARTUP
from server.combat_gateway.tests.test_movement import intent, moving_session
from server.combat_gateway.tests.test_phase7f1_damage import fixture, packets
from server.combat_gateway.tests.test_phase7f2_attack import attack, attack_fixture, start_attack
from server.combat_gateway.tests.test_selection_accept import unpack

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
GRID = 15
SALARY_MS = 39000


def wire(value):
    """The float32 the project's ``notify_frame`` puts on the wire for a float."""
    return struct.unpack('<f', struct.pack('<f', value))[0]


def frames_of(start, session, hall, now):
    return [unpack(frame) for _, frame in start.update(session, hall, now)]


def drive(start, session, hall, until):
    """Advance on the 15 Hz grid up to ``until`` and return every frame."""
    collected = []
    frame = 1
    while True:
        now = frame * 1000 // GRID
        if now > until:
            break
        collected.extend(start.update(session, hall, now))
        frame += 1
    return [unpack(frame) for _, frame in collected]


def opcodes(rows):
    return [row[-1] for row in rows]


def at_tick(start, session, hall, tick):
    """Advance until the match reaches exactly ``tick`` and return new frames."""
    return frames_of(start, session, hall, tick)


def economy_session():
    start, startup, session, hall = moving_session()
    return start, startup.world.combat, session, hall


def hero_rows(combat):
    return {guid: (hero.gold, hero.exp, hero.level) for guid, hero in combat.heroes.items()}


class ExtractionTests(unittest.TestCase):
    def test_extractor_reproduces_the_committed_data(self):
        spec = importlib.util.spec_from_file_location('economy_extract',
                                                     PHASE / 'extract_economy_data.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        committed = json.loads((ROOT / 'server/combat_gateway/economy_data.json').read_text())
        self.assertEqual(module.salary_rows(), committed['salary'])
        self.assertEqual(module.exp_rows(), committed['exp'])
        self.assertEqual(module.constants(), committed['constants'])
        self.assertEqual(module.opcodes(), committed['opcodes'])
        self.assertEqual(module.hero_rows(), committed['heroes'])
        self.assertEqual((ROOT / 'analysis/phase7g2b-economy-leveling/match_economy_data.json')
                         .read_bytes(), (ROOT / 'server/combat_gateway/economy_data.json').read_bytes())

    def test_source_pins_verify(self):
        import hashlib
        pins = json.loads((PHASE / 'source_hashes.json').read_text())
        self.assertEqual(len(pins), 28)
        for name, value in pins.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(),
                             value['sha256'], name)

    def test_accepted_salary_and_level_rows(self):
        self.assertEqual(ECONOMY['salary']['gold']['change_points_ms'], [38000, 480000])
        self.assertEqual(ECONOMY['salary']['gold']['val_per_sec'], [3, 4])
        self.assertEqual(ECONOMY['salary']['exp']['change_points_ms'],
                         [38000, 60000, 240000, 360000, 600000])
        self.assertEqual(ECONOMY['salary']['exp']['val_per_sec'], [3, 4, 5, 6, 7])
        self.assertEqual(ECONOMY['salary']['gold']['init_val'], 300)
        self.assertEqual(ECONOMY['salary']['exp']['init_val'], 0)
        self.assertEqual(ECONOMY['exp']['unit_max_level'], 18)
        self.assertEqual(ECONOMY['exp']['exp_per_lv']['1'], 180)
        self.assertEqual(ECONOMY['exp']['exp_per_lv']['18'], 2050)
        self.assertEqual(sorted(ECONOMY['heroes']), ['1001', '1002', '1004', '1013', '1018'])

    def test_growth_shape_is_rejected_when_it_is_not_the_accepted_expression(self):
        import ast
        spec = importlib.util.spec_from_file_location('economy_extract',
                                                     PHASE / 'extract_economy_data.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        accepted = ast.parse('lambda level: 9 * (0.7025 + 0.0175 * (2 * level - 3))').body[0].value
        self.assertEqual(module.growth_coefficient(accepted), 9)
        for bad in ('lambda level: 9 * (0.7 + 0.02 * (2 * level - 3))',
                    'lambda level: 9 * level',
                    'lambda lv: 9 * (0.7025 + 0.0175 * (2 * lv - 3))',
                    'lambda level: 9 * (0.7025 + 0.0175 * (2 * level - 4))',
                    'lambda level: 9 + (0.7025 + 0.0175 * (2 * level - 3))'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                module.growth_coefficient(ast.parse(bad).body[0].value)


class ModelTests(unittest.TestCase):
    def test_level_one_reproduces_the_pinned_attack_constants(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        self.assertEqual((hero.attack_damage, hero.attack_speed), (100.0, 1.0010000000000001))
        self.assertEqual((hero.max_health, hero.max_mana, hero.max_res), (2140.0, 330.0, 0.0))
        self.assertEqual(hero.attack_speed, ATTACK['attack_speed'])
        self.assertEqual(hero.attack_damage, ATTACK['attack_damage'])
        self.assertEqual(timing(hero.attack_speed), (COOLDOWN, RATE))
        self.assertEqual((COOLDOWN, int(RATE * 100)), (999, 90))

    def test_every_configured_hero_matches_its_template(self):
        start, combat, session, hall = economy_session()
        for guid, hero in combat.heroes.items():
            template = STARTUP['unit_templates'][str(hero.unit_id)]['base']
            self.assertTrue(hero.attributes.matches(hero), guid)
            self.assertEqual(hero.max_health, template['2'] / 100, guid)
            self.assertEqual(hero.max_mana, template['3'], guid)
            self.assertEqual(hero.health, hero.max_health, guid)
            self.assertEqual(hero.mana, hero.max_mana, guid)

    def test_growth_uses_the_new_level_and_the_accepted_factor(self):
        row = ECONOMY['heroes']['1001']
        model = HeroAttributes.from_row(row, 1, ECONOMY['constants']['attr_codes'])
        self.assertEqual(growth_factor(2), 0.72)
        self.assertEqual(growth_factor(3), 0.755)
        changes = model.grow(2)
        self.assertEqual([change['attr'] for change in changes],
                         ['atk_damage', 'atk_speed', 'max_health', 'max_mana',
                          'phy_armor', 'mgc_resist', 'health_regen', 'mana_regen'])
        self.assertEqual(model.effective('atk_damage'), 106.48)
        self.assertEqual(model.effective('atk_speed'), 1.0056800000000001)
        self.assertEqual(model.effective('max_health'), 2322.88)
        self.assertEqual(model.effective('max_mana'), 362.4)
        model.grow(3)
        self.assertEqual(model.effective('atk_damage'), 113.275)
        self.assertEqual(model.effective('max_health'), 2514.65)

    def test_attribute_type_parsing_matches_the_source(self):
        self.assertEqual(parse_attr_type('atk_speed_pct'), ('atk_speed', 'pct'))
        self.assertEqual(parse_attr_type('max_health'), ('max_health', 'org'))
        self.assertEqual(parse_attr_type('x_val'), ('x', 'val'))

    def test_inconsistent_state_is_still_rejected(self):
        engine, context, target = fixture()
        hero = context.caster
        for name, value in (('level', 2), ('attack_damage', 101), ('attack_speed', 1.2),
                            ('max_health', 2200.0)):
            engine, context, target = fixture()
            setattr(context.caster, name, value)
            with self.subTest(name=name), self.assertRaises(UnsupportedCombat):
                engine.apply_direct_damage(context, target, 100)
            self.assertEqual(target.health, 1226)


class SalaryTests(unittest.TestCase):
    def test_nothing_is_paid_before_the_first_change_point(self):
        start, combat, session, hall = economy_session()
        rows = drive(start, session, hall, 38000)
        self.assertNotIn(366, opcodes(rows))
        self.assertEqual({row[1][0][1] for row in rows if row[-1] == 235}, {30000})
        self.assertEqual({hero.gold for hero in combat.heroes.values()}, {300})
        rows = frames_of(start, session, hall, 38999)
        self.assertNotIn(366, opcodes(rows))
        self.assertEqual({hero.gold for hero in combat.heroes.values()}, {300})
        self.assertEqual(combat.economy.salary_phases, 0)

    def test_first_payout_is_three_gold_at_39000(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 38000)
        rows = frames_of(start, session, hall, 39000)
        self.assertIn(366, opcodes(rows))
        self.assertEqual({hero.gold for hero in combat.heroes.values()}, {303.0})
        sync = [row for row in rows if row[-1] == 235]
        self.assertEqual(len(sync), 1)
        self.assertEqual([entry[:2] for entry in sync[0][1]],
                         [[11, 30300], [12, 30300], [13, 30300], [14, 30300], [15, 30300],
                          [16, 30300], [17, 30300], [18, 30300], [19, 30300], [20, 30300]])
        self.assertEqual(combat.economy.gold_per_msec, 0.003)

    def test_gold_rate_switches_after_the_480s_change_point(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 480000)
        hero = combat.heroes[11]
        payouts = (480000 - 39000) // 1000 + 1
        self.assertEqual(hero.gold, 300 + 3 * payouts)
        rows = frames_of(start, session, hall, 481000)
        self.assertEqual(hero.gold, 300 + 3 * payouts + 4)
        self.assertEqual(combat.economy.gold_per_msec, 0.004)
        self.assertIn(366, opcodes(rows))

    def test_every_hero_is_paid_including_dead_and_computer(self):
        start, combat, session, hall = economy_session()
        combat.heroes[12].is_dead = True
        combat.heroes[13].is_dead = True
        drive(start, session, hall, 45000)
        self.assertEqual(len(combat.heroes), 10)
        self.assertEqual({hero.gold for hero in combat.heroes.values()}, {321.0})
        self.assertEqual({hero.total_gold for hero in combat.heroes.values()}, {321.0})

    def test_a_stall_pays_the_accumulated_delta_once(self):
        start, combat, session, hall = economy_session()
        frames_of(start, session, hall, 66)
        rows = frames_of(start, session, hall, 60000)
        self.assertEqual(combat.economy.salary_phases, 1)
        self.assertEqual(opcodes(rows).count(366), 1)
        self.assertEqual(opcodes(rows).count(235), 1)
        # The 1000 ms phase resets to 0 without carrying the remainder, exactly as
        # the source accumulator does, so the lump pays 59733 ms rather than 60000.
        self.assertAlmostEqual(combat.heroes[11].gold, 300 + 3 * 59.733, places=9)

    def test_salary_stops_at_over(self):
        start, combat, session, hall = economy_session()
        start.update(session, hall, 428000)
        start.receive(msgpack_frame(11, 1, 511), session, hall)
        start.update(session, hall, 434000)
        self.assertTrue(start.match_end.is_gameover)
        frozen = {guid: (hero.gold, hero.exp, hero.level) for guid, hero in combat.heroes.items()}
        phases = combat.economy.salary_phases
        rows = start.update(session, hall, 436000)
        self.assertEqual(rows, [])
        self.assertEqual({guid: (hero.gold, hero.exp, hero.level)
                          for guid, hero in combat.heroes.items()}, frozen)
        self.assertEqual(combat.economy.salary_phases, phases)


def msgpack_frame(guid, action, opcode):
    from server.combat_gateway.tests.test_phase7f2_attack import request
    return request(guid, action, opcode)


class ExpTests(unittest.TestCase):
    def test_exp_rate_change_points(self):
        start, combat, session, hall = economy_session()
        expected = ((39000, 3.0), (61000, 4.0), (241000, 5.0), (361000, 6.0))
        previous = 38000
        for tick, rate in expected:
            rows = drive(start, session, hall, tick) if previous == 38000 else frames_of(
                start, session, hall, tick)
            previous = tick
            self.assertIn(366, opcodes(rows), tick)
            self.assertEqual(combat.economy.exp_per_msec, rate / 1000.0, tick)
            hero = combat.heroes[11]
            self.assertGreaterEqual(hero.total_exp, 0)

    def test_one_366_per_payout_and_no_salary_258(self):
        start, combat, session, hall = economy_session()
        rows = drive(start, session, hall, 45000)
        self.assertEqual(opcodes(rows).count(366), 7)
        self.assertNotIn(258, opcodes(rows))
        self.assertEqual(combat.economy.salary_exp_phases, 7)

    def test_366_carries_unit_refs_and_float_arrays(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 38000)
        rows = frames_of(start, session, hall, 39000)
        row = next(row for row in rows if row[-1] == 366)
        refs, current, totals = row[0], row[1], row[2]
        self.assertEqual(len(refs), 10)
        self.assertTrue(all(isinstance(ref, msgpack.ExtType) and ref.code == 43 for ref in refs))
        self.assertEqual([ref.data for ref in refs], [str(guid).encode() for guid in combat.heroes])
        self.assertEqual(current, [3.0] * 10)
        self.assertEqual(totals, [3.0] * 10)

    def test_kill_exp_is_independent_of_salary(self):
        engine, context, target = fixture()
        engine.economy.add_unit_exp(context.caster, 52)
        self.assertEqual((context.caster.exp, context.caster.total_exp), (52, 52))
        engine.economy.add_unit_exp(context.caster, 52)
        self.assertEqual((context.caster.exp, context.caster.total_exp), (104, 104))


class LevelTests(unittest.TestCase):
    def test_level_two_at_89000_and_level_three_at_161000(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        drive(start, session, hall, 88000)
        self.assertEqual((hero.level, hero.exp), (1, 178.0))
        rows = frames_of(start, session, hall, 89000)
        self.assertEqual((hero.level, hero.exp), (2, 2.0))
        self.assertIn(262, opcodes(rows))
        drive(start, session, hall, 160000)
        self.assertEqual((hero.level, hero.exp), (2, 286.0))
        rows = drive(start, session, hall, 161000)
        self.assertEqual((hero.level, hero.exp), (3, 0.0))
        self.assertIn(262, opcodes(rows))

    def test_multi_level_grant_applies_each_level(self):
        engine, context, target = fixture()
        engine.economy.add_unit_exp(context.caster, 500)
        self.assertEqual((context.caster.level, context.caster.exp), (3, 30))
        self.assertEqual(context.caster.attributes.level, 3)
        self.assertEqual(context.caster.max_health, 2514.65)

    def test_max_level_clamps_at_eighteen_with_the_source_quirk(self):
        engine, context, target = fixture()
        engine.economy.add_unit_exp(context.caster, 10 ** 6)
        self.assertEqual(context.caster.level, 18)
        self.assertEqual(context.caster.exp, 2050)
        before = (context.caster.level, context.caster.exp, context.caster.total_exp)
        engine.economy.add_unit_exp(context.caster, 500)
        self.assertEqual((context.caster.level, context.caster.exp, context.caster.total_exp), before)

    def test_lock_exp_blocks_growth(self):
        engine, context, target = fixture()
        context.caster.lock_exp = True
        engine.economy.add_unit_exp(context.caster, 500)
        self.assertEqual((context.caster.level, context.caster.exp), (1, 0))

    def test_average_levels_track_both_factions(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 89000)
        self.assertEqual(combat.economy.hero_average_level, 2.0)
        self.assertEqual(combat.economy.hero_average_level_f1, 2.0)
        self.assertEqual(combat.economy.hero_average_level_f2, 2.0)
        self.assertEqual({hero.level for hero in combat.heroes.values()}, {2})

    def test_growth_reaches_every_configured_hero(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 89000)
        for guid, hero in combat.heroes.items():
            self.assertEqual(hero.level, 2, guid)
            row = ECONOMY['heroes'][str(hero.unit_id)]
            expected = HeroAttributes.from_row(row, 2, ECONOMY['constants']['attr_codes'])
            self.assertEqual(hero.attack_damage, expected.effective('atk_damage'), guid)
            self.assertEqual(hero.max_health, expected.effective('max_health'), guid)


class NotifyTests(unittest.TestCase):
    def test_262_payload_shape(self):
        engine, context, target = fixture()
        hero = context.caster
        engine.economy.add_unit_exp(hero, 200)
        row = [unpack(frame) for name, frame in engine.events if name == 'NotifyUnitLevel'][-1]
        self.assertEqual(row[0], 11)
        self.assertEqual(row[1], 2)
        self.assertEqual(row[2], 0)
        self.assertEqual(row[3], 20)
        # notify_frame packs floats with use_single_float, so the wire value is
        # the float32 rounding of the authoritative value.
        self.assertEqual(row[4], wire(hero.health))
        self.assertEqual(row[5], wire(hero.max_health))
        self.assertEqual(row[6], wire(hero.mana))
        self.assertEqual(len(row), 8)
        self.assertEqual(row[-1], 262)

    def test_max_health_and_mana_notifications(self):
        engine, context, target = fixture()
        hero = context.caster
        health_before = hero.health
        engine.economy.add_unit_exp(hero, 200)
        names = [name for name, _ in engine.events]
        self.assertEqual(names.count('NotifyUnitHealth'), 1)
        self.assertEqual(names.count('NotifyUnitMana'), 1)
        health = next(unpack(frame) for name, frame in engine.events
                      if name == 'NotifyUnitHealth')
        self.assertEqual(health, [unit_ref(11), wire(health_before + (2322.88 - 2140.0)), 255])
        mana = next(unpack(frame) for name, frame in engine.events
                    if name == 'NotifyUnitMana')
        self.assertEqual(mana, [unit_ref(11), wire(330.0 + (362.4 - 330.0)), 256])

    def test_one_combined_261_per_frame(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 88000)
        rows = frames_of(start, session, hall, 89000)
        combined = [row for row in rows if row[-1] == 261]
        self.assertEqual(len(combined), 1)
        payload = combined[0][0]
        self.assertEqual([entry[0] for entry in payload], sorted(combat.heroes))
        codes = {code for _, mods in payload for code, _ in mods}
        self.assertEqual(codes, {1, 3, 6, 7, 8, 9, 10, 11})
        self.assertEqual(combat.economy.mod_frames, 1)

    def test_92_is_recipient_scoped_to_the_owner_only(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 88000)
        start.update(session, hall, 89000)
        cursor, events = combat.events_since(0)
        spell = [(audience, name) for audience, name, _ in events if name == 'NotifySpellLvState']
        self.assertEqual(spell, [(('RECIPIENT', 11), 'NotifySpellLvState')])
        self.assertEqual(combat.economy.hero_average_level, 2.0)
        payload = [unpack(frame) for audience, name, frame in events
                   if name == 'NotifySpellLvState'][0]
        self.assertEqual(payload[0], unit_ref(11))
        self.assertEqual(payload[1], {'spl1': 0, 'spl2': 0, 'spl4': 0})
        self.assertEqual(payload[2], ['spl1', 'spl2'])
        self.assertEqual(payload[-1], 92)

    def test_spell_state_starts_from_the_source_slots(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        self.assertEqual(hero.spell_point, 1)
        self.assertEqual(hero.spell_lv_dict, {'spl1': 0, 'spl2': 0, 'spl4': 0})
        self.assertEqual(hero.spell_up_lv, {'spl1': 1, 'spl2': 1, 'spl4': 4})
        self.assertEqual(hero.spell_need_upgrade, ['spl1', 'spl2'])
        drive(start, session, hall, 161000)
        self.assertEqual(hero.spell_point, 3)
        self.assertEqual(hero.spell_need_upgrade, ['spl1', 'spl2'])

    def test_no_recipient_event_leaks_into_a_faction_drain(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 89000)
        cursor, events = combat.frames_since(0)
        self.assertNotIn('NotifySpellLvState', [name for name, _ in events])


class CombatAfterLevelTests(unittest.TestCase):
    def test_organic_kill_at_level_two_and_three(self):
        for level, attack_damage, cooldown in ((2, 106.48, 994), (3, 113.275, 989)):
            engine, hero, target, movement = attack_fixture()
            engine.economy.add_unit_exp(hero, 180 if level == 2 else 470)
            self.assertEqual(hero.level, level)
            self.assertEqual(hero.attack_damage, attack_damage)
            self.assertEqual(hero.attack_speed,
                             HeroAttributes.from_row(ECONOMY['heroes']['1001'], level,
                                                     ECONOMY['constants']['attr_codes'])
                             .effective('atk_speed'))
            before_exp = hero.exp
            cast = start_attack(engine, target, movement)
            self.assertEqual(cast.cooldown, cooldown)
            self.assertEqual(cast.rate, timing(hero.attack_speed, cast.index)[1])
            self.assertEqual((engine.tick, engine.attacks.cooldowns[11]),
                             (66, 66 + cooldown))
            for tick in range(132, 30000, 66):
                engine.advance(tick)
                if target.is_dead:
                    break
            self.assertTrue(target.is_dead)
            self.assertEqual(len(engine.deaths), 1)
            self.assertEqual(engine.deaths[0]['exp_ratio'], 1.0)
            self.assertEqual(engine.heroes[11].gold, 338)
            self.assertEqual(engine.heroes[11].exp, before_exp + 52)

    def test_attack_speed_change_rescales_a_pending_cooldown(self):
        engine, hero, target, movement = attack_fixture()
        start_attack(engine, target, movement)
        self.assertEqual(engine.attacks.cooldowns[11], 66 + 999)
        engine.advance(400)
        left = engine.attacks.left_cooldown(11)
        self.assertEqual(left, 66 + 999 - 400)
        engine.economy.add_unit_exp(hero, 180)
        new_speed = hero.attack_speed
        expected = left * (1000 / new_speed) / (1000 / 1.0010000000000001)
        self.assertAlmostEqual(engine.attacks.cooldowns[11] - 400, expected, places=9)

    def test_old_fail_closed_limits_remain(self):
        engine, context, target = fixture()
        engine.heroes[12].support_equipment = True
        with self.assertRaises(UnsupportedCombat):
            engine.apply_direct_damage(context, target, 100)
        engine, context, target = fixture()
        engine.exp_soldier_pool[1] = 1
        with self.assertRaises(UnsupportedCombat):
            engine.apply_direct_damage(context, target, 100)


class RegenTests(unittest.TestCase):
    def test_first_regen_phase_fires_at_800ms_with_534(self):
        start, combat, session, hall = economy_session()
        seen = {}
        for frame in range(1, 16):
            start.update(session, hall, frame * 1000 // GRID)
            seen[frame] = dict(combat.runtime.phase_counts)
        self.assertEqual(seen[11]['p500_3'], 0)
        self.assertEqual(seen[12]['p500_3'], 1)

    def test_partial_health_uses_delta_over_5000(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        hero.health = 1000.0
        drive(start, session, hall, 800)
        self.assertAlmostEqual(hero.health, 1000.0 + 27.0 * 534 / 5000.0, places=9)

    def test_full_health_and_dead_are_skipped(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        hero.health = hero.max_health
        combat.heroes[12].health = 100.0
        combat.heroes[12].is_dead = True
        drive(start, session, hall, 800)
        self.assertEqual(hero.health, hero.max_health)
        self.assertEqual(combat.heroes[12].health, 100.0)

    def test_near_cap_is_clamped(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        hero.health = hero.max_health - 1.0
        drive(start, session, hall, 800)
        self.assertEqual(hero.health, hero.max_health)

    def test_death_energy_caps_regen(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        hero.health = 1000.0
        hero.death_energy = 100.0
        drive(start, session, hall, 800)
        self.assertEqual(hero.health, 1000.0 + 27.0 * 534 / 5000.0)
        hero.health = hero.max_health - 100.0 - 1.0
        drive(start, session, hall, 1600)
        self.assertEqual(hero.health, hero.max_health - 100.0)

    def test_mana_and_energy_regenerate(self):
        start, combat, session, hall = economy_session()
        mana_hero = combat.heroes[12]
        energy_hero = combat.heroes[15]
        mana_hero.mana = 10.0
        energy_hero.resource = 10.0
        drive(start, session, hall, 800)
        self.assertAlmostEqual(mana_hero.mana, 10.0 + 20.0 * 534 / 5000.0, places=9)
        self.assertAlmostEqual(energy_hero.resource, 10.0 + 50.0 * 534 / 5000.0, places=9)
        self.assertEqual(combat.heroes[11].mana, combat.heroes[11].max_mana)

    def test_no_resource_bar_is_untouched(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        self.assertEqual(hero.res_type, 0)
        drive(start, session, hall, 800)
        self.assertEqual((hero.resource, hero.max_res), (0.0, 0.0))

    def test_regen_emits_no_notifications(self):
        start, combat, session, hall = economy_session()
        combat.heroes[11].health = 1000.0
        combat.heroes[12].mana = 10.0
        rows = drive(start, session, hall, 3000)
        for opcode in (255, 256, 257):
            self.assertNotIn(opcode, opcodes(rows))

    def test_regen_does_not_apply_after_over(self):
        start, combat, session, hall = economy_session()
        hero = combat.heroes[11]
        hero.health = 1000.0
        start.update(session, hall, 428000)
        start.receive(msgpack_frame(11, 1, 511), session, hall)
        start.update(session, hall, 434000)
        frozen = hero.health
        start.update(session, hall, 436000)
        self.assertEqual(hero.health, frozen)


class LifecycleTests(unittest.TestCase):
    def test_requeue_creates_a_fresh_economy(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 45000)
        self.assertEqual(combat.economy.salary_phases, 7)
        self.assertEqual(combat.economy.gold_points, [480000])
        fresh, combat2, session2, hall2 = economy_session()
        self.assertEqual(combat2.economy.salary_phases, 0)
        self.assertEqual(combat2.economy.gold_points, [38000, 480000])
        self.assertEqual(combat2.economy.exp_points,
                         [38000, 60000, 240000, 360000, 600000])
        self.assertEqual(combat2.heroes[11].gold, 300)
        self.assertIsNot(combat.economy, combat2.economy)

    def test_two_drivers_do_not_double_pay(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 38999)
        start.update(session, hall, 39000)
        gold = combat.heroes[11].gold
        phases = combat.economy.salary_phases
        self.assertEqual(start.update(session, hall, 39000), [])
        self.assertEqual((combat.heroes[11].gold, combat.economy.salary_phases), (gold, phases))

    def test_surrender_emits_no_duplicate_end_frames(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 45000)
        start.update(session, hall, 428000)
        start.receive(msgpack_frame(11, 1, 511), session, hall)
        rows = frames_of(start, session, hall, 434000)
        end = start.match_end
        self.assertTrue(end.is_gameover)
        rows += frames_of(start, session, hall, 437000)
        self.assertEqual(end.shutdown_count, 1)
        for opcode in (236, 237, 230):
            self.assertEqual(opcodes(rows).count(opcode), 1, opcode)


if __name__ == '__main__':
    unittest.main()
