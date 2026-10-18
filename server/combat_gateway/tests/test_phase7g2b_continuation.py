"""Codex continuation regressions, separate from DeepSeek's original 46 cases."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier
import json
import unittest
from unittest.mock import patch

from server.combat_gateway.tests.economy_oracle import ROWS
from server.combat_gateway.tests.test_phase7g2b_economy import drive, economy_session, frames_of
from server.combat_gateway.tests.test_phase7g1_paired_end import paired_gameplay
from server.combat_gateway.tests.test_phase7f2_attack import attack
from server.combat_gateway.tests.test_selection_accept import unpack


def grid(start, session, hall, first, last):
    for frame in range(((first + 1) * 15 - 1) // 1000 + 1,
                       ((last + 1) * 15 - 1) // 1000 + 1):
        start.update(session, hall, frame * 1000 // 15)


class CatchUpContractTests(unittest.TestCase):
    def test_stall_remainder_is_pending_and_is_consumed_by_the_next_phase(self):
        start, combat, session, hall = economy_session()
        start.update(session, hall, 66)
        rows = frames_of(start, session, hall, 60000)
        self.assertEqual([row[0] for row in rows if row[-1] == 235], [59733])
        self.assertEqual(start.runtime.phase_1000, 267)
        self.assertEqual(combat.heroes[11].gold, 300 + 0.003 * 59733)
        gold = combat.heroes[11].gold
        grid(start, session, hall, 60000, 60733)
        self.assertEqual(start.runtime.phase_1000, 0)
        self.assertEqual(combat.heroes[11].gold, gold + 3)
        self.assertEqual(start.runtime.total_tick, 59733 + 1000)
        self.assertEqual(combat.economy.salary_phases, 2)

    def test_post_activation_stall_conserves_paid_plus_pending_time(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 45000)
        before = combat.heroes[11].gold
        rows = frames_of(start, session, hall, 105000)
        self.assertEqual([row[0] for row in rows if row[-1] == 235], [104733])
        self.assertEqual(combat.heroes[11].gold - before, 0.003 * 59733)
        self.assertEqual(start.runtime.phase_1000 + 59733, 60000)
        self.assertEqual(sum(row[-1] == 366 for row in rows), 1)
        self.assertEqual(start.update(session, hall, 105000), [])
        grid(start, session, hall, 105000, 105733)
        self.assertEqual(start.runtime.phase_1000, 0)
        self.assertEqual(combat.heroes[11].gold, before + 0.003 * 59733 + 3)

    def test_a_long_jump_consumes_one_rate_point_per_phase_not_all_overdue_points(self):
        start, combat, session, hall = economy_session()
        start.update(session, hall, 428000)
        self.assertEqual(combat.economy.exp_change_points_consumed, 1)
        self.assertEqual(combat.economy.exp_per_msec, 0.003)
        self.assertEqual(combat.economy.exp_points, [60000, 240000, 360000, 600000])
        grid(start, session, hall, 428000, 428733)
        self.assertEqual(combat.economy.exp_change_points_consumed, 2)
        self.assertEqual(combat.economy.exp_per_msec, 0.004)

    def test_regular_600s_boundary_keeps_six_then_601s_switches_to_seven(self):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 600000)
        self.assertEqual(combat.economy.exp_per_msec, 0.006)
        before = combat.heroes[11].total_exp
        grid(start, session, hall, 600000, 601000)
        self.assertEqual(combat.economy.exp_per_msec, 0.007)
        self.assertEqual(combat.heroes[11].total_exp - before, 7)


class PairedEconomyContractTests(unittest.TestCase):
    def test_two_sessions_cross_salary_and_level_boundaries_with_exact_fanout(self):
        shared, gateways, _, _ = paired_gameplay()
        sessions = [gateway.sessions.current for gateway in gateways]
        starts = [session.gameplay for session in sessions]
        runtime = shared.combat.runtime
        for frame in range(1, 585):
            starts[0].update(sessions[0], gateways[0].hall, frame * 1000 // 15)
        outputs = [[], []]

        def simultaneous(ticks):
            barrier = Barrier(2)
            def update(index):
                barrier.wait()
                return starts[index].update(sessions[index], gateways[index].hall, ticks[index])
            with ThreadPoolExecutor(2) as pool:
                results = list(pool.map(update, (0, 1)))
            for index, result in enumerate(results):
                outputs[index].extend(result)

        simultaneous((39000, 39000))
        self.assertEqual(shared.combat.economy.salary_phases, 1)
        self.assertEqual({hero.gold for hero in shared.combat.heroes.values()}, {303.0})
        for frame in range(586, 1335):
            starts[0].update(sessions[0], gateways[0].hall, frame * 1000 // 15)
        simultaneous((89000, 88999))
        outputs[1].extend(starts[1].update(sessions[1], gateways[1].hall, 89000))
        for index, rows in enumerate(outputs):
            decoded = [unpack(frame) for _, frame in rows]
            self.assertEqual(sum(row[-1] == 366 for row in decoded), 51 if index else 2)
            self.assertEqual(sum(row[-1] == 262 for row in decoded), 10)
            self.assertEqual([int(row[0].data) for row in decoded if row[-1] == 92], [11 + index])
            self.assertEqual(starts[index].combat_cursor, len(shared.combat.events))
            self.assertEqual(starts[index].journal_cursor, len(runtime.journal))
            self.assertEqual(starts[index].update(sessions[index], gateways[index].hall, 89000), [])
        self.assertEqual(shared.combat.economy.salary_phases, 51)
        self.assertEqual({hero.level for hero in shared.combat.heroes.values()}, {2})

    def test_departed_lane_is_not_paid_twice_and_its_hero_still_receives_salary(self):
        shared, gateways, _, logs = paired_gameplay()
        first, second = [gateway.sessions.current for gateway in gateways]
        drive(first.gameplay, first, gateways[0].hall, 45000)
        second.gameplay.update(second, gateways[1].hall, 45000)
        hero = shared.combat.heroes[11]
        position = hero.x, hero.z
        with patch('time.monotonic_ns', return_value=45000000000):
            gateways[0].disconnect('client_closed')
        self.assertNotIn(11, shared.combat.runtime.lanes)
        before = len(logs[0])
        grid(second.gameplay, second, gateways[1].hall, 45000, 89000)
        self.assertEqual((hero.x, hero.z), position)
        self.assertEqual(hero.gold, 453)
        self.assertEqual(hero.level, 2)
        self.assertEqual(len(logs[0]), before)
        self.assertEqual(shared.combat.economy.salary_phases, 51)

    def test_two_matches_have_independent_attributes_and_mutable_salary_state(self):
        one, combat1, session1, hall1 = economy_session()
        two, combat2, session2, hall2 = economy_session()
        self.assertIsNot(combat1.heroes[11].attributes.mods, combat2.heroes[11].attributes.mods)
        self.assertIsNot(combat1.economy.gold_points, combat2.economy.gold_points)
        self.assertIsNot(one.runtime.journal, two.runtime.journal)
        untouched = deepcopy(combat2.snapshot())
        drive(one, session1, hall1, 89000)
        self.assertEqual(combat2.snapshot(), untouched)
        combat1.close()
        self.assertEqual(one.runtime.advance_to(100000), 0)
        self.assertEqual(two.journal_cursor, 0)
        drive(two, session2, hall2, 39000)
        self.assertEqual((combat2.heroes[11].level, combat2.heroes[11].gold,
                          combat2.heroes[11].spell_point), (1, 303, 1))


class CoincidentCombatContractTests(unittest.TestCase):
    def prepare(self, health):
        start, combat, session, hall = economy_session()
        drive(start, session, hall, 88666)
        hero = combat.heroes[11]
        start.movement.x = start.movement.z = hero.x = hero.z = 0
        target = combat.create_target(combat.context(11), 20, 0, 0)
        target.health = health
        start.receive(attack(start.movement, target), session, hall)
        start.update(session, hall, 88733)
        return start, combat, session, hall, target

    def test_lethal_hit_before_salary_levels_then_syncs_the_exact_reward_once(self):
        start, combat, session, hall, target = self.prepare(1)
        rows = []
        for tick in (88800, 88866, 88933, 89000):
            rows.extend(start.update(session, hall, tick))
        names = [name for name, _ in rows]
        self.assertTrue(target.is_dead)
        self.assertEqual(len(combat.deaths), 1)
        self.assertEqual((combat.heroes[11].level, combat.heroes[11].exp,
                          combat.heroes[11].gold), (2, 54, 491))
        self.assertLess(names.index('NotifyCombineCreateFxTypeHit'), names.index('NotifyUnitLevel'))
        self.assertLess(names.index('NotifyUnitLevel'), names.index('NotifyUnitDie'))
        self.assertLess(names.index('NotifyUnitDie'), names.index('NotifyAllUnitSalaryExp'))
        self.assertLess(names.index('NotifyAllUnitSalaryExp'), names.index('NotifyTickTimeSync'))
        self.assertLess(names.index('NotifyTickTimeSync'), names.index('NotifyCombineUnitMod'))
        self.assertEqual(names.count('NotifyCombineUnitMod'), 1)
        decoded = [unpack(frame) for _, frame in rows]
        sync = next(row for row in decoded if row[-1] == 235)
        self.assertEqual(sync[1][0], [11, 49100, 49100, 3800, 0])
        self.assertEqual(sum(row[-1] == 92 for row in decoded), 1)
        following = frames_of(start, session, hall, 89066)
        self.assertEqual(sum(row[-1] == 249 for row in following), 1)
        self.assertFalse(any(row[-1] == 248 for row in following))
        self.assertEqual(len(combat.deaths), 1)

    def test_level_up_preserves_current_cast_rate_and_rescales_only_remaining_cooldown(self):
        start, combat, session, hall, target = self.prepare(1226)
        cast = combat.attacks.casts[11]
        rate = cast.rate
        deadline = combat.attacks.cooldowns[11]
        speed = combat.heroes[11].attack_speed
        for tick in (88800, 88866, 88933, 89000):
            start.update(session, hall, tick)
        self.assertEqual(target.health, 1126)
        self.assertIs(combat.attacks.casts[11], cast)
        self.assertEqual(cast.rate, rate)
        expected = (deadline - 89000) / (1000 / speed) * (1000 / combat.heroes[11].attack_speed)
        self.assertAlmostEqual(combat.attacks.cooldowns[11] - 89000, expected, places=9)
        self.assertEqual((combat.heroes[11].level, combat.heroes[11].exp), (2, 2))

    def test_supported_level_difference_rows_remain_unity_across_enemy_averages(self):
        start, combat, _, _ = economy_session()
        caster = combat.heroes[11]
        victim = combat.create_target(combat.context(11), caster.x, caster.z, 0)
        rows = ROWS['exp']['level_diff']['rows']
        for levels in ((1, 1, 1, 1, 10), (5, 5, 5, 5, 5), (1, 2, 3, 4, 8)):
            for hero, level in zip([h for h in combat.heroes.values() if h.faction == 2], levels):
                hero.level = level
            average = sum(levels) // 5
            source_row = next((row for row in rows if 1 - average <= row['enemy_avg_lv']), rows[-1])
            max_diff = max(max(levels), 1) - 1
            expected = 1.0 if not source_row['lv_max'] else next(
                (item['ratio'] for item in source_row['lv_max'] if max_diff <= item['diff']),
                source_row['lv_max'][-1]['ratio'])
            self.assertEqual(combat.economy.level_diff_exp_ratio(victim, caster), expected)
        self.assertTrue(all(item['ratio'] == 1 for row in rows for item in row['lv_max'] or []))

    def test_ratio_threshold_and_fallback_mechanism_with_synthetic_nonunity_rows(self):
        start, combat, _, _ = economy_session()
        caster = combat.heroes[11]
        victim = combat.create_target(combat.context(11), caster.x, caster.z, 0)
        rows = ({'enemy_avg_lv': -1, 'lv_max': [{'diff': 2, 'ratio': 1.5},
                                             {'diff': 5, 'ratio': 2.0}]},
                {'enemy_avg_lv': 0, 'lv_max': []})
        for hero in combat.heroes.values():
            if hero.faction == 2:
                hero.level = 3
        with patch('server.combat_gateway.match_economy.LEVEL_DIFF', rows):
            self.assertEqual(combat.economy.level_diff_exp_ratio(victim, caster), 1.5)
            combat.heroes[16].level = 30
            self.assertEqual(combat.economy.level_diff_exp_ratio(victim, caster), 2.0)
            for hero in combat.heroes.values():
                hero.level = 1
            self.assertEqual(combat.economy.level_diff_exp_ratio(victim, caster), 1.0)


class GoldenDeltaGuardTests(unittest.TestCase):
    def replay(self):
        from server.combat_gateway.tests.economy_oracle import replay_checked, BASE
        sealed = json.loads((BASE / 'checkpoints/prechange/traces.json').read_text())
        return replay_checked('single_stall_catchup', sealed['scenarios']['single_stall_catchup']['sessions'])

    def test_post_salary_gold_corruption_is_rejected_before_historical_projection(self):
        from server.combat_gateway.match_economy import MatchEconomy
        original = MatchEconomy.salary

        def corrupt(economy, delta, tick):
            result = original(economy, delta, tick)
            if result:
                economy.combat.heroes[11].gold += .01
            return result

        with patch.object(MatchEconomy, 'salary', corrupt):
            with self.assertRaisesRegex(AssertionError, 'salary payload/order'):
                self.replay()

    def test_owner_spell_event_leak_is_rejected_before_historical_projection(self):
        with patch('server.combat_gateway.match_runtime._scope', return_value=('ALL',)):
            with self.assertRaisesRegex(AssertionError, 'salary payload/order'):
                self.replay()


if __name__ == '__main__':
    unittest.main()
