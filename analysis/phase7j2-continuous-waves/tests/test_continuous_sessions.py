"""Real paired sessions with waves; disclosed position/HP fixtures isolate interactions."""
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest
from unittest.mock import patch

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.tests.test_movement import intent
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_phase7f2_attack import attack, request
from server.combat_gateway.tests.test_phase7g1_paired_end import drain
from server.combat_gateway.tests.test_phase7g2a_runtime import paired, clock, runtime_of


def continuous_pair():
    def configured():
        result = pregame_session()
        result[4].waves_enabled = True
        result[4].wave_schedule = 'continuous'
        return result
    with patch('server.combat_gateway.tests.test_phase7g1_paired_end.pregame_session', configured):
        return paired()


def drive(gateways, until, *, both=True):
    runtime = runtime_of(gateways[0])
    first = runtime.loop.frame_index + 1
    for frame in range(first, (until + 1) * 15 // 1000 + 1):
        with clock(frame * 1000 // 15):
            for gateway in gateways if both else gateways[:1]:
                gateway.update_gameplay()


def stage_hero(gateway, x, z):
    start = gateway.sessions.current.gameplay
    hero = start.runtime.combat.heroes[start.movement.unit_guid]
    hero.x, hero.z = float(x), float(z)
    hero.pos_snapshot.clear()
    hero.pos_snapshot.append((hero.x, hero.z))
    start.movement.x, start.movement.z = hero.x, hero.z
    start.movement.direction = None
    return hero


def stage_soldier(combat, unit, x, z):
    combat.ai_movement.stop(unit.guid)
    combat.soldier_ai.states.pop(unit.guid, None)
    if unit.guid in combat.soldier_ai.active:
        combat.soldier_ai.active.remove(unit.guid)
    unit.x, unit.z = float(x), float(z)
    combat.mapper_units[unit.guid].update(x=unit.x, z=unit.z, moving=False)


def close_pair(gateways):
    for gateway in gateways:
        gateway.close()


class ContinuousSessionTests(unittest.TestCase):
    def test_two_real_sessions_share_scheduler_and_preserve_delayed_consumer(self):
        shared, gateways, _, logs = continuous_pair()
        try:
            runtime = runtime_of(gateways[0])
            combat = shared.combat
            self.assertIs(runtime_of(gateways[1]), runtime)
            self.assertEqual({11, 12}, set(runtime.lanes))
            self.assertEqual('continuous', combat.waves.schedule)
            drive(gateways, 16000, both=False)
            creates = [row for row in combat.waves.trace if row['event'] == 'create']
            self.assertEqual(22, len(creates))
            self.assertEqual(len(creates), len({row['guid'] for row in creates}))
            self.assertTrue(runtime.journal)
            before = deepcopy((combat.waves.trace, runtime.phase_counts, runtime.frames_advanced))
            with clock(16000):
                gateways[1].update_gameplay()
            self.assertEqual(before, (combat.waves.trace, runtime.phase_counts, runtime.frames_advanced))
            for gateway in gateways:
                session = gateway.sessions.current
                self.assertEqual([], session.gameplay.update(session, gateway.hall, 15999))
            self.assertEqual(before, (combat.waves.trace, runtime.phase_counts, runtime.frames_advanced))
            left = [values[0] for name, _, values in logs[0] if name == 'NotifyCreateUnit' and values[1] in (4124,4122,4041,4039,4125,4123,4042,4040)]
            right = [values[0] for name, _, values in logs[1] if name == 'NotifyCreateUnit' and values[1] in (4124,4122,4041,4039,4125,4123,4042,4040)]
            self.assertEqual(left, right)
            self.assertEqual([], runtime.journal)
            barrier = Barrier(2)
            def poll(gateway):
                barrier.wait()
                session = gateway.sessions.current
                session.gameplay.update(session, gateway.hall, 16066)
            frames = runtime.frames_advanced
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(poll, gateways))
            self.assertEqual(frames + 1, runtime.frames_advanced)
            self.assertEqual(24, len([row for row in combat.waves.trace if row['event'] == 'create']))
        finally:
            close_pair(gateways)

    def test_owned_rocker_attack_and_soldier_kill_respawn_with_waves(self):
        shared, gateways, _, logs = continuous_pair()
        try:
            drive(gateways, 8200)
            combat = shared.combat
            first = gateways[0]
            session = first.sessions.current
            start = session.gameplay
            hero = combat.heroes[11]
            before = hero.x, hero.z
            with clock(8200):
                result, _ = start.receive(intent(unit=unit_ref(11), data=[0,0]), session, first.hall)
            self.assertTrue(result['applied'])
            drive(gateways, 8600)
            self.assertNotEqual(before, (hero.x,hero.z))
            with clock(8600):
                start.receive(intent(action=2, data=None, unit=unit_ref(11)), session, first.hall)
            hero = stage_hero(first, 0, 0)
            victim = next(unit for unit in combat.wave_units.values() if unit.faction == 2)
            stage_soldier(combat, victim, 10, 0)
            victim.health = 10
            combat.wave_sight.advance(combat.tick + 100)
            result, _ = start.receive(attack(start.movement, victim), session, first.hall)
            self.assertTrue(result['queued'])
            drive(gateways, 10000)
            self.assertTrue(victim.is_dead, combat.attacks.results)
            self.assertTrue(any(row['victim'] == victim.guid and row['attacker'] == 11 for row in combat.deaths))
            enemy = next(unit for unit in combat.wave_units.values() if unit.faction == 2 and not unit.is_dead)
            hero = stage_hero(first, 0, 0)
            stage_soldier(combat, enemy, 3, 0)
            hero.health = 1
            self.assertTrue(combat.soldier_combat.cast(enemy, hero, combat.tick))
            drive(gateways, 11000)
            self.assertTrue(hero.is_dead)
            self.assertIn(11, combat.reborn)
            self.assertTrue(any(row['victim'] == 11 and row['killer_kind'] == 'soldier' for row in combat.deaths))
            with clock(11000):
                dead, _ = start.receive(intent(unit=unit_ref(11), data=[0,0]), session, first.hall)
            self.assertEqual('dead_unit', dead['method'])
            drive(gateways, 36000)
            self.assertFalse(hero.is_dead)
            self.assertNotIn(11, combat.reborn)
            self.assertGreater(hero.health, 0)
            self.assertTrue(any(name == 'NotifyUnitReborn' for name, _, _ in logs[0]))
            drive(gateways, 38500)
            self.assertTrue(any(row['event'] == 'create' and row['level'] == 1 for row in combat.waves.trace))
            self.assertIs(runtime_of(gateways[0]), runtime_of(gateways[1]))
        finally:
            close_pair(gateways)

    def test_staged_base_destruction_freezes_active_waves_and_pending_creation(self):
        shared, gateways, _, logs = continuous_pair()
        try:
            drive(gateways, 15000)
            combat = shared.combat
            runtime = runtime_of(gateways[0])
            self.assertTrue(combat.wave_units)
            self.assertTrue(any(combat.waves.queues))
            for guid in (24,25,26,34):
                target = combat.tower_target(guid)
                target.health = 0
                self.assertTrue(combat.towers.after_tower_hit(target, 11))
            end = combat.match_end
            self.assertTrue(end.is_gameover)
            self.assertEqual(1,end.result['reason'])
            frozen = deepcopy((combat.waves.trace, [(u.guid,u.x,u.z,u.health) for u in combat.wave_units.values()],
                               combat.gold_rows(),combat.soldier_combat.results))
            with clock(15066):
                for gateway in gateways:
                    gateway.update_gameplay()
            self.assertTrue(combat.game_over)
            self.assertEqual(frozen,(combat.waves.trace,[(u.guid,u.x,u.z,u.health) for u in combat.wave_units.values()],
                                     combat.gold_rows(),combat.soldier_combat.results))
            for log in logs:
                over = [values for name,_,values in log if name == 'NotifyGameOver']
                self.assertEqual(1,len(over))
                self.assertEqual([1,None,unit_ref(34),[2]],over[0][:4])
            self.assertEqual(runtime.total_tick,end.over_tick)
        finally:
            close_pair(gateways)

    def test_surrender_shutdown_teardown_and_fresh_pair_starts_level_zero(self):
        shared, gateways, queues, logs = continuous_pair()
        self.addCleanup(close_pair, gateways)
        combat = shared.combat
        runtime = runtime_of(gateways[0])
        drive(gateways, 16066)
        self.assertTrue(combat.wave_units)
        # A disclosed stalled poll reaches surrender unlock; wave-timeline tests use every frame.
        with clock(428000):
            for gateway in gateways:
                gateway.update_gameplay()
        for index,gateway in enumerate(gateways):
            session = gateway.sessions.current
            values = (11,1,511) if index == 0 else (12,True,512)
            session.gameplay.receive(request(*values),session,gateway.hall)
        with clock(435000):
            gateways[0].update_gameplay()
        end = combat.match_end
        drain(queues)
        self.assertTrue(end.is_gameover)
        with clock(438000):
            gateways[0].update_gameplay()
        drain(queues)
        self.assertEqual(1,end.shutdown_count)
        self.assertTrue(all(gateway.sessions.current is None for gateway in gateways))
        self.assertTrue(all(gateway.hall.match_results.shutdown for gateway in gateways))
        self.assertIsNone(shared.combat)
        self.assertTrue(combat.closed and runtime.closed)
        self.assertFalse(combat.wave_units or combat.soldier_ai.states or combat.soldier_combat.missiles)
        self.assertFalse(combat.waves.events or any(combat.waves.queues) or combat.waves.scheduler.pending_enhance)
        for log in logs:
            self.assertEqual(1,sum(name == 'NotifyGameOver' for name,_,_ in log))
        fresh, fresh_gateways, _, _ = continuous_pair()
        try:
            self.assertIsNot(fresh.combat,combat)
            self.assertIsNot(fresh.combat.guids,combat.guids)
            self.assertFalse(fresh.combat.wave_units)
            self.assertEqual(0,fresh.combat.waves.scheduler.level)
            self.assertFalse(any(fresh.combat.waves.queues))
            drive(fresh_gateways,8066)
            self.assertTrue(fresh.combat.wave_units)
            self.assertTrue(all(unit.level == 0 for unit in fresh.combat.wave_units.values()))
            self.assertEqual(2,len(fresh.combat.wave_units))
        finally:
            close_pair(fresh_gateways)


if __name__ == '__main__':
    unittest.main()
