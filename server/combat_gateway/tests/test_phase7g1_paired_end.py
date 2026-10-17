from copy import deepcopy
from dataclasses import replace
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch

from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.paired_match import PairedMatch
from server.combat_gateway.tests.test_pregame import pregame_session
from server.combat_gateway.tests.test_phase7f2_attack import request
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.match_results import MatchResults


def paired_gameplay():
    prepared = [pregame_session() for _ in range(2)]
    shared = PairedMatch()
    shared.map_guid = prepared[0][3].allocation.map_guid
    first = prepared[0][3]
    members = deepcopy(first.selection.members)
    second_old = first.startup.actors[2].member_guid
    member = members.pop(second_old)
    member.update({0: shared.entity_ids[1].hex().encode(), 4: 1, 14: 1, 15: b'team2', 28: 2})
    members[member[0]] = member
    actors = dict(first.startup.actors)
    actors[2] = replace(actors[2], member_guid=member[0], is_computer=False)
    heroes = deepcopy(first.startup.world.heroes)
    heroes[1]['member_guid'] = member[0].decode()
    queues, gateways, sent = [], [], []
    for index, (_, _, startup, session, hall) in enumerate(prepared):
        entity = shared.entity_ids[index]
        session.entity_id = entity
        hall.player_entity_id = entity
        hall.shared_match = shared
        session.allocation.map_guid = shared.map_guid
        session.allocation.humans = shared.member_guids
        session.bootstrap.game_info[b'guid'] = shared.map_guid.encode()
        session.selection.members = deepcopy(members)
        startup.actors = dict(actors)
        startup.world.heroes = deepcopy(heroes)
        if index == 0:
            shared.building_entities = startup.world.lifecycle
        else:
            startup.world.lifecycle.close()
            startup.world.lifecycle = shared.building_entities
        startup.world.shared_lifecycle = True
        queue = deque()
        shared.register_hall(hall, queue.append)
        queues.append(queue)
        hall.reply = lambda *a, **kw: None
        hall.match_results = MatchResults(hall)
        hall.match_results.loaded(session.allocation)
        log = []
        gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                lambda *a: None, stage='move')
        gateway.sessions.current = session
        gateway.stop_reason = 'gameplay_active'
        gateway.send_local = lambda name, frame, log=log: log.append((name, unpack(frame)))
        session.gameplay = start = GameplayStart(sent=True, post_start_sent=True, game_loaded={})
        start.start_loop(session, hall, 0, movement=True)
        gateways.append(gateway)
        sent.append(log)
    return shared, gateways, queues, sent


def drain(queues):
    while any(queues):
        for queue in queues:
            while queue:
                queue.popleft()()


