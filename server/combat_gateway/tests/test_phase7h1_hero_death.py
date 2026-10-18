"""Phase 7H-1: hero death, hero-kill rewards and respawn.

New tests only. No accepted test file is edited. Expectations are derived from the
pinned recovered tables (``hero_death_data.json``) and independently decoded packets,
never from implementation helper return values.
"""
from copy import deepcopy
import json
from pathlib import Path
import struct
import threading
import unittest

from server.combat_gateway import hero_lifecycle
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import (CombatDamage, HeroState, UnsupportedCombat)
from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.match_runtime import MatchRuntime
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway.tests.test_movement import moving_session
from server.combat_gateway.tests.test_phase7f1_damage import fixture, packets
from server.combat_gateway.tests.test_selection_accept import unpack

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7h1-hero-death-respawn'
GRID = 15
import importlib.util

_spec = importlib.util.spec_from_file_location('hero_death_oracle', PHASE / 'hero_death_oracle.py')
ORACLE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ORACLE)
VICTIM = 16
KILL_TICK = 500


def wire(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


class StubLifecycle:
    """Stand-in for the building lifecycle: the reborn phase needs no lifecycle work."""

    def __init__(self):
        self.calls = []

    def advance(self, total_tick, heroes):
        self.calls.append((total_tick, [row['guid'] for row in heroes]))

    def events_since(self, cursor):
        return cursor, []

    def close(self):
        pass


def hero_rows(victim_position=(520., 498.), *, ally_near=False, extra_human=None):
    rows = []
    for index in range(10):
        guid = 11 + index
        faction = 1 if index < 5 else 2
        if guid == 11:
            x, z = 0., -10.
        elif guid == VICTIM:
            x, z = victim_position
        elif guid == 12 and ally_near:
            x, z = victim_position[0] - 30., victim_position[1]
        elif faction == 1:
            x, z = -500., -500.
        else:
            x, z = 520., 470.
        rows.append(dict(guid=guid, unit_id=1001, actor_guid=index + 1, faction=faction, x=x, z=z))
    humans = {11} | set(extra_human or ())
    return rows, humans


def engine_fixture(*, victim_position=(520., 498.), ally_near=False, extra_human=None,
                   origin=0):
    rows, humans = hero_rows(victim_position, ally_near=ally_near, extra_human=extra_human)
    engine = CombatDamage(rows, humans, RuntimeGuids())
    lifecycle = StubLifecycle()
    runtime = MatchRuntime(engine, origin, lifecycle=lifecycle, gold_rows=engine.gold_rows())
    engine.runtime = runtime
    return engine, runtime, lifecycle


def drive(runtime, until, step=66):
    for now in range(0, until + 1, step):
        runtime.advance_to(now)


def journal_rows(runtime):
    return [(scope, name, unpack(frame)) for _, scope, name, frame in runtime.journal]


def opcodes(runtime):
    return [row[2][-1] for row in journal_rows(runtime)]


def named(runtime, name):
    return [row[2] for row in journal_rows(runtime) if row[1] == name]


def kill(engine, victim=VICTIM, base=None):
    context = engine.context(11)
    target = engine.hero_victim(victim)
    return engine.apply_hero_damage(context, target, int(target.health) if base is None else base)


class DerivationTests(unittest.TestCase):
    def test_tables_come_from_the_phase_derivation(self):
        data = json.loads((PHASE / 'hero_death_data.json').read_text())
        self.assertEqual(data, json.loads(
            (ROOT / 'server/combat_gateway/hero_death_data.json').read_text()))
        self.assertEqual(data['respawn']['rows']['1'], dict(reborn_ms=8000, kill_exp=36))
        self.assertEqual(data['respawn']['rows']['2'], dict(reborn_ms=10000, kill_exp=58))
        self.assertEqual(data['bounty']['rows'][0]['death_count_bonus'], 200)
        self.assertEqual(data['bounty']['rows'][0]['death_assist_bonus'], 100)
        self.assertEqual(data['bounty']['max_shangjin'], 1000)
        self.assertEqual(data['kill_weight']['1'], 0.0)
        self.assertEqual(data['level_diff']['0'], 1.0)
        self.assertEqual(data['level_diff']['-2'], 1.2)
        self.assertEqual(data['wells']['2'], dict(x=501.0, z=500.01, unit_id=4076))
        self.assertEqual(data['constants']['opcodes'],
                         dict(NotifyUnitReborn=247, NotifyUnitDie=248, NotifyDelUnit=249,
                              NotifyRegisterUnitReborn=251, NotifyUIKillHeroEvent=461))

    def test_reborn_time_matches_the_source_curve(self):
        # Before 300 s the ratio is 0, so the table value is the whole countdown.
        self.assertEqual(hero_lifecycle.reborn_time_ms(1, 0), 8000)
        self.assertEqual(hero_lifecycle.reborn_time_ms(1, 299999), 8000)
        self.assertEqual(hero_lifecycle.reborn_time_ms(2, 0), 10000)
        # (300 - 300) // 30 * 0.01 == 0 at the first change point.
        self.assertEqual(hero_lifecycle.reborn_time_ms(1, 300000), 8000)
        # (330 - 300) // 30 * 0.01 == 0.01 -> int(8000 * 1.01) == 8080.
        self.assertEqual(hero_lifecycle.reborn_time_ms(1, 330000), 8080)
        # (900 - 300) // 30 * 0.01 == 0.2 -> int(8000 * 1.2) == 9600.
        self.assertEqual(hero_lifecycle.reborn_time_ms(1, 900000), 9600)
        # The late curve caps the ratio at 0.5 and the countdown at 70 s.
        self.assertEqual(hero_lifecycle.reborn_time_ms(18, 3600000), 60000)
        self.assertEqual(hero_lifecycle.reborn_time_ms(18, 9000000), 60000)

    def test_bounty_and_share_branch_for_a_fresh_victim(self):
        engine, _, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        value = hero_lifecycle.hero_kill_gold(victim)
        self.assertEqual((value['row_kind'], value['row_index'], value['kill_gold']), ('death', 0, 200))
        self.assertEqual((value['farm_bonus'], value['assist_gold']), (0, 100))
        self.assertEqual(hero_lifecycle.share_ratios(0), (1.0, 1.0, 1.0))
        self.assertEqual(hero_lifecycle.kill_weight(0), 0.0)
        self.assertEqual(hero_lifecycle.level_diff_exp_ratio(1, 1), 1.0)
        self.assertEqual(hero_lifecycle.level_diff_exp_ratio(3, 1), 0.8)


class HeroDeathTests(unittest.TestCase):
    def test_lethal_damage_settles_once_with_the_source_notification_order(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        self.assertEqual((victim.health, victim.max_health, victim.level), (2140., 2140., 1))
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 1200)
        self.assertEqual(opcodes(runtime)[:5], [253, 258, 461, 248, 251])
        self.assertEqual([row[1] for row in journal_rows(runtime)[:5]],
                         ['NotifyDamage', 'NotifyUnitExp', 'NotifyUIKillHeroEvent',
                          'NotifyUnitDie', 'NotifyRegisterUnitReborn'])
        self.assertEqual(len(named(runtime, 'NotifyUnitDie')), 1)
        self.assertEqual(len(named(runtime, 'NotifyUIKillHeroEvent')), 1)
        self.assertEqual(len(named(runtime, 'NotifyRegisterUnitReborn')), 1)

    def test_dead_state_health_floor_and_attribution(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 1200)
        self.assertEqual((victim.health, victim.is_dead, victim.status), (0., True, 1))
        self.assertEqual(victim.last_death_position, (520., 498.))
        self.assertEqual(victim.death_tick, victim.last_death_tick)
        self.assertEqual(engine.deaths[0]['victim_kind'], 'hero')
        die = named(runtime, 'NotifyUnitDie')[0]
        self.assertEqual(die[0], unit_ref(11))
        self.assertEqual(die[1], unit_ref(VICTIM))
        self.assertEqual(die[2], False)
        self.assertEqual(die[9], 248)
        banner = named(runtime, 'NotifyUIKillHeroEvent')[0]
        self.assertEqual(banner[:3], [11, VICTIM, []])
        # ``RecordKillHeroCount``: FIRST_BLOOD, then the ``for ... else`` SINGLE_KILL for an
        # empty hero assist list, then FACTION_FIRST_BLOOD for the faction's first kill.
        kill_event = hero_lifecycle.CONSTANTS['kill_event']
        self.assertEqual(banner[3]['event'], [kill_event['FIRST_BLOOD'], kill_event['SINGLE_KILL'],
                                              kill_event['FACTION_FIRST_BLOOD']])
        self.assertEqual(banner[3]['event'], [16, 31, 19])
        self.assertEqual(engine.faction_first_blood, [1])
        self.assertEqual(banner[3]['11'], [1, 0, 0])
        self.assertEqual(banner[3]['16'], [0, 1, 0])
        self.assertEqual(banner[3]['vs'], {1: 1, 2: 0})
        self.assertEqual(banner[3]['cur_kill_count'], 1)
        self.assertEqual(banner[3]['victim_cur_death_count'], 1)
        self.assertEqual(banner[3]['victim_left_shangjin'], 0)

    def test_reward_amounts_are_the_independently_derived_values(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 1200)
        hero = engine.heroes[11]
        # 200 death bounty + 60 first blood, and int(36 * 1.0 + 0 * 0.0) EXP.
        self.assertEqual((hero.gold, hero.total_gold, hero.exp, hero.total_exp), (560, 560, 36, 36))
        self.assertEqual((hero.kill_count, hero.cur_kill_count, hero.kill_any_unit_cnt), (1, 1, 1))
        self.assertEqual((victim.death_count, victim.cur_death_count, victim.last_kill_count), (1, 1, 0))
        self.assertEqual((victim.cur_shangjin_gold, victim.cur_enemy_shangjin_gold), (0, 0))
        death = engine.deaths[0]
        self.assertEqual((death['gold'], death['exp'], death['first_blood']), (260, 36, 60))
        self.assertEqual((death['bounty_row'], death['bounty_kind'], death['farm_bonus']),
                         (0, 'death', 0))
        self.assertEqual(named(runtime, 'NotifyUnitExp')[0][1:3], [36, 36])

    def test_non_lethal_damage_does_not_settle(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        result = kill(engine, base=500)
        self.assertTrue(result['applied'])
        self.assertEqual((victim.health, victim.is_dead), (1640., False))
        drive(runtime, 1200)
        self.assertEqual([row[1] for row in journal_rows(runtime) if row[1] != 'NotifyTickTimeSync'],
                         ['NotifyDamageList'])
        self.assertFalse(engine.deaths)
        self.assertFalse(engine.reborn)
        self.assertTrue(engine.is_first_blood)

    def test_hero_entity_is_retained_not_deleted(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 1200)
        self.assertIs(engine.heroes[VICTIM], victim)
        self.assertEqual(engine.deaths[0]['reborn_ms'], 8000)
        self.assertIn(VICTIM, engine.reborn)
        self.assertGreater(engine.reborn[VICTIM], 0)
        self.assertEqual(engine.pending_delete, [])
        self.assertEqual(len(named(runtime, 'NotifyDelUnit')), 1)
        self.assertEqual(named(runtime, 'NotifyDelUnit')[0], [unit_ref(VICTIM), 249])
        self.assertEqual(engine.units, {})

    def test_soldier_death_contract_is_untouched(self):
        engine, context, target = fixture()
        cursor = len(engine.events)
        engine.schedule_damage('kill', 66, context, target, 1226)
        engine.advance(66)
        self.assertEqual([row[1] for row in engine.events_since(cursor)[1]],
                         ['NotifyDamage', 'NotifyUnitExp', 'NotifyUnitDie'])
        self.assertNotIn('victim_kind', engine.deaths[0])
        self.assertFalse(engine.reborn)
        self.assertEqual((engine.heroes[11].gold, engine.heroes[11].exp), (338, 52))
        engine.advance(132)
        self.assertEqual(engine.events_since(cursor)[1][-1][1], 'NotifyDelUnit')

    def test_repeat_hero_kill_is_refused_before_settlement(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 12000)
        self.assertFalse(victim.is_dead)
        self.assertEqual(victim.health, 2140.)
        before = (engine.heroes[11].gold, engine.heroes[11].exp, len(engine.deaths),
                  len(engine.reborn), victim.health)
        with self.assertRaises(UnsupportedCombat):
            kill(engine)
        self.assertEqual(before, (engine.heroes[11].gold, engine.heroes[11].exp,
                                  len(engine.deaths), len(engine.reborn), victim.health))

    def test_scheduled_repeat_hero_kill_is_recorded_as_rejected(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        engine.schedule_hero_damage('again', 20000, engine.context(11), victim, 2140)
        drive(runtime, 22000)
        self.assertEqual(engine.results[0]['applied'], True)
        self.assertEqual(engine.results[1], dict(event_id='again', applied=False, rejected=True,
                                                 reason='repeat hero kill unsupported'))
        self.assertEqual(len(engine.deaths), 1)

    def test_unsupported_victims_are_refused_without_mutation(self):
        engine, _, _ = engine_fixture()
        context = engine.context(11)
        with self.assertRaises(UnsupportedCombat):
            engine.hero_victim(99)
        with self.assertRaises(UnsupportedCombat):
            engine.apply_hero_damage(context, engine.hero_victim(12), 2140)
        with self.assertRaises(UnsupportedCombat):
            engine.apply_hero_damage(context, engine.heroes[11], 2140)
        with self.assertRaises(UnsupportedCombat):
            engine.apply_hero_damage(context, engine.hero_victim(VICTIM), 2140, damage_type=1)
        for base in (0, -1, 2 ** 31, 1.5, True):
            with self.assertRaises(UnsupportedCombat):
                engine.apply_hero_damage(context, engine.hero_victim(VICTIM), base)
        self.assertEqual(engine.heroes[VICTIM].health, 2140.)
        self.assertFalse(engine.deaths)

    def test_immunity_and_space_refusals(self):
        for attribute, value, reason in (('invincible', True, 'invincible'),
                                         ('immune_damage', True, 'immune_damage')):
            engine, _, _ = engine_fixture()
            victim = engine.hero_victim(VICTIM)
            setattr(victim, attribute, value)
            self.assertEqual(kill(engine), dict(applied=False, reason=reason))
            self.assertEqual(victim.health, 2140.)
        engine, _, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        victim.immune_health_pct = 0.5
        with self.assertRaises(UnsupportedCombat):
            kill(engine)
        engine, _, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        victim.in_different_space = 1
        self.assertEqual(kill(engine), dict(applied=False, reason='different_space'))
        engine, _, _ = engine_fixture()
        engine.hero_victim(VICTIM).layer = 1
        with self.assertRaises(UnsupportedCombat):
            kill(engine)

    def test_game_over_refuses_before_settlement(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.game_over = True
        self.assertEqual(kill(engine), dict(applied=False, reason='game_over'))
        self.assertEqual(victim.health, 2140.)
        engine.is_no_die = True
        engine.game_over = False
        self.assertEqual(kill(engine), dict(applied=False, reason='is_no_die'))

    def test_assist_in_window_is_refused_before_settlement(self):
        engine, _, _ = engine_fixture(extra_human={12})
        victim = engine.hero_victim(VICTIM)
        helper = engine.context(12)
        self.assertTrue(engine.apply_hero_damage(helper, victim, 100)['applied'])
        with self.assertRaises(UnsupportedCombat):
            kill(engine)
        self.assertEqual((victim.health, victim.is_dead), (2040., False))
        self.assertTrue(engine.is_first_blood)
        self.assertFalse(engine.reborn)

    def test_nearby_ally_is_refused_before_settlement(self):
        engine, _, _ = engine_fixture(ally_near=True)
        victim = engine.hero_victim(VICTIM)
        with self.assertRaises(UnsupportedCombat):
            kill(engine)
        self.assertEqual(victim.health, 2140.)
        # The source radius is 103, so a 130-unit ally does not enter the share list.
        engine, _, _ = engine_fixture()
        engine.heroes[12].x, engine.heroes[12].z = 520. - 130., 498.
        victim = engine.hero_victim(VICTIM)
        self.assertTrue(kill(engine)['applied'])
        engine.advance(66)
        self.assertTrue(victim.is_dead)

    def test_settlement_without_salary_is_refused_before_mutation(self):
        # Review F10: source ``_GetDeathRecord`` pays nothing without
        # ``gaming_settlement_salary``; the bounded branch refuses instead of paying.
        engine, _, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.settlement_salary = False
        with self.assertRaises(UnsupportedCombat):
            kill(engine)
        self.assertEqual((victim.health, victim.is_dead), (2140., False))
        self.assertEqual((engine.heroes[11].gold, len(engine.deaths)), (300, 0))
        self.assertTrue(engine.is_first_blood)

    def test_dead_victim_refused(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 700)
        self.assertTrue(victim.is_dead)
        self.assertEqual(kill(engine, base=100), dict(applied=False, reason='already_dead'))


class HeroRespawnTests(unittest.TestCase):
    def _dead(self, **kwargs):
        engine, runtime, lifecycle = engine_fixture(**kwargs)
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 1200)
        self.assertTrue(victim.is_dead)
        return engine, runtime, lifecycle, victim

    def test_reborn_fires_on_the_first_phase_at_or_after_the_countdown(self):
        engine, runtime, _, victim = self._dead()
        # ``UpdateFrame_UnitReborn`` decrements every entry by the whole 500 ms phase
        # delta, including the phase in which the death happened, exactly as the source
        # does. The countdown therefore completes on a phase boundary at most one phase
        # before ``death_tick + 8000`` and never after it plus one phase.
        death_tick = engine.deaths[0]['tick']
        deadline = None
        for now in range(1200, 14000, 66):
            runtime.advance_to(now)
            if not engine.reborn:
                deadline = now
                break
        self.assertIsNotNone(deadline)
        self.assertGreaterEqual(deadline, death_tick + 8000 - 500)
        self.assertLessEqual(deadline, death_tick + 8000 + 500 + 66)
        self.assertFalse(victim.is_dead)

    def test_countdown_never_fires_with_a_phase_still_remaining(self):
        engine, runtime, _, victim = self._dead()
        seen = []
        for now in range(1200, 14000, 66):
            runtime.advance_to(now)
            if VICTIM in engine.reborn:
                seen.append(engine.reborn[VICTIM])
            elif seen:
                break
        self.assertTrue(seen)
        # The last observation before reborn has at most one phase of countdown left.
        # A phase delta is 500 ms plus the 15 Hz frame remainder, so 566 is the ceiling.
        self.assertLessEqual(seen[-1], 566)
        self.assertGreater(seen[-1], 0)
        self.assertLess(seen[0], 8000)
        self.assertEqual(seen, sorted(seen, reverse=True))
        steps = [before - after for before, after in zip(seen, seen[1:]) if before != after]
        self.assertTrue(steps)
        self.assertTrue(all(0 < step <= 566 for step in steps), steps)

    def test_catch_up_advance_produces_exactly_one_reborn(self):
        engine, runtime, _, victim = self._dead()
        runtime.advance_to(20000)
        self.assertEqual(len(named(runtime, 'NotifyUnitReborn')), 1)
        self.assertFalse(victim.is_dead)
        self.assertFalse(engine.reborn)

    def test_reborn_restores_source_state_and_position(self):
        engine, runtime, _, victim = self._dead()
        victim.health, victim.mana = 10., 5.
        drive(runtime, 12000)
        self.assertEqual((victim.health, victim.mana), (2140., 330.))
        self.assertEqual((victim.is_dead, victim.status), (False, 2))
        self.assertEqual((victim.x, victim.z), (501., 500.01))
        self.assertEqual((victim.orientation, victim.layer), (0., 0))
        self.assertEqual(victim.be_attacked, {})
        self.assertEqual(engine.reborn, {})
        payload = named(runtime, 'NotifyUnitReborn')[0]
        self.assertEqual(payload[0], unit_ref(VICTIM))
        self.assertEqual(payload[1], 501.)
        self.assertEqual(payload[2], wire(500.01))
        self.assertEqual(payload[3:6], [True, [True, True],
                                        {'is_dead': False, 'fake_dead': False}])
        self.assertEqual(payload[6], 2140.)
        self.assertEqual(payload[7], 247)

    def test_reborn_registration_carries_the_source_countdown(self):
        engine, runtime, _, victim = self._dead()
        payload = named(runtime, 'NotifyRegisterUnitReborn')[0]
        self.assertEqual(payload, [unit_ref(VICTIM), 8000, 251])
        self.assertEqual(engine.deaths[0]['reborn_ms'], 8000)
        engine2, runtime2, _ = engine_fixture()
        victim2 = engine2.hero_victim(VICTIM)
        victim2.level = 2
        victim2.attributes.grow(2)
        engine2.economy._sync_derived(victim2)
        engine2.schedule_hero_damage('kill', KILL_TICK, engine2.context(11), victim2, 2140)
        drive(runtime2, 1200)
        self.assertEqual(named(runtime2, 'NotifyRegisterUnitReborn')[0][1], 10000)
        # Level 2 kill EXP is 58 and the attacker is one level behind, so the
        # HeroLevelDiffExpProto ratio is 1.1: int(58 * 1.1) == 63.
        self.assertEqual(named(runtime2, 'NotifyUnitExp')[0][1:3], [63, 63])

    def test_dead_hero_still_earns_salary_and_levels_without_healing(self):
        engine, runtime, _, victim = self._dead()
        runtime.advance_to(5000)
        self.assertTrue(victim.is_dead)
        self.assertEqual(victim.health, 0.)
        gold = victim.gold
        runtime.advance_to(40000)
        self.assertGreater(victim.gold, gold)
        self.assertGreater(engine.heroes[11].gold, 300)
        # The 8 s countdown has long expired, so this hero is alive again with full HP.
        self.assertFalse(victim.is_dead)
        self.assertEqual(victim.health, victim.max_health)

    def test_dead_hero_keeps_zero_hp_until_the_countdown_expires(self):
        engine, runtime, _, victim = self._dead()
        victim.health = 0.
        runtime.advance_to(6000)
        self.assertTrue(victim.is_dead)
        self.assertEqual(victim.health, 0.)
        self.assertFalse(any(name == 'NotifyUnitHealth' for name, _ in
                             [(row[1], row[2]) for row in journal_rows(runtime)]))

    def test_over_freezes_the_reborn_timer(self):
        engine, runtime, _, victim = self._dead()
        remaining = engine.reborn[VICTIM]
        frozen = engine.tick
        engine.game_over = True
        drive(runtime, 20000)
        self.assertEqual(named(runtime, 'NotifyUnitReborn'), [])
        self.assertTrue(victim.is_dead)
        self.assertEqual(engine.reborn, {VICTIM: remaining})
        self.assertEqual(engine.tick, frozen)

    def test_fresh_match_carries_no_hero_lifecycle_state(self):
        engine, runtime, _ = engine_fixture()
        self.assertEqual(engine.reborn, {})
        self.assertTrue(engine.is_first_blood)
        self.assertEqual(engine.faction_first_blood, [])
        self.assertEqual((engine.faction_kill_info, engine.faction_die_info), ({1: 0, 2: 0}, {1: 0, 2: 0}))
        self.assertEqual(engine.reborn_frames, 0)
        self.assertEqual([h.kill_count for h in engine.heroes.values()], [0] * 10)


class ReplicationAndLifetimeTests(unittest.TestCase):
    def test_each_scope_sees_each_event_once(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 12000)
        scopes = {name: scope for scope, name, _ in journal_rows(runtime)}
        for name in ('NotifyDamage', 'NotifyUnitExp', 'NotifyUIKillHeroEvent',
                     'NotifyUnitDie', 'NotifyRegisterUnitReborn', 'NotifyDelUnit',
                     'NotifyUnitReborn'):
            self.assertEqual(scopes[name], ('ALL',), name)
        first, frames = runtime.drain(0, faction=1, unit_guid=11)
        self.assertEqual(len(frames), len(runtime.journal))
        second, again = runtime.drain(0, faction=1, unit_guid=11)
        self.assertEqual((first, frames), (second, again))
        cursor, later = runtime.drain(first, faction=1, unit_guid=11)
        self.assertEqual((cursor, later), (first, []))

    def test_two_sessions_do_not_duplicate_or_drop(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 12000)
        left = runtime.drain(0, faction=1, unit_guid=11)[1]
        right = runtime.drain(0, faction=2, unit_guid=16)[1]
        self.assertEqual(left, right)
        names = [name for name, _ in left]
        self.assertEqual(names.count('NotifyUnitDie'), 1)
        self.assertEqual(names.count('NotifyUnitReborn'), 1)

    def test_concurrent_drivers_settle_once(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        barrier = threading.Barrier(2)
        errors = []

        def run():
            try:
                barrier.wait()
                for now in range(0, 12001, 66):
                    runtime.advance_to(now)
            except Exception as error:  # pragma: no cover - reported below
                errors.append(error)

        threads = [threading.Thread(target=run) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertFalse(errors)
        self.assertEqual(len(named(runtime, 'NotifyUnitDie')), 1)
        self.assertEqual(len(named(runtime, 'NotifyUIKillHeroEvent')), 1)
        self.assertEqual(len(engine.deaths), 1)
        self.assertEqual(engine.heroes[11].gold, 560)

    def test_teardown_during_the_dead_window_leaves_no_orphan(self):
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim, 2140)
        drive(runtime, 2000)
        self.assertTrue(victim.is_dead)
        engine.close()
        self.assertTrue(engine.closed)
        self.assertEqual(engine.reborn, {})
        self.assertEqual(engine.deaths, [])
        with self.assertRaises(UnsupportedCombat):
            engine.reborn_phase(500)


class IndependentOracleTests(unittest.TestCase):
    """Compare the production engine against a separately written formula oracle."""

    def test_oracle_reads_the_same_derivation(self):
        self.assertEqual(ORACLE.SERVER_DATA, json.loads((PHASE / 'hero_death_data.json').read_text()))

    def test_solo_kill_reward_matches_the_oracle_for_several_levels(self):
        for victim_level in (1, 2, 3, 4):
            for attacker_level in (1, 2, 3):
                with self.subTest(victim_level=victim_level, attacker_level=attacker_level):
                    engine, runtime, _ = engine_fixture()
                    victim = engine.hero_victim(VICTIM)
                    attacker = engine.heroes[11]
                    if victim_level > 1:
                        victim.attributes.grow(victim_level)
                        victim.level = victim_level
                        engine.economy._sync_derived(victim)
                    if attacker_level > 1:
                        attacker.attributes.grow(attacker_level)
                        attacker.level = attacker_level
                        engine.economy._sync_derived(attacker)
                    engine.schedule_hero_damage('kill', KILL_TICK, engine.context(11), victim,
                                                int(victim.health))
                    drive(runtime, 1200)
                    gold, exp, bounty_gold, carried, ratio = ORACLE.solo_hero_kill(
                        victim_level, attacker_level)
                    death = engine.deaths[0]
                    self.assertEqual((death['gold'], death['exp']), (gold, exp))
                    self.assertEqual((death['bounty_row'], death['left_shangjin']), (0, carried))
                    self.assertEqual(death['exp_ratio'], ratio)
                    self.assertEqual((attacker.gold, attacker.total_exp), (300 + gold, exp))
                    self.assertEqual(named(runtime, 'NotifyRegisterUnitReborn')[0][1],
                                     ORACLE.reborn_ms(victim_level, engine.deaths[0]['tick']))

    def test_reborn_position_matches_the_oracle_well_table(self):
        engine, runtime, _, victim = HeroRespawnTests._dead(self)
        drive(runtime, 12000)
        self.assertEqual((victim.x, victim.z), ORACLE.well(2))


def salary_level_up_tick():
    """Runtime tick of the first salary frame that levels the human to 2 (no kill)."""
    engine, runtime, _ = engine_fixture()
    for now in range(0, 120001, 66):
        runtime.advance_to(now)
        if engine.heroes[11].level >= 2:
            return runtime.total_tick, engine, runtime
    raise AssertionError('no salary level-up within 120 s')


def frame_rows(runtime, frame_index):
    return [(name, unpack(frame)) for index, _, name, frame in runtime.journal
            if index == frame_index]


class CoincidentSalaryTests(unittest.TestCase):
    """Review F5/F6: hero death against the approved 7G-2B ordering policy.

    The approved reconstruction policy (7G-2B CONTINUATION §3) runs the combat block,
    including the death drain, before regen/salary, 235 and the combined 261 flush, and
    computes kill EXP from pre-salary levels.
    """

    def test_kill_in_a_salary_level_up_frame_settles_before_salary_and_235(self):
        tick, plain, plain_runtime = salary_level_up_tick()
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', tick, engine.context(11), victim, 2140)
        for now in range(0, 120001, 66):
            runtime.advance_to(now)
            if runtime.total_tick >= tick:
                break
        self.assertEqual(engine.deaths[0]['tick'], tick)
        frame = next(index for index, _, name, _ in runtime.journal
                     if name == 'NotifyUIKillHeroEvent')
        names = [name for name, _ in frame_rows(runtime, frame)]
        self.assertIn('NotifyTickTimeSync', names)
        order = [names.index(name) for name in ('NotifyDamage', 'NotifyUIKillHeroEvent',
                                                'NotifyUnitDie', 'NotifyRegisterUnitReborn',
                                                'NotifyTickTimeSync')]
        self.assertEqual(order, sorted(order))
        # Pre-salary levels: victim level 1 -> kill EXP 36 at ratio 1.0 and an 8000 ms
        # countdown. Post-salary levels would give 58 EXP and 10000 ms.
        death = engine.deaths[0]
        self.assertEqual((death['level'], death['kill_exp'], death['exp_ratio'], death['exp']),
                         (1, 36, 1.0, 36))
        self.assertEqual(death['reborn_ms'], 8000)
        attacker, baseline = engine.heroes[11], plain.heroes[11]
        self.assertEqual((attacker.level, attacker.exp), (baseline.level, baseline.exp + 36))
        self.assertEqual(attacker.gold, baseline.gold + 260)
        # The frame's 235 already carries the kill gold.
        sync = [payload for name, payload in frame_rows(runtime, frame)
                if name == 'NotifyTickTimeSync'][0]
        plain_frame = max(index for index, _, name, _ in plain_runtime.journal
                          if name == 'NotifyTickTimeSync')
        plain_sync = [payload for name, payload in frame_rows(plain_runtime, plain_frame)
                      if name == 'NotifyTickTimeSync'][0]
        self.assertEqual(sync[0], plain_sync[0])
        row = {entry[0]: entry for entry in sync[1]}[11]
        plain_row = {entry[0]: entry for entry in plain_sync[1]}[11]
        self.assertAlmostEqual(row[1], plain_row[1] + 26000, delta=1)
        self.assertEqual(len(engine.deaths), 1)
        self.assertEqual(len(named(runtime, 'NotifyUnitDie')), 1)

    def test_dead_hero_levels_from_salary_without_healing(self):
        tick, _, _ = salary_level_up_tick()
        engine, runtime, _ = engine_fixture()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', tick - 2000, engine.context(11), victim, 2140)
        for now in range(0, 120001, 66):
            runtime.advance_to(now)
            if runtime.total_tick >= tick:
                break
        self.assertEqual(engine.deaths[0]['reborn_ms'], 8000)
        self.assertEqual(victim.level, 2)
        self.assertEqual((victim.health, victim.is_dead, victim.status), (0., True, 1))
        self.assertGreater(victim.max_health, 2140.)
        while VICTIM in engine.reborn:
            now += 66
            runtime.advance_to(now)
        self.assertFalse(victim.is_dead)
        self.assertEqual(victim.health, victim.max_health)
        payload = named(runtime, 'NotifyUnitReborn')[0]
        self.assertEqual(payload[6], wire(victim.max_health))


class MatchIntegrationTests(unittest.TestCase):
    """The real match: ten heroes, one human lane, the ordinary runtime and lifecycle."""

    def _match(self):
        start, startup, session, hall = moving_session()
        engine = startup.world.combat
        return start, startup, session, hall, engine

    def test_real_match_hero_kill_and_reborn_cycle(self):
        start, startup, session, hall, engine = self._match()
        victim = engine.hero_victim(VICTIM)
        self.assertEqual((victim.faction, victim.level, victim.max_health), (2, 1, 2140.))
        context = engine.context(11)
        engine.schedule_hero_damage('kill', 3000, context, victim, 2140)
        for frame in range(1, 230):
            start.update(session, hall, frame * 1000 // GRID)
            if frame * 1000 // GRID > 14000:
                break
        self.assertFalse(victim.is_dead)
        self.assertEqual((victim.x, victim.z), (501., 500.01))
        self.assertEqual(victim.health, victim.max_health)
        names = [name for _, name, _ in journal_rows(engine.runtime)]
        self.assertEqual(names.count('NotifyUnitDie'), 1)
        self.assertEqual(names.count('NotifyRegisterUnitReborn'), 1)
        self.assertEqual(names.count('NotifyUnitReborn'), 1)
        self.assertEqual(engine.heroes[11].kill_count, 1)
        self.assertEqual(sorted(startup.world.lifecycle.snapshot()['cures']),
                         [23, 24, 30, 31, 37, 38])

    def test_real_match_driver_schedule_nonlethal_then_lethal(self):
        """Mirrors the opt-in live driver's exact two-event schedule."""
        start, startup, session, hall, engine = self._match()
        victim = engine.hero_victim(VICTIM)
        context = engine.context(11)
        engine.schedule_hero_damage('probe', 3100, context, victim, 500)
        engine.schedule_hero_damage('lethal', 6100, context, victim, 2140)
        seen = []
        for frame in range(1, 260):
            now = frame * 1000 // GRID
            start.update(session, hall, now)
            if (victim.health, victim.is_dead) not in seen:
                seen.append((victim.health, victim.is_dead))
            if now > 16000:
                break
        self.assertIn((1640.0, False), seen)
        self.assertIn((0.0, True), seen)
        self.assertEqual([row['event_id'] for row in engine.results], ['probe', 'lethal'])
        self.assertEqual([row['applied'] for row in engine.results], [True, True])
        self.assertFalse(victim.is_dead)
        self.assertEqual((victim.x, victim.z), (501., 500.01))
        self.assertEqual(engine.heroes[11].kill_count, 1)

    def test_real_match_delivers_each_event_once_to_the_session(self):
        start, startup, session, hall, engine = self._match()
        victim = engine.hero_victim(VICTIM)
        engine.schedule_hero_damage('kill', 3000, engine.context(11), victim, 2140)
        sent = []
        for frame in range(1, 230):
            now = frame * 1000 // GRID
            sent.extend(start.update(session, hall, now))
            if now > 14000:
                break
        names = [name for name, _ in sent]
        self.assertEqual(names.count('NotifyUnitDie'), 1)
        self.assertEqual(names.count('NotifyUIKillHeroEvent'), 1)
        self.assertEqual(names.count('NotifyRegisterUnitReborn'), 1)
        self.assertEqual(names.count('NotifyUnitReborn'), 1)
        self.assertEqual(names.count('NotifyDelUnit'), 1)


if __name__ == '__main__':
    unittest.main()
