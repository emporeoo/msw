from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from server.combat_gateway.match_end import DATA, MatchEnd, ResultContext, build_result
from server.combat_gateway.tests.test_phase7f2_attack import request
from server.combat_gateway.tests.test_movement import moving_session, intent
from server.combat_gateway.tests.test_selection_accept import unpack

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g1-match-end'


def fixture(participants=None):
    participants = participants or {11: 1}
    end = MatchEnd('map', participants, lambda t, f: dict(map_guid='map', match_id=6,
                   reason=5, failed_faction=[f], game_time=t // 1000), {1: 21, 2: 22})
    owners = {g: SimpleNamespace(unit_guid=g) for g in participants}
    for owner in owners.values():
        end.bind(owner)
    return end, owners


def suggest(end, owner, faction=1):
    return end.receive(request(owner.unit_guid, faction, 511), owner)


def decide(end, owner, yes):
    return end.receive(request(owner.unit_guid, yes, 512), owner)


class MatchEndSourceTests(unittest.TestCase):
    def test_pinned_derivation(self):
        spec = importlib.util.spec_from_file_location('match_end_reader', PHASE / 'extract_match_end_data.py')
        reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reader)
        self.assertEqual(json.loads(json.dumps(reader.derive())), DATA)
        self.assertEqual((DATA['enable_ms'], DATA['cooldown_ms'], DATA['timeout_ms']), (428000, 120000, 15000))
        self.assertEqual(DATA['thresholds'], {'5': 4, '4': 3, '3': 2, '2': 2, '1': 1})
        self.assertTrue(DATA['is_allow_give_up'])
        self.assertFalse(DATA['can_surrender_fast'])
        self.assertEqual((DATA['reason'], DATA['status_over']), (5, 5))
        import ast
        registry = next(n for n in reader.tree('both/opcode.py').body if isinstance(n, ast.ClassDef))
        codes = {n.targets[0].id: ast.literal_eval(n.value) for n in registry.body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
        self.assertEqual({name: codes[name] for name in ('NotifySuggestSurrender', 'NotifyDecideSurrender',
            'NotifySomeoneSurrender', 'NotifyTeamSurrender', 'NotifyGameOver')},
            dict(NotifySuggestSurrender=511, NotifyDecideSurrender=512, NotifySomeoneSurrender=236,
                 NotifyTeamSurrender=237, NotifyGameOver=230))

    def test_accepted_tests_and_evidence_unchanged(self):
        for filename in ('inherited_test_hashes.json', 'baseline_evidence_hashes.json', 'planning_hashes.json'):
            for name, expected in json.loads((PHASE / filename).read_text()).items():
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected, name)


class SurrenderTests(unittest.TestCase):
    def test_enable_before_exact_after_and_duplicate(self):
        for tick, accepted in ((427999, False), (428000, True), (428001, True)):
            end, owners = fixture()
            end.advance(tick)
            self.assertEqual(suggest(end, owners[11])['accepted'], accepted)
            if accepted:
                self.assertFalse(suggest(end, owners[11])['accepted'])
                self.assertEqual(len(end.events), 1)

    def test_authentic_shape_and_ownership(self):
        end, owners = fixture({11: 1, 12: 1, 16: 2})
        end.advance(428000)
        for values in ((11, True, 511), (12, 1, 511), (11, 2, 511),
                       (11, 1, 0, 511), (True, 1, 511), (11, 1, 512)):
            with self.assertRaises(ValueError):
                end.receive(request(*values), owners[11])
        with self.assertRaises(ValueError):
            suggest(end, SimpleNamespace(unit_guid=11))
        self.assertIsNone(end.receive(request(1234), owners[11]))
        self.assertTrue(suggest(end, owners[11])['accepted'])
        self.assertEqual(unpack(end.events[0][2]), [11, True, 2, 236])

    def test_one_human_exact_timing_order_and_shutdown(self):
        end, owners = fixture()
        end.advance(428000)
        suggest(end, owners[11])
        end.advance(428999)
        self.assertEqual(len(end.events), 1)
        end.advance(429000)
        self.assertEqual(unpack(end.events[1][2]), [1, True, 237])
        end.advance(433999)
        self.assertFalse(end.is_gameover)
        end.advance(434000)
        values = unpack(end.events[2][2])
        self.assertEqual(values[:2], [5, None])
        self.assertEqual(values[3], [1])
        self.assertEqual(values[-1], 230)
        self.assertEqual((end.status, end.over_tick, end.shutdown_deadline), (5, 434000, 437000))
        end.advance(436999)
        self.assertFalse(end.shutdown)
        end.advance(437000)
        self.assertTrue(end.shutdown)
        end.advance(500000)
        self.assertEqual((len(end.events), end.shutdown_count), (3, 1))

    def test_large_delta_equal_lagging_no_duplicate_timers(self):
        end, owners = fixture()
        end.advance(428000)
        suggest(end, owners[11])
        for tick in (500000, 500000, 429000):
            end.advance(tick)
        self.assertEqual([x['tick'] for x in end.trace], [428000, 429000, 434000, 434000, 437000])
        self.assertEqual((end.over_tick, end.shutdown_count), (434000, 1))

    def test_two_yes_uses_poll_then_resolution_delay(self):
        end, owners = fixture({11: 1, 12: 1})
        end.advance(428000)
        suggest(end, owners[11])
        end.advance(428050)
        decide(end, owners[12], True)
        end.advance(429000)
        self.assertEqual(end.votes[1].resolved, 429000)
        end.advance(429999)
        self.assertEqual(len(end.events), 2)
        end.advance(430000)
        self.assertEqual(unpack(end.events[-1][2]), [1, True, 237])
        end.advance(435000)
        self.assertTrue(end.is_gameover)

    def test_yes_no_failure_reset_and_cooldown_boundaries(self):
        end, owners = fixture({11: 1, 12: 1})
        end.advance(428000)
        suggest(end, owners[11])
        decide(end, owners[12], False)
        end.advance(429000)
        self.assertEqual(unpack(end.events[-1][2]), [1, False, 237])
        self.assertEqual(end.votes[1].decisions, {})
        self.assertFalse(decide(end, owners[12], True)['accepted'])
        end.advance(547999)
        self.assertEqual(suggest(end, owners[11])['reason'], 'cooldown')
        end.advance(548000)
        self.assertTrue(suggest(end, owners[11])['accepted'])

    def test_offline_voter_excluded_at_suggestion(self):
        end, owners = fixture({11: 1, 12: 1})
        end.offline(12)
        end.advance(428000)
        suggest(end, owners[11])
        self.assertEqual(end.votes[1].voters, (11,))
        self.assertEqual(end.votes[1].phase, 'SUCCESS')
        with self.assertRaises(ValueError):
            decide(end, owners[12], True)

    def test_disconnect_during_vote_keeps_source_frozen_electorate(self):
        end, owners = fixture({11: 1, 12: 1})
        end.advance(428000)
        suggest(end, owners[11])
        end.offline(12)
        end.advance(442999)
        self.assertEqual(end.votes[1].phase, 'OPEN')
        end.advance(443000)
        self.assertEqual(end.votes[1].phase, 'FAILED')
        self.assertFalse(end.is_gameover)

    def test_repeated_yes_and_foreign_faction_do_not_change_tally(self):
        end, owners = fixture({11: 1, 12: 1, 16: 2})
        end.advance(428000)
        suggest(end, owners[11])
        self.assertFalse(decide(end, owners[11], True)['accepted'])
        self.assertFalse(decide(end, owners[16], True)['accepted'])
        self.assertTrue(decide(end, owners[12], True)['accepted'])
        self.assertFalse(decide(end, owners[12], True)['accepted'])
        self.assertEqual(end.votes[1].decisions, {11: True, 12: True})

    def test_suggest_during_open_vote_is_yes_and_faction_scoped(self):
        end, owners = fixture({11: 1, 12: 1, 16: 2})
        end.advance(428000)
        suggest(end, owners[11])
        self.assertTrue(suggest(end, owners[12])['accepted'])
        self.assertEqual(end.frames_since(0, 2), (2, []))
        end.advance(435000)
        self.assertEqual([n for n, _ in end.frames_since(0, 2)[1]], ['NotifyTeamSurrender', 'NotifyGameOver'])

    def test_concurrent_duplicate_inputs_and_advancement(self):
        end, owners = fixture()
        end.advance(428000)
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: suggest(end, owners[11]), range(16)))
        self.assertEqual(sum(r['accepted'] for r in results), 1)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(end.advance, [500000] * 16))
        self.assertEqual((len(end.events), end.shutdown_count), (3, 1))

    def test_repeated_game_over_inert(self):
        end, owners = fixture()
        end.advance(428000)
        suggest(end, owners[11])
        end.advance(434000)
        before = end.snapshot()
        self.assertFalse(end._game_over(2, {}))
        self.assertEqual(end.snapshot(), before)

    def test_closed_state_and_cursors(self):
        end, owners = fixture()
        for bad in (-1, True, 1):
            with self.assertRaises(ValueError):
                end.frames_since(bad, 1)
        end.close()
        with self.assertRaises(ValueError):
            suggest(end, owners[11])
        self.assertFalse(end.events or end.votes or end.online or end.owners)

    def test_never_bound_participant_is_not_online(self):
        end = MatchEnd('map', {11: 1, 12: 1}, lambda t, f: {}, {1: 21, 2: 22})
        owner = SimpleNamespace(unit_guid=11)
        end.bind(owner)
        end.advance(428000)
        suggest(end, owner)
        self.assertEqual(end.votes[1].voters, (11,))


