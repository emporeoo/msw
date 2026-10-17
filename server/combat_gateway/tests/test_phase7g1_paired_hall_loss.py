"""7G-1 review R1: paired match end after one peer's hall loop has exited."""
import unittest
from unittest.mock import patch

from server.combat_gateway.paired_match import PairedMatch
from server.combat_gateway.tests.test_phase7f2_attack import request
from server.combat_gateway.tests.test_phase7g1_paired_end import drain, paired_gameplay


def clock(ms):
    return patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=ms * 1000000)


def depart(shared, gateway, queue):
    # Mirrors dev_gateway.server's finally block; the exited loop never drains its inbox again.
    shared.disconnect_hall(gateway.hall)
    gateway.close()
    queue.clear()


class PairedHallLossTests(unittest.TestCase):
    def setUp(self):
        self.shared, self.gateways, self.queues, self.sent = paired_gameplay()
        for gateway in self.gateways:
            with clock(428000):
                gateway.update_gameplay()
        self.end = self.shared.combat.match_end
        self.departed_movement = self.gateways[0].sessions.current.gameplay.movement
        self.releases = 0
        original = self.shared.release_ended_match

        def release():
            self.releases += 1
            return original()
        self.shared.release_ended_match = release

    def survivor_surrenders(self, *, departed_voter=False):
        survivor = self.gateways[1]
        session = survivor.sessions.current
        session.gameplay.receive(request(12, 1, 511), session, survivor.hall)
        if departed_voter:
            first = self.gateways[0].sessions.current
            first.gameplay.receive(request(11, True, 512), first, self.gateways[0].hall)
        # One voter resolves immediately; a second voter resolves at the next 1000 ms poll.
        with clock(435000 if departed_voter else 434000):
            survivor.update_gameplay()
        drain(self.queues)
        self.assertTrue(self.end.is_gameover)
        return 438000 if departed_voter else 437000

    def assert_survivor_released_once(self):
        survivor = self.gateways[1]
        self.assertEqual(self.releases, 1)
        self.assertIsNone(self.shared.combat)
        self.assertIsNone(self.shared.building_entities)
        self.assertFalse(self.shared.shutdown_peers or self.shared.retired_gateways)
        self.assertEqual(set(self.shared.gateways), {survivor.hall.player_entity_id})
        self.assertNotIn(self.gateways[0].hall.player_entity_id, self.shared.pending)
        self.assertIsNone(survivor.sessions.current)
        self.assertIsNone(survivor.ending)
        self.assertEqual(survivor.hall.match_results.state, 'FINISHED')
        self.assertTrue(self.end.closed)
        self.assertEqual(self.end.shutdown_count, 1)
        self.assertIsNone(self.gateways[0].ending)

    def assert_idempotent_and_stale_inert(self):
        depart(self.shared, self.gateways[0], self.queues[0])
        # The departed loop never polls again; only the survivor's owner thread does.
        with clock(500000):
            self.gateways[1].poll()
        drain(self.queues)
        self.assertEqual(self.releases, 1)
        with self.assertRaises(ValueError):
            self.end.receive(request(11, 1, 511), self.departed_movement)
        self.assertFalse(self.end.votes or self.end.events or self.end.is_gameover)

    def test_hall_lost_before_vote_survivor_completes_and_releases_once(self):
        depart(self.shared, self.gateways[0], self.queues[0])
        self.assertEqual(self.end.online, {12})
        self.survivor_surrenders()
        self.assertTrue(self.end.is_gameover)
        self.assertEqual(self.gateways[1].hall.match_results.state, 'BILLING')
        self.assertEqual([v[-1] for n, v in self.sent[1] if n in ('NotifyTeamSurrender', 'NotifyGameOver')],
                         [237, 230])
        with clock(437000):
            self.gateways[1].update_gameplay()
        drain(self.queues)
        self.assert_survivor_released_once()
        self.assertEqual(self.gateways[0].hall.match_results.state, 'PLAYING')
        self.assert_idempotent_and_stale_inert()

    def test_hall_lost_after_game_over_before_shutdown(self):
        shutdown_ms = self.survivor_surrenders(departed_voter=True)
        self.assertTrue(all(g.hall.match_results.state == 'BILLING' for g in self.gateways))
        depart(self.shared, self.gateways[0], self.queues[0])
        with clock(shutdown_ms):
            self.gateways[1].update_gameplay()
        drain(self.queues)
        self.assert_survivor_released_once()
        self.assert_idempotent_and_stale_inert()

    def test_shutdown_callback_lost_in_departed_inbox_completes_on_departure(self):
        shutdown_ms = self.survivor_surrenders(departed_voter=True)
        with clock(shutdown_ms):
            self.gateways[1].update_gameplay()
        # Both shutdown callbacks are posted; only the survivor's owner thread runs.
        self.assertTrue(self.queues[0])
        drain([self.queues[1]])
        self.assertEqual(self.shared.shutdown_peers, {self.gateways[1].hall.player_entity_id})
        self.assertEqual(self.releases, 0)
        depart(self.shared, self.gateways[0], self.queues[0])
        drain(self.queues)
        self.assert_survivor_released_once()
        self.assert_idempotent_and_stale_inert()

    def test_post_to_departed_hall_is_refused(self):
        shared = PairedMatch()
        calls = []
        hall = type('Hall', (), dict(player_entity_id=shared.entity_ids[0],
                                     teams=type('Teams', (), {})()))()
        shared.register_hall(hall, lambda callback: calls.append(callback))
        self.assertTrue(shared.post(hall.player_entity_id, lambda: None))
        shared.disconnect_hall(hall)
        shared.disconnect_hall(hall)
        self.assertFalse(shared.post(hall.player_entity_id, lambda: None))
        self.assertEqual((len(calls), shared.departed), (1, {hall.player_entity_id}))


if __name__ == '__main__':
    unittest.main()