class PairedEndTests(unittest.TestCase):
    def test_game_over_racing_two_real_loops_stops_every_later_simulation_step(self):
        shared, gateways, queues, sent = paired_gameplay()
        for gateway in gateways:
            session = gateway.sessions.current
            session.gameplay.update(session, gateway.hall, 428000)
        for index, gateway in enumerate(gateways):
            session = gateway.sessions.current
            packet = request(11, 1, 511) if index == 0 else request(12, True, 512)
            session.gameplay.receive(packet, session, gateway.hall)
        observed = []
        original = shared.building_entities.advance

        def advance(tick, heroes):
            observed.append(tick)
            self.assertFalse(shared.combat.match_end.is_gameover)
            return original(tick, heroes)

        def update(item):
            index, gateway = item
            session = gateway.sessions.current
            return session.gameplay.update(session, gateway.hall, 435000 + index * 67)

        with patch.object(shared.building_entities, 'advance', side_effect=advance):
            with ThreadPoolExecutor(2) as executor:
                list(executor.map(update, enumerate(gateways)))
        self.assertTrue(shared.combat.match_end.is_gameover)
        self.assertTrue(all(t < 435000 for t in observed))
        self.assertLess(shared.combat.tick, 435000)

    def test_first_session_disconnect_does_not_destroy_result_builder_or_teardown(self):
        shared, gateways, queues, sent = paired_gameplay()
        for gateway in gateways:
            with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=428000000000):
                gateway.update_gameplay()
        gateways[0].disconnect('client_closed')
        self.assertIsNone(gateways[0].sessions.current)
        session = gateways[1].sessions.current
        end = session.gameplay.match_end
        self.assertEqual(end.online, {12})
        session.gameplay.receive(request(12, 1, 511), session, gateways[1].hall)
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=434000000000):
            gateways[1].update_gameplay()
        drain(queues)
        self.assertEqual(len(end.result['hero_data']), 10)
        self.assertTrue(all(g.hall.match_results.state == 'BILLING' for g in gateways))
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=437000000000):
            gateways[1].update_gameplay()
        drain(queues)
        self.assertTrue(all(g.stop_reason is None for g in gateways))
        self.assertFalse(shared.retired_gateways)
        self.assertEqual(len(shared.gateways), 2)
        self.assertTrue(all(g.hall.match_results.shutdown for g in gateways))

    def test_two_real_gameplay_loops_shared_vote_and_single_shutdown(self):
        shared, gateways, queues, sent = paired_gameplay()
        for gateway in gateways:
            with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=428000000000):
                gateway.update_gameplay()
        end = shared.combat.match_end
        self.assertIs(gateways[1].sessions.current.gameplay.match_end, end)
        self.assertEqual(end.participants, {11: 1, 12: 1})
        for index, gateway in enumerate(gateways):
            session = gateway.sessions.current
            values = (11, 1, 511) if index == 0 else (12, True, 512)
            session.gameplay.receive(request(*values), session, gateway.hall)
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=435000000000):
            gateways[0].update_gameplay()
        drain(queues)
        self.assertTrue(end.is_gameover)
        self.assertEqual([v[-1] for n, v in sent[0] if n in ('NotifyTeamSurrender', 'NotifyGameOver')], [237, 230])
        # The second loop has not polled game over; shutdown must drain its cursor.
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=438000000000):
            gateways[0].update_gameplay()
        drain(queues)
        self.assertEqual([v[-1] for n, v in sent[1] if n in ('NotifyTeamSurrender', 'NotifyGameOver')], [237, 230])
        self.assertTrue(all(g.sessions.current is None for g in gateways))
        self.assertTrue(all(g.stop_reason is None for g in gateways))
        self.assertIsNone(shared.combat)
        self.assertIsNone(shared.building_entities)
        self.assertFalse(shared.requests or shared.confirmed or shared.finished_loading)
        self.assertTrue(all(not p for p in shared.pending.values()))
        self.assertEqual(end.shutdown_count, 1)
        self.assertTrue(all(g.hall.match_results.shutdown for g in gateways))

    def test_second_peer_cannot_vote_as_first(self):
        shared, gateways, queues, sent = paired_gameplay()
        session = gateways[1].sessions.current
        end = session.gameplay.match_end
        end.advance(428000)
        with self.assertRaises(ValueError):
            session.gameplay.receive(request(11, 1, 511), session, gateways[1].hall)
        self.assertFalse(end.votes)

    def test_shutdown_deadline_survives_single_socket_close(self):
        from server.combat_gateway.tests.test_movement import moving_session
        start, startup, session, hall = moving_session()
        hall.player_entity_id = session.entity_id
        hall.reply = lambda *a, **kw: None
        hall.match_results = MatchResults(hall)
        hall.match_results.loaded(session.allocation)
        gateway = CombatGateway('127.0.0.1', 0, hall, lambda name, **kw: dict(event=name, **kw),
                                lambda *a: None, stage='move')
        gateway.sessions.current = session
        gateway.send_local = lambda *a: None
        start.match_end.advance(428000)
        start.receive(request(11, 1, 511), session, hall)
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=434000000000):
            gateway.update_gameplay()
        end = gateway.ending
        gateway.disconnect('client_closed')
        self.assertIs(gateway.ending, end)
        self.assertFalse(end.closed)
        with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=437000000000):
            gateway.poll()
        self.assertEqual(hall.match_results.state, 'FINISHED')
        self.assertTrue(end.closed)
