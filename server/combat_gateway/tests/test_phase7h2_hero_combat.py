"""Phase 7H-2 contracts; historical test sources remain unchanged."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import unittest

from server.combat_gateway.attack_input import receive
from server.combat_gateway.basic_attack import physical_damage, secondary_geometry
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_phase7f2_attack import attack, request
from server.combat_gateway.tests.test_phase7h1_hero_death import (
    engine_fixture, drive, kill, named, opcodes)

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7h2-organic-hero-combat'
spec = importlib.util.spec_from_file_location('combat_numeric_oracle', PHASE / 'combat_oracle.py')
ORACLE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ORACLE)


def organic(*, target_position=(20., -10.), humans=()):
    engine, runtime, _ = engine_fixture(victim_position=target_position, extra_human=humans)
    hero, target = engine.heroes[11], engine.heroes[16]
    movement = Movement(hero.guid, hero.actor_guid, hero.x, hero.z, 36)
    engine.attacks.bind_owner(movement)
    runtime.register_lane(movement, 1)
    return engine, runtime, hero, target, movement


def send_attack(engine, movement, target):
    return receive(attack(movement, target), movement, engine)


def stop(engine, movement):
    return receive(request(unit_ref(movement.unit_guid), 297), movement, engine)


def rocker(action, data):
    from server.combat_gateway.tests.test_movement import intent
    return intent(action, data, unit=unit_ref(11))


def at(runtime, tick):
    for now in range(runtime.last_seen_ms or 0, tick + 1, 66):
        runtime.advance_to(now)
    runtime.advance_to(tick)


class OrganicAttackTests(unittest.TestCase):
    def test_original_shape_resolves_real_hero_and_hits_after_animation_crossing(self):
        e, r, h, v, m = organic()
        self.assertTrue(send_attack(e, m, v)['queued'])
        at(r, 200)
        self.assertEqual(v.health, 2140)
        at(r, 400)
        hit = next(row for row in e.attacks.results if row['event'] == 'hit')
        self.assertEqual(hit['damage_type'], 1)
        self.assertEqual(hit['requested'], ORACLE.damage(100, 79))
        self.assertEqual(hit['requested'], 86)
        self.assertEqual(v.immediate_source, 11)
        self.assertGreaterEqual(hit['anim_time'], 201)
        self.assertLess(hit['previous_anim_time'], 201)

    def test_hero_never_receives_the_soldier_execution_rule(self):
        e, r, h, v, m = organic()
        v.health = 100
        self.assertEqual(physical_damage(h, v), 86)
        send_attack(e, m, v)
        at(r, 400)
        self.assertGreater(v.health, 0)
        self.assertFalse(e.deaths)

    def test_registered_opposing_captain_can_attack_human(self):
        e, r, h, v, m = organic(humans={16})
        enemy = Movement(16, v.actor_guid, v.x, v.z, 36)
        e.attacks.bind_owner(enemy)
        r.register_lane(enemy, 2)
        send_attack(e, enemy, h)
        at(r, 400)
        self.assertEqual(h.immediate_source, 16)
        frames = [(scope, name) for _, scope, name, _ in r.journal if name == 'NotifyHitedByHero']
        self.assertEqual(frames, [(('RECIPIENT', 11), 'NotifyHitedByHero')])

    def test_foreign_owner_and_detached_reference_are_rejected(self):
        e, r, h, v, m = organic()
        with self.assertRaises(ValueError):
            receive(attack(m, v, **{'0': unit_ref(16)}), m, e)
        with self.assertRaises(UnsupportedCombat):
            e.attacks.validate(h, deepcopy(v))
        with self.assertRaises(UnsupportedCombat):
            e.attacks.enqueue(Movement(11, 1, 0, 0, 36), 'attack', v)

    def test_invalid_hero_identity_faction_selection_and_space_fail_before_cast(self):
        for field, value in (('faction', 1), ('actor_guid', 99), ('unit_id', 1002),
                ('is_dead', True), ('health', 0), ('layer', 3), ('no_select', True),
                ('selectable', False), ('immune_attack_select', True), ('shield', 1),
                ('model_radius', 50), ('active_combat_effects', True), ('x', float('nan'))):
            with self.subTest(field=field):
                e, r, h, v, m = organic()
                setattr(v, field, value)
                if field == 'layer':
                    with self.assertRaises(UnsupportedCombat):
                        e.attacks.validate(h, v)
                    continue
                send_attack(e, m, v)
                at(r, 100)
                self.assertFalse(e.attacks.casts or e.attacks.cooldowns)

    def test_hero_start_snapshots_and_current_distance_tolerance(self):
        e, r, h, v, m = organic()
        h.x = h.z = 0
        v.pos_snapshot.clear()
        v.pos_snapshot.extend(((20, 0), (35.5, 0)))
        v.x, v.z = 35.5, 0
        self.assertTrue(e.attacks.validate(h, v, check_range=False))
        v.x = 35.50001
        self.assertFalse(e.attacks.validate(h, v, check_range=False))
        v.x = 30.5
        v.pos_snapshot.clear()
        v.pos_snapshot.append((30.5, 0))
        self.assertFalse(e.attacks.validate(h, v, check_range=False))

    def test_hit_has_separate_range_and_does_not_recheck_primary_visibility(self):
        for distance, expected in ((55.5, True), (55.50001, False)):
            e, r, h, v, m = organic()
            send_attack(e, m, v)
            at(r, 100)
            v.x, v.z, v.visible = distance, -10, False
            stop(e, m)
            at(r, 400)
            self.assertEqual(v.health < 2140, expected)

    def test_297_stops_repetition_but_allows_pending_hit(self):
        e, r, h, v, m = organic()
        send_attack(e, m, v)
        at(r, 100)
        stop(e, m)
        at(r, 2500)
        self.assertEqual(sum(row['event'] == 'start' for row in e.attacks.results), 1)
        self.assertEqual(sum(row['event'] == 'hit' for row in e.attacks.results), 1)
        self.assertFalse(e.attacks.repeat)

    def test_duplicate_requests_do_not_accelerate_cooldown_or_hit(self):
        e, r, h, v, m = organic()
        for _ in range(5):
            send_attack(e, m, v)
        at(r, 900)
        self.assertEqual(sum(row['event'] == 'start' for row in e.attacks.results), 1)
        self.assertEqual(sum(row['event'] == 'hit' for row in e.attacks.results), 1)

    def test_dead_target_during_windup_is_not_hit(self):
        e, r, h, v, m = organic()
        send_attack(e, m, v)
        at(r, 100)
        v.is_dead = True
        stop(e, m)
        at(r, 400)
        self.assertEqual(v.health, 2140)
        self.assertFalse(e.attacks.fx)

    def test_full_health_organic_kill_and_respawn_without_controlled_damage(self):
        e, r, h, v, m = organic()
        send_attack(e, m, v)
        at(r, 38000)
        self.assertEqual(len(e.deaths), 1)
        self.assertEqual(e.deaths[0]['gold'], 260)
        self.assertEqual(h.kill_count, 1)
        self.assertFalse(e.results)
        hits = [row for row in e.attacks.results if row['event'] == 'hit' and row.get('applied')]
        self.assertGreaterEqual(len(hits), 25)
        self.assertTrue(all(row['damage_type'] == 1 for row in hits))
        self.assertFalse(v.is_dead)
        self.assertEqual((v.x, v.z), (501, 500.01))
        self.assertEqual(len(named(r, 'NotifyUnitReborn')), 1)


class SecondaryTests(unittest.TestCase):
    def test_arm64_fan_radius_includes_model_radius_at_inclusive_boundary(self):
        e, r, h, v, m = organic()
        h.x = h.z = h.orientation = 0
        for distance, expected in ((30.5, True), (30.50001, False), (27, True)):
            v.x, v.z = distance, 0
            self.assertEqual(bool(secondary_geometry(h, v)), expected)

    def test_arm64_fan_half_angle_is_inclusive_without_angular_radius_expansion(self):
        e, r, h, v, m = organic()
        h.x = h.z = h.orientation = 0
        v.x, v.z = 0, 30
        self.assertEqual(secondary_geometry(h, v), 'fan')
        v.x = -.01
        self.assertIsNone(secondary_geometry(h, v))

    def test_arm64_rear_rectangle_includes_model_radius_on_each_axis(self):
        e, r, h, v, m = organic()
        h.x = h.z = h.orientation = 0
        v.x, v.z = -15.5, 13
        self.assertEqual(secondary_geometry(h, v), 'extension')
        v.x = -15.5001
        self.assertIsNone(secondary_geometry(h, v))
        v.x, v.z = -15.5, 13.0001
        self.assertIsNone(secondary_geometry(h, v))

    def test_native_angle_normalization_across_both_pi_boundaries(self):
        e, r, h, v, m = organic()
        h.x = h.z = 0
        for angle in (-math.pi, math.pi, -math.pi / 2, math.pi / 2):
            h.orientation = angle
            v.x, v.z = 20 * math.cos(angle), 20 * math.sin(angle)
            self.assertEqual(secondary_geometry(h, v), 'fan')

    def test_fan_and_rear_extension_hit_independently_and_exclude_invalid_units(self):
        from types import SimpleNamespace
        e, r, h, v, m = organic()
        for guid, position in ((17, (20, -8)), (18, (-5, -10)), (19, (-20, -10)), (20, (15, -10))):
            e.heroes[guid].x, e.heroes[guid].z = position
        e.heroes[20].is_dead = True
        e.heroes[12].x, e.heroes[12].z = 10, -10
        building = dict(guid=900, faction=2, x=10., z=-10., is_dead=False, unit_type=6, health=5000)
        e.attacks.world = SimpleNamespace(units={900: building})
        send_attack(e, m, v)
        at(r, 400)
        hits = next(row for row in e.attacks.results if row['event'] == 'hit')['victims']
        self.assertEqual([row['victim'] for row in hits], [16, 17, 18])
        self.assertEqual([row['damage_sub_type'] for row in hits], [0, 7, 7])
        for guid in (16, 17, 18):
            self.assertEqual(e.heroes[guid].immediate_source, 11)
        for guid in (12, 19, 20):
            self.assertEqual(e.heroes[guid].health, 2140)
            self.assertIsNone(e.heroes[guid].immediate_source)
        self.assertEqual(building['health'], 5000)

    def test_rear_extension_victims_sort_from_the_rectangle_centre(self):
        e, r, h, v, m = organic()
        e.heroes[17].x, e.heroes[17].z = -1, -16
        e.heroes[18].x, e.heroes[18].z = -9, -10
        send_attack(e, m, v)
        at(r, 400)
        hits = next(row for row in e.attacks.results if row['event'] == 'hit')['victims']
        self.assertEqual([row['victim'] for row in hits], [16, 18, 17])

    def test_primary_and_secondary_armor_are_independent(self):
        e, r, h, v, m = organic()
        helper = e.heroes[17]
        helper.x, helper.z = 20, -8
        helper.attributes.grow(3)
        helper.level = 3
        e.economy._sync_derived(helper)
        send_attack(e, m, v)
        at(r, 400)
        hits = next(row for row in e.attacks.results if row['event'] == 'hit')['victims']
        self.assertEqual([row['requested'] for row in hits], [86, ORACLE.damage(100, helper.armor)])
        self.assertLess(hits[1]['requested'], 86)

    def test_two_lethal_victims_settle_once_each_and_first_blood_once(self):
        e, r, h, v, m = organic()
        other = e.heroes[17]
        other.x, other.z, other.health = 20, -8, 50
        v.health = 50
        send_attack(e, m, v)
        at(r, 1200)
        self.assertEqual(len(e.deaths), 2)
        self.assertEqual([row['first_blood'] for row in e.deaths], [60, 0])
        self.assertEqual(h.kill_count, 2)
        self.assertEqual(e.deaths[1]['events'][:1], [2])
        self.assertEqual(len(named(r, 'NotifyUnitDie')), 2)

    def test_dead_and_nonselectable_secondary_do_not_receive_damage(self):
        for field in ('is_dead', 'no_select', 'immune_attack_select'):
            e, r, h, v, m = organic()
            other = e.heroes[17]
            other.x, other.z = 20, -8
            setattr(other, field, True)
            send_attack(e, m, v)
            at(r, 400)
            self.assertEqual(other.health, 2140)

    def test_unsupported_secondary_damage_branch_fails_before_any_hp_change(self):
        e, r, h, v, m = organic()
        other = e.heroes[17]
        other.x, other.z, other.shield = 20, -8, 10
        send_attack(e, m, v)
        at(r, 400)
        self.assertEqual((v.health, other.health), (2140, 2140))
        self.assertTrue(any(row.get('rejected') for row in e.attacks.results))


class ChaseAndLifetimeTests(unittest.TestCase):
    def test_chase_respects_a_blocked_existing_collision_grid(self):
        from server.combat_gateway.collision import MapGrid, StaticMapper
        e, r, h, v, m = organic(target_position=(80, -10))
        cells = bytearray(10000)
        for z in range(100):
            cells[z * 100 + 56] = 128
        grid = MapGrid(-200, -200, 4, 100, 100, bytes(cells))
        m.mapper = StaticMapper(grid, m.x, m.z, m.speed)
        send_attack(e, m, v)
        at(r, 3000)
        self.assertLess(m.x, 24)
        self.assertFalse(e.attacks.casts)

    def test_real_gameplay_dead_input_is_inert_and_ping_still_replies(self):
        from server.combat_gateway.tests.test_movement import moving_session, intent
        from server.combat_gateway.tests.test_loading_boundary import progress
        start, startup, session, hall = moving_session()
        engine = startup.world.combat
        h = engine.heroes[11]
        h.is_dead, h.health = True, 0
        request_row, _ = start.receive(intent(11, 1, [0, 0]), session, hall)
        self.assertFalse(request_row['applied'])
        self.assertIsNone(start.movement.direction)
        actor = startup.actors[1]
        request_row, response = start.receive(progress([actor.member_guid, 123456, 0, 801]), session, hall)
        self.assertTrue(request_row['replied'])
        self.assertIsNotNone(response)

    def test_pending_target_switch_does_not_redirect_a_committed_hit(self):
        e, r, h, v, m = organic()
        other = e.heroes[17]
        other.x, other.z = -80, -10
        send_attack(e, m, v)
        at(r, 100)
        committed = e.attacks.casts[11]
        send_attack(e, m, other)
        at(r, 400)
        self.assertIs(committed.target, v)
        self.assertLess(v.health, 2140)
        self.assertEqual(other.health, 2140)

    def test_chase_uses_owner_lane_then_casts_without_fabricated_input(self):
        e, r, h, v, m = organic(target_position=(80, -10))
        send_attack(e, m, v)
        at(r, 2500)
        self.assertGreater(m.x, 50)
        self.assertLessEqual(m.x, 57.001)
        self.assertTrue(any(row['event'] == 'start' for row in e.attacks.results))

    def test_rocker_after_cooldown_breaks_chase_and_moves_by_joystick(self):
        e, r, h, v, m = organic(target_position=(200, -10))
        send_attack(e, m, v)
        at(r, 1000)
        self.assertIn(11, e.attacks.chase)
        with e.lock:
            self.assertTrue(m.receive(rocker(1, [31416, 0]), r.last_seen_ms)['applied'])
        e.attacks.enqueue(m, 'move')
        x = m.x
        at(r, 2000)
        self.assertFalse(e.attacks.chase or e.attacks.repeat)
        self.assertEqual(m.direction, 3.1416)
        self.assertLess(m.x, x)

    def test_rocker_inside_chase_cooldown_is_ignored(self):
        e, r, h, v, m = organic(target_position=(200, -10))
        send_attack(e, m, v)
        at(r, 70)
        self.assertIn(11, e.attacks.chase)
        self.assertLess(e.tick, e.attacks.chase_started[11] + 200)
        with e.lock:
            m.receive(rocker(1, [31416, 0]), r.last_seen_ms)
        e.attacks.enqueue(m, 'move')
        x = m.x
        at(r, 600)
        self.assertIn(11, e.attacks.chase)
        self.assertIsNone(m.direction)
        self.assertGreater(m.x, x)

    def test_rocker_release_after_cooldown_breaks_chase(self):
        e, r, h, v, m = organic(target_position=(200, -10))
        send_attack(e, m, v)
        at(r, 1000)
        with e.lock:
            m.receive(rocker(2, None), r.last_seen_ms)
        e.attacks.enqueue(m, 'release')
        at(r, 1200)
        position = m.x, m.z
        at(r, 2000)
        self.assertFalse(e.attacks.chase or e.attacks.repeat)
        self.assertEqual((m.x, m.z), position)

    def test_real_gameplay_rocker_release_is_queued_for_chase(self):
        from server.combat_gateway.tests.test_movement import moving_session, intent
        start, startup, session, hall = moving_session()
        engine = startup.world.combat
        start.receive(intent(2), session, hall)
        self.assertEqual([command[1] for command in engine.attacks.commands], ['release'])

    def test_297_cancels_chase_and_further_movement(self):
        e, r, h, v, m = organic(target_position=(200, -10))
        send_attack(e, m, v)
        at(r, 500)
        stop(e, m)
        at(r, 700)
        position = m.x, m.z
        at(r, 1500)
        self.assertEqual((m.x, m.z), position)
        self.assertFalse(e.attacks.chase or e.attacks.repeat)

    def test_disconnect_cancels_chase_and_queued_commands(self):
        e, r, h, v, m = organic(target_position=(200, -10))
        send_attack(e, m, v)
        at(r, 500)
        send_attack(e, m, v)
        e.attacks.disconnect(11)
        self.assertFalse(e.attacks.chase or e.attacks.commands)
        self.assertNotIn(11, e.attacks.owners)

    def test_death_during_attack_cancels_and_reborn_preserves_lane_ownership(self):
        e, r, h, v, m = organic(humans={16})
        send_attack(e, m, v)
        at(r, 100)
        e.schedule_hero_damage('human-death', 133, e.context(16), h, int(h.health))
        at(r, 500)
        self.assertTrue(h.is_dead)
        self.assertNotIn(11, e.attacks.casts)
        self.assertIsNone(m.direction)
        self.assertFalse(send_attack(e, m, v)['queued'])
        at(r, 12000)
        self.assertFalse(h.is_dead)
        self.assertIs(e.attacks.owners[11], m)
        self.assertEqual((m.x, m.z), (h.x, h.z))
        v.x, v.z = h.x + 20, h.z
        send_attack(e, m, v)
        at(r, 12500)
        self.assertTrue(any(row['event'] == 'hit' and row.get('applied')
                            for row in e.attacks.results))

    def test_over_freezes_attacks_and_fresh_match_has_no_combat_state(self):
        e, r, h, v, m = organic()
        send_attack(e, m, v)
        at(r, 100)
        e.game_over = True
        before = v.health
        at(r, 3000)
        self.assertEqual(v.health, before)
        e.close()
        self.assertFalse(e.attacks.casts or e.attacks.chase or e.attacks.commands)
        fresh, *_ = organic()
        self.assertTrue(fresh.is_first_blood)
        self.assertFalse(fresh.heroes[11].enter_combat_status)

    def test_concurrent_session_drivers_do_not_duplicate_attack_damage(self):
        e, r, h, v, m = organic()
        send_attack(e, m, v)
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda _: at(r, 1000), range(2)))
        self.assertEqual(sum(row['event'] == 'hit' for row in e.attacks.results), 1)
        left = r.drain(0, 1, 11)
        self.assertEqual(left, r.drain(0, 1, 11))
        self.assertEqual(r.drain(left[0], 1, 11)[1], [])


class RepeatAssistTests(unittest.TestCase):
    def test_fourth_and_later_combo_use_extended_window_and_streak_suppression(self):
        e, r, _ = engine_fixture()
        for guid in (16, 17, 18, 19):
            e.apply_hero_damage(e.context(11), e.heroes[guid], 2140)
            e._drain_deaths()
        self.assertEqual(e.heroes[11].combo_kill_count, 3)
        self.assertNotIn(9, e.deaths[-1]['events'])
        e.tick = 12000
        e.apply_hero_damage(e.context(11), e.heroes[20], 2140)
        e._drain_deaths()
        self.assertEqual(e.deaths[-1]['events'][0], 5)
        self.assertIn(18, e.deaths[-1]['events'])

    def test_assist_level_up_retains_owner_only_spell_point_scope(self):
        e, r, _ = engine_fixture(ally_near=True, extra_human={12})
        helper = e.heroes[12]
        helper.exp = helper.total_exp = 179
        e.schedule_hero_damage('kill', 500, e.context(11), e.heroes[16], 2140)
        drive(r, 1200)
        self.assertEqual(helper.level, 2)
        owner = [(scope, name) for _, scope, name, _ in r.journal
                 if name == 'NotifySpellLvState']
        self.assertEqual(owner, [(('RECIPIENT', 12), 'NotifySpellLvState')])

    def test_same_faction_and_unknown_damage_history_never_grant_assists(self):
        e, r, _ = engine_fixture()
        e.heroes[16].be_attacked.update({17: 0, 999: 0, 11: 0})
        kill(e)
        e.advance(66)
        self.assertEqual(e.deaths[0]['assists'], [])
        self.assertEqual(e.heroes[17].assist_count, 0)

    def test_salary_coincident_assist_kill_precedes_salary_and_sync(self):
        from server.combat_gateway.tests.test_phase7h1_hero_death import salary_level_up_tick, frame_rows
        tick, _, _ = salary_level_up_tick()
        e, r, _ = engine_fixture(ally_near=True)
        e.schedule_hero_damage('kill', tick, e.context(11), e.heroes[16], 2140)
        drive(r, tick + 100)
        self.assertEqual(e.deaths[0]['rewards']['12']['exp'], 36)
        self.assertEqual(e.deaths[0]['reborn_ms'], 8000)
        frame = next(index for index, _, name, _ in r.journal if name == 'NotifyUIKillHeroEvent')
        names = [name for name, _ in frame_rows(r, frame)]
        self.assertLess(names.index('NotifyUnitDie'), names.index('NotifyTickTimeSync'))

    def test_repeated_kills_pay_bounty_rows_and_first_blood_only_once(self):
        e, r, _ = engine_fixture()
        for index, due in enumerate((500, 12000, 24000, 36000)):
            e.schedule_hero_damage(str(index), due, e.context(11), e.heroes[16], 2140)
        drive(r, 38000)
        self.assertEqual([row['gold'] for row in e.deaths], [260, 200, 180, 145])
        self.assertEqual([row['bounty_row'] for row in e.deaths], [0, 1, 2, 3])
        self.assertEqual([row['first_blood'] for row in e.deaths], [60, 0, 0, 0])

    def test_combo_strict_window_and_third_kill_streak(self):
        for interval, expected in ((9999, 2), (10000, 1)):
            e, r, _ = engine_fixture()
            e.schedule_hero_damage('first', 500, e.context(11), e.heroes[16], 2140)
            drive(r, 1200)
            e.tick = e.heroes[11].last_kill_tick + interval
            e.apply_hero_damage(e.context(11), e.heroes[17], 2140)
            e._drain_deaths()
            self.assertEqual(e.deaths[-1]['events'][0], expected)
        e, r, _ = engine_fixture()
        for guid in (16, 17, 18):
            e.apply_hero_damage(e.context(11), e.heroes[guid], 2140)
            e._drain_deaths()
        self.assertIn(8, e.deaths[-1]['events'])
        self.assertTrue(e.heroes[11].enter_combat_first_kill)

    def test_combat_status_strict_timeout_resets_streak_gate(self):
        e, r, _ = engine_fixture()
        h = e.heroes[11]
        e.apply_hero_damage(e.context(11), e.heroes[16], 1)
        h.enter_combat_first_kill = True
        e.tick = 5000
        e.combat_status_phase()
        self.assertTrue(h.enter_combat_status)
        e.tick = 5001
        e.combat_status_phase()
        self.assertFalse(h.enter_combat_status or h.enter_combat_first_kill)

    def test_distant_dead_damager_gets_assist_but_expired_history_does_not(self):
        for age, eligible in ((10000, True), (10001, False)):
            e, r, _ = engine_fixture(extra_human={12})
            v, helper = e.heroes[16], e.heroes[12]
            e.apply_hero_damage(e.context(12), v, 1)
            helper.is_dead = True
            e.tick = age
            e.apply_hero_damage(e.context(11), v, 2140)
            e._drain_deaths()
            self.assertEqual(helper.assist_count, int(eligible))
            self.assertEqual(helper.gold, 400 if eligible else 300)
            self.assertEqual(e.deaths[-1]['assists'], [12] if eligible else [])

    def test_proximity_rewards_do_not_grant_damage_assist_statistics(self):
        e, r, _ = engine_fixture(ally_near=True)
        kill(e)
        e.advance(66)
        self.assertEqual((e.heroes[12].gold, e.heroes[12].exp, e.heroes[12].assist_count), (400, 36, 0))
        self.assertEqual(e.deaths[0]['assists'], [])
        self.assertIn(31, e.deaths[0]['events'])
        # The historical slot's negative case: a 130-unit ally is outside the 103 share radius.
        e, r, _ = engine_fixture()
        v, helper = e.heroes[16], e.heroes[12]
        helper.x, helper.z = v.x - 130, v.z
        self.assertTrue(kill(e)['applied'])
        e.advance(66)
        self.assertEqual((helper.gold, helper.exp, helper.assist_count), (300, 0, 0))
        self.assertNotIn('12', e.deaths[0]['rewards'])

    def test_exact_proximity_boundary_and_no_duplicate_reward_recipient(self):
        for distance, expected in ((103, 400), (103.00001, 300)):
            e, r, _ = engine_fixture()
            v, helper = e.heroes[16], e.heroes[12]
            helper.x, helper.z = v.x - distance, v.z
            kill(e)
            e.advance(66)
            self.assertEqual(helper.gold, expected)
        e, r, _ = engine_fixture(ally_near=True, extra_human={12})
        e.apply_hero_damage(e.context(12), e.heroes[16], 1)
        kill(e)
        e.advance(66)
        self.assertEqual(e.heroes[12].gold, 400)
        self.assertEqual(e.heroes[12].assist_count, 1)

    def test_multiple_shares_match_independent_oracle(self):
        for count in range(5):
            e, r, _ = engine_fixture()
            v = e.heroes[16]
            recipients = []
            for guid in range(12, 12 + count):
                hero = e.heroes[guid]
                hero.x, hero.z = v.x - 30, v.z
                recipients.append(dict(guid=guid))
            expected, carried = ORACLE.rewards({}, dict(guid=11), recipients)
            kill(e)
            e.advance(66)
            self.assertEqual(e.deaths[0]['rewards'], expected)
            self.assertEqual(v.left_shangjin, carried)

    def test_shutdown_and_carried_bounty_use_victim_predeath_streak(self):
        e, r, _ = engine_fixture()
        v = e.heroes[16]
        v.cur_kill_count, v.cur_shangjin_gold, v.left_shangjin = 9, 2000, 200
        expected, carried = ORACLE.rewards(dict(kills=9, farm=2000, carried=200), dict(guid=11))
        kill(e)
        e.advance(66)
        self.assertEqual(e.deaths[0]['rewards'], expected)
        self.assertEqual(v.left_shangjin, carried)
        self.assertTrue(named(r, 'NotifyUnitDie') == [])
        self.assertIn(17, e.deaths[0]['events'])

    def test_duplicate_scheduled_identity_and_late_damage_cannot_settle_twice(self):
        e, r, _ = engine_fixture()
        self.assertTrue(e.schedule_hero_damage('kill', 500, e.context(11), e.heroes[16], 2140))
        self.assertFalse(e.schedule_hero_damage('kill', 500, e.context(11), e.heroes[16], 2140))
        drive(r, 1200)
        self.assertFalse(kill(e, base=1)['applied'])
        self.assertEqual(len(e.deaths), 1)
        # A unique second scheduled event, after the respawn, settles exactly once.
        self.assertTrue(e.schedule_hero_damage('again', 12000, e.context(11), e.heroes[16], 2140))
        drive(r, 14000)
        self.assertEqual(len(e.deaths), 2)
        self.assertEqual([row['event_id'] for row in e.results if row.get('applied')], ['kill', 'again'])
        self.assertEqual(e.deaths[1]['first_blood'], 0)

    def test_assist_order_and_reward_notification_order(self):
        e, r, _ = engine_fixture(extra_human={12, 13})
        e.apply_hero_damage(e.context(12), e.heroes[16], 1)
        e.advance(66)
        e.apply_hero_damage(e.context(13), e.heroes[16], 1)
        e.schedule_hero_damage('kill', 500, e.context(11), e.heroes[16], 2140)
        drive(r, 1200)
        self.assertEqual(e.deaths[0]['assists'], [13, 12])
        exp = named(r, 'NotifyUnitExp')
        self.assertEqual([row[0] for row in exp], [unit_ref(13), unit_ref(12), unit_ref(11)])
        order = opcodes(r)
        self.assertLess(order.index(253), order.index(258))
        self.assertLess(order.index(258), order.index(461))
        self.assertLess(order.index(461), order.index(248))
        self.assertLess(order.index(248), order.index(251))


if __name__ == '__main__':
    unittest.main()
