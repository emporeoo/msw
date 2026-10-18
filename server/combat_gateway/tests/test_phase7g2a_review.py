"""Phase 7G-2A independent-review regressions (reviewer-added, separate from the
implementation's own tests in test_phase7g2a_runtime.py)."""
from collections import Counter
from threading import Thread
import unittest
from unittest.mock import patch

import msgpack

from server.combat_gateway.mapper import IntroLayers
from server.combat_gateway.tests.test_peer_layers import playing_pair
from server.combat_gateway.tests.test_phase7f2_attack import request
from server.combat_gateway.tests.test_phase7g1_paired_end import drain
from server.combat_gateway.tests.test_phase7g2a_runtime import clock, paired, runtime_of
from server.combat_gateway.tests.test_selection_accept import unpack

END_NAMES = ('NotifySomeoneSurrender', 'NotifyTeamSurrender', 'NotifyGameOver')


def unit(values):
    return int(values[0].data)


class CursorMirrorTests(unittest.TestCase):
    def test_shutdown_never_resends_match_end_frames_already_drained(self):
        """F1: a peer's advance between the cursor mirror and the drain must not
        make the shutdown callback resend 236/237/230 the session already sent."""
        shared, gateways, queues, logs = paired()
        first, second = gateways
        for gateway in gateways:
            with clock(428000):
                gateway.update_gameplay()
        session = first.sessions.current
        session.gameplay.receive(request(11, 1, 511), session, first.hall)
        session2 = second.sessions.current
        session2.gameplay.receive(request(12, True, 512), session2, second.hall)
        runtime = runtime_of(first)
        real = runtime.drain
        peer = []

        def racing(cursor, faction=None, unit_guid=None):
            # The peer's own thread advances through OVER and the shutdown deadline
            # just before this session's drain; it must not slip in between.
            if not peer and unit_guid == 12:
                peer.append(Thread(target=session.gameplay.update,
                                   args=(session, first.hall, 440000)))
                peer[0].start()
                peer[0].join(.5)
            return real(cursor, faction, unit_guid)
        runtime.drain = racing
        before = len(logs[1])
        with clock(428000):
            second.update_gameplay()
        peer[0].join(5)
        self.assertFalse(peer[0].is_alive())
        with clock(440000):
            first.update_gameplay()
        drain(queues)
        self.assertIsNone(second.sessions.current)
        delivered = Counter(name for name, _, _ in logs[1][before:] if name in END_NAMES)
        self.assertEqual(delivered, Counter(NotifySomeoneSurrender=2, NotifyTeamSurrender=1,
                                            NotifyGameOver=1))


class LateLaneTests(unittest.TestCase):
    def late_pair(self, late_at):
        shared, gateways = playing_pair()
        first, second = gateways
        runtime = first.sessions.current.gameplay.runtime
        lane = runtime.lanes[12]
        runtime.unregister_lane(12)
        first.sessions.current.gameplay.update(first.sessions.current, first.hall, late_at)
        runtime.register_lane(lane.movement, lane.faction, intro_layers=IntroLayers(),
                              fountain=lane.fountain, wall_origin=lane.wall_origin,
                              assets=lane.assets)
        return shared, gateways

    def tiles(self, frames):
        return [unpack(frame) for name, frame in frames if name == 'NotifySetParentTile']

    def test_late_lane_does_not_refan_computer_tiles(self):
        """F2: computer tiles are match-global and fan out once per layer."""
        _, gateways = self.late_pair(2000)
        first, second = gateways
        s1, s2 = first.sessions.current, second.sessions.current
        self.assertEqual(self.tiles(s1.gameplay.update(s1, first.hall, 2066)), [])
        late = self.tiles(s2.gameplay.update(s2, second.hall, 2066))
        self.assertEqual(Counter(unit(values) for values in late),
                         Counter({guid: 1 for guid in [12] + list(range(13, 21))}))
        self.assertTrue(all(values[1] == 3 for values in late))

    def test_mixed_layer_batch_stamps_each_lane_with_its_own_layer(self):
        """F2: one frame where one lane reaches layer 0 and a late lane layer 3."""
        _, gateways = self.late_pair(6934)
        first, second = gateways
        s1, s2 = first.sessions.current, second.sessions.current
        own = [values for values in self.tiles(s1.gameplay.update(s1, first.hall, 7000))
               if unit(values) == 11]
        self.assertEqual([values[1] for values in own], [0])
        late = [values for values in self.tiles(s2.gameplay.update(s2, second.hall, 7000))
                if unit(values) == 12]
        self.assertEqual([values[1] for values in late], [3, 0])


if __name__ == '__main__':
    unittest.main()
