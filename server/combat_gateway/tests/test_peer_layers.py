import unittest
from types import SimpleNamespace

import msgpack

from server.combat_gateway.actors import create_actors
from server.combat_gateway.collision import MapGrid
from server.combat_gateway.gameplay_start import GameplayStart
from server.combat_gateway.loading import Loading
from server.combat_gateway.map_init import map_init_frame
from server.combat_gateway.pregame import Pregame
from server.combat_gateway.startup import Startup
from server.combat_gateway.static_world import StaticWorld
from server.combat_gateway.tests.test_loading_boundary import progress
from server.combat_gateway.tests.test_movement import intent
from server.combat_gateway.tests.test_paired_match import selecting_pair
from server.combat_gateway.tests.test_selection_accept import unpack


def playing_pair():
    shared, gateways = selecting_pair()
    root = MapGrid(-600, -600, 4, 300, 300, bytes(90000))
    well = MapGrid(-600, -600, 4, 300, 300, bytes(90000), layer=3)
    assets = SimpleNamespace(grid=lambda faction, layer: well if layer else root)
    for gateway in gateways:
        session, hall = gateway.sessions.current, gateway.hall
        selection = session.selection
        for index, guid in enumerate(session.expected_humans(hall)):
            member = selection.members[guid.encode()]
            member[7], member[6], member[12] = 1001 + index, 2, {}
        selection.schedule_ai(1000)
        selection.update_ai(session, hall, 5000)
        selection.update_ai(session, hall, 7000)
        selection.finish_selection(session, hall, 7000)
        selection.enter_end(session, hall, 27000)
        loading, _ = Loading.start(session, hall, 27000)
        loading.receive(progress([session.member_guid, 487]), session, hall, complete=True)
        for guid in loading.progress:
            loading.progress[guid] = 100
        startup = Startup.create(session, hall)
        startup.start(session, hall)
        create_actors(session, hall)
        world = StaticWorld.create(session, hall)
        world.create_heroes(session, hall)
        world.create_buildings(session, hall)
        world.init_grasses(session, hall)
        map_init_frame(session, hall)
        Pregame.create(session, hall).continue_startup(session, hall)
        session.gameplay = start = GameplayStart()
        start.release(session, hall)
        start.post_start(session, hall)
        start.loaded(session, hall)
        start.start_loop(session, hall, 0, movement=True, mapper_assets=assets)
    return shared, gateways


class PeerLayerTests(unittest.TestCase):
    def test_moved_peer_layer_uses_own_authoritative_position_on_both_deadlines(self):
        # 7G-2A owner-approved supersession: one match clock makes the intro-layer
        # transition a match event, so every lane's position must already be current
        # when the first session poll advances the shared frame. The pre-7G-2A body
        # is preserved at analysis/phase7g2a-match-runtime/historical/.
        shared, gateways = playing_pair()
        for deadline in (1000, 7000):
            positions = []
            for index, gateway in enumerate(gateways):
                session = gateway.sessions.current
                movement = session.gameplay.movement
                movement.x = movement.mapper.x = -470. + index * 10 + deadline / 1000
                movement.z = movement.mapper.z = -490. + index * 5
                positions.append((movement.x, movement.z))
            for index, gateway in enumerate(gateways):
                session = gateway.sessions.current
                movement = session.gameplay.movement
                before = positions[index]
                frames = session.gameplay.update(session, gateway.hall, deadline)
                tiles = [(name, frame) for name, frame in frames if name == 'NotifySetParentTile']
                self.assertEqual(len(tiles), 9)
                own = next(frame for _, frame in tiles if unpack(frame)[0] ==
                           msgpack.ExtType(43, str(movement.unit_guid).encode()))
                self.assertEqual(unpack(own)[2:4], list(before))
                peer_guid = 12 if movement.unit_guid == 11 else 11
                self.assertNotIn(msgpack.ExtType(43, str(peer_guid).encode()),
                                 [unpack(frame)[0] for _, frame in tiles])
                for name, frame in tiles:
                    shared.sent(gateway, name, frame)
            for gateway in gateways:
                gateway.sent.clear()
                shared.flush(gateway)
                self.assertEqual(len(gateway.sent), 1)
                name, values = gateway.sent[0]
                self.assertEqual(name, 'NotifySetParentTile')
                peer = gateways[1] if gateway is gateways[0] else gateways[0]
                movement = peer.sessions.current.gameplay.movement
                self.assertEqual(values[0], msgpack.ExtType(43, str(movement.unit_guid).encode()))
                self.assertEqual(values[2:4], [movement.x, movement.z])
                self.assertEqual(values[1], 3 if deadline == 1000 else 0)

    def test_stopped_peer_position_is_delivered_when_idle12_is_silent(self):
        shared, gateways = playing_pair()
        first, second = gateways
        session = first.sessions.current
        start, movement = session.gameplay, session.gameplay.movement
        movement.receive(intent(data=[0, 0]), 0)
        movement.update(66, 66, 66)
        movement.receive(intent(action=2, data=None), 66)
        self.assertIsNotNone(movement.update(67, 133, 133))
        frames = start.update(session, first.hall, 1000)
        self.assertFalse(any(name == 'NotifyPosToAllList' for name, _ in frames))
        for name, frame in frames:
            shared.sent(first, name, frame)
        shared.flush(second)
        tiles = [values for name, values in second.sent if name == 'NotifySetParentTile']
        self.assertEqual(len(tiles), 1)
        self.assertEqual(tiles[0][2:4], [movement.x, movement.z])
        self.assertNotEqual(tiles[0][2], -495.)

    def test_crossed_deadlines_keep_order_without_duplicate_ai_fanout(self):
        shared, gateways = playing_pair()
        first, second = gateways
        session = first.sessions.current
        frames = session.gameplay.update(session, first.hall, 8000)
        tiles = [(name, frame) for name, frame in frames if name == 'NotifySetParentTile']
        self.assertEqual(len(tiles), 18)
        for name, frame in tiles:
            shared.sent(first, name, frame)
        shared.flush(second)
        self.assertEqual([values[1] for name, values in second.sent], [3, 0])
        shared.flush(second)
        self.assertEqual(len(second.sent), 2)
