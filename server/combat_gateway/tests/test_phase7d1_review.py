import unittest

from server.combat_gateway.tests.test_peer_layers import playing_pair
from server.combat_gateway.tests.test_selection_accept import unpack


class Phase7D1ReviewTests(unittest.TestCase):
    @unittest.expectedFailure
    def test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit(self):
        # Review finding: owner-only layer fanout leaves a peer that disconnects before
        # 1000/7000 ms with no layer-3/layer-0 transition on the survivor's client.
        shared, (first, second) = playing_pair()
        peer = second.sessions.current
        peer.gameplay.update(peer, second.hall, 500)
        shared.disconnect_gateway(second, peer)
        session = first.sessions.current
        frames = session.gameplay.update(session, first.hall, 8000)
        first.sent.clear()
        shared.flush(first)
        tiles = [unpack(frame) for name, frame in frames if name == 'NotifySetParentTile']
        tiles += [values for name, values in first.sent if name == 'NotifySetParentTile']
        peer_guid = str(peer.gameplay.movement.unit_guid).encode()
        self.assertEqual([values[1] for values in tiles if values[0].data == peer_guid], [3, 0])