class GameOverIntegrationTests(unittest.TestCase):
    def test_owned_runtime_stops_movement_attack_lifecycle_and_sync(self):
        start, startup, session, hall = moving_session()
        start.update(session, hall, 428000)
        end = start.match_end
        self.assertEqual(end.participants, {11: 1})
        start.receive(request(11, 1, 511), session, hall)
        with patch.object(startup.world.combat, 'advance', wraps=startup.world.combat.advance) as advance:
            frames = start.update(session, hall, 434000)
            self.assertTrue(end.is_gameover)
            self.assertTrue(all(call.args[0] < end.over_tick for call in advance.call_args_list))
        position = start.movement.x, start.movement.z
        before = startup.world.combat.snapshot()
        for packet in (intent(), request(11, 3, [1, 72], False, 489)):
            self.assertFalse(start.receive(packet, session, hall)[0]['applied'])
        frames = start.update(session, hall, 436000)
        self.assertEqual(position, (start.movement.x, start.movement.z))
        self.assertEqual(startup.world.combat.snapshot(), before)
        self.assertEqual(startup.total_tick, 434000)
        self.assertEqual(session.state, 'OVER')
        self.assertFalse(frames)

    def test_queued_journals_drain_after_over(self):
        start, startup, session, hall = moving_session()
        combat = startup.world.combat
        queued = request(999)
        queued_index = len(combat.events)
        combat.events.append(('queued', queued))
        start.match_end.advance(428000)
        suggest(start.match_end, start.movement)
        frames = start.update(session, hall, 434000)
        self.assertEqual([(name, frame.encode()) for name, frame in frames if name == 'queued'],
                         [('queued', queued.encode())])
        runtime = start.runtime
        with runtime.lock:
            self.assertTrue(start.match_end.is_gameover)
            self.assertEqual(start.combat_cursor, len(combat.events))
            self.assertEqual(start.combat_cursor, runtime.combat_cursor)
            self.assertGreater(start.combat_cursor, queued_index)
            self.assertEqual(start.journal_cursor, len(runtime.journal))
            self.assertEqual(frames, runtime.drain(0, start.faction, start.movement.unit_guid)[1])
        before = combat.snapshot()
        for tick in (434000, 436000):
            self.assertEqual(start.update(session, hall, tick), [])
            self.assertEqual(combat.snapshot(), before)

    def test_result_schema_actual_gold_damage_and_no_progression(self):
        start, startup, session, hall = moving_session()
        hero = startup.world.combat.heroes[11]
        hero.gold = hero.total_gold = 338
        hero.damage_made, hero.kill_soldier_cnt = 1226, 1
        result = build_result(ResultContext.capture(session), 434000, 1, 100)
        guid = session.member_guid.decode()
        self.assertEqual(result['hero_data'][guid]['g'], 338)
        self.assertEqual(result['hero_data'][guid]['md'], 1226)
        self.assertTrue(result['hero_data'][guid]['is_max_g'])
        self.assertEqual(result['hero_data'][guid]['score'], 2.2)
        self.assertEqual(result['faction_total_info']['total_gold'], [1538, 1500])
        self.assertEqual(result['faction_total_info']['total_md'], [1226, 0])
        self.assertEqual(result['faction_score'], [0, 0])
        self.assertEqual(len(result['hero_data']), 10)
        self.assertEqual(result['failed_faction'], [1])
        self.assertFalse(set(result) & {'add_exp', 'add_gold', 'rank_score', 'credit_info', 'tourstar_add_info'})
        self.assertFalse(result['hero_data'][guid]['is_win'])
        self.assertFalse(set(result['hero_data'][guid]) & {'rl', 'rs', 'ms'})

    def test_fresh_objects_after_teardown(self):
        first, startup, session, hall = moving_session()
        old = startup.world.combat
        guids = old.guids
        end = first.match_end
        end.advance(428000)
        suggest(end, first.movement)
        session.close()
        second, fresh_startup, fresh_session, fresh_hall = moving_session()
        fresh = fresh_startup.world.combat
        self.assertIsNot(fresh, old)
        self.assertIsNot(fresh.guids, guids)
        self.assertIsNot(second.match_end, end)
        self.assertFalse(old.events or old.scheduled or old.death_queue or old.pending_delete or old.heroes)
        self.assertFalse(fresh.events or fresh.scheduled or fresh.death_queue or fresh.pending_delete)
        self.assertFalse(second.match_end.votes or second.match_end.events or second.match_end.is_gameover)
        self.assertEqual((second.combat_cursor, second.match_end_cursor), (0, 0))
