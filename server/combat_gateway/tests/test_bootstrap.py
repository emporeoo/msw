import copy
import selectors
import socket
import time
import unittest
from types import SimpleNamespace

import msgpack

from server.combat_gateway.battle_bootstrap import BattleBootstrap, INIT_OPCODE
from server.combat_gateway.tests.test_combat import new_session, connect_frame, login_frame
from server.combat_gateway.gateway import CombatGateway
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.transport import CompressedStream
from server.dev_gateway.protocol import decode
from server.dev_gateway.player import PLAYER_ENTITY_ID


def context():
    session = new_session()
    session.state = 'LOGIN_CAPTURED'
    team = SimpleNamespace(guid=session.allocation.group_guid, match_id=6, mode_id=121,
        members=[dict(guid=PLAYER_ENTITY_ID.hex(), slot=0, is_robot=False)])
    request = SimpleNamespace(group_guid=team.guid, match_id=6, state='MATCHED')
    hall = SimpleNamespace(player=session.player, allocations=SimpleNamespace(current=session.allocation),
        teams=SimpleNamespace(current=team), match_requests=SimpleNamespace(current=request))
    return session, hall


class BattleBootstrapTests(unittest.TestCase):
    def test_contract_and_wire_target(self):
        session, hall = context()
        battle = BattleBootstrap.create(session, hall)
        frame = battle.frame()
        self.assertEqual(INIT_OPCODE, 223)
        self.assertEqual(frame.method_index, 8)
        values = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False,
                                 strict_map_key=False)
        info, faction, factions, opcode = values
        self.assertEqual((faction, factions, opcode), (1, [1, 2], 223))
        self.assertEqual(info[b'guid'], session.allocation.map_guid.encode())
        self.assertEqual(info[b'map'], b'pvp_5v5_match_pre_com')
        self.assertEqual((info[b'match_id'], info[b'type'], info[b'stat'], info[b'slot']), (6, 1, 1, 5))
        self.assertEqual(len(info[b'mem']), 1)
        human = info[b'mem'][0]
        self.assertEqual((human[0], human[4], human[5], human[11], human[28]),
                         (PLAYER_ENTITY_ID.hex().encode(), 1, 0, 1, 2))
        self.assertNotIn(b'select_type', info)
        self.assertNotIn(b'hero', human)

    def test_no_profile_or_allocation_mutation(self):
        session, hall = context()
        profile = copy.deepcopy(session.player.profile)
        allocation = copy.deepcopy(session.allocation)
        battle = BattleBootstrap.create(session, hall)
        battle.frame()
        self.assertEqual(profile, session.player.profile)
        self.assertEqual(allocation, session.allocation)
        self.assertFalse(battle.snapshot()['persisted'])

    def test_login_and_current_allocation_required(self):
        for change in ('login', 'allocation', 'state', 'human', 'player'):
            session, hall = context()
            if change == 'login':
                session.state = 'SESSION_SENT'
            elif change == 'allocation':
                hall.allocations.current = copy.deepcopy(session.allocation)
            elif change == 'state':
                session.allocation.state = 'CONFIRMING'
            elif change == 'human':
                session.allocation.humans = ['other']
            else:
                hall.player = copy.deepcopy(session.player)
            with self.subTest(change=change), self.assertRaises(ValueError):
                BattleBootstrap.create(session, hall)

    def test_wrong_mode_team_request_or_slot_rejected(self):
        for change in ('match', 'mode', 'group', 'request', 'slot', 'robot', 'extra'):
            session, hall = context()
            if change == 'match':
                session.allocation.match_id = 13
            elif change == 'mode':
                hall.teams.current.mode_id = 122
            elif change == 'group':
                hall.teams.current.guid = 'other'
            elif change == 'request':
                hall.match_requests.current.group_guid = 'other'
            elif change == 'slot':
                hall.teams.current.members[0]['slot'] = 1
            elif change == 'robot':
                hall.teams.current.members[0]['is_robot'] = True
            else:
                hall.teams.current.members.append(dict(hall.teams.current.members[0]))
            with self.subTest(change=change), self.assertRaises(ValueError):
                BattleBootstrap.create(session, hall)

    def test_duplicate_and_disconnect(self):
        session, hall = context()
        battle = BattleBootstrap.create(session, hall)
        battle.sent(session)
        self.assertEqual(session.state, 'BOOTSTRAP_SENT')
        with self.assertRaises(ValueError):
            battle.sent(session)
        with self.assertRaises(ValueError):
            BattleBootstrap.create(session, hall)
        session.close()
        self.assertIsNone(session.bootstrap)
        self.assertEqual(session.state, 'CLOSED')


class BootstrapSocketTests(unittest.TestCase):
    def setUp(self):
        _, owner = context()
        self.events, self.saved = [], {}
        self.selector = selectors.DefaultSelector()

        def emit(name, **values):
            value = dict(event=name, **values)
            self.events.append(value)
            return value

        self.gateway = CombatGateway('127.0.0.1', 0, owner, emit, self.saved.__setitem__, 'bootstrap')
        self.gateway.open(self.selector)
        self.client = socket.create_connection(self.gateway.tcp.getsockname())
        self.client.settimeout(1)
        self.stream = CompressedStream()
        self.pump()
        self.client.sendall(connect_frame().encode())
        self.pump()
        self.frames = FrameParser()
        replies = self.frames.feed(self.stream.decode(self.client.recv(4096)))
        while len(replies) < 2:
            replies.extend(self.frames.feed(self.stream.decode(self.client.recv(4096))))
        self.assertEqual([f.method_index for f in replies], [2, 5])

    def pump(self):
        for key, _ in self.selector.select(.1):
            self.gateway.handle(self.selector, key.fileobj, key.data)

    def tearDown(self):
        self.client.close()
        self.gateway.close()
        self.selector.close()

    def test_one_notify_after_validated_login_then_strict_stop(self):
        session = self.gateway.sessions.current
        self.client.sendall(self.stream.encode(login_frame(session).encode()))
        self.pump()
        replies = self.frames.feed(self.stream.decode(self.client.recv(4096)))
        self.assertEqual([f.method_index for f in replies], [8])
        self.assertEqual(session.state, 'BOOTSTRAP_SENT')
        self.assertEqual(self.gateway.stop_reason, 'battle_bootstrap_sent')
        self.client.sendall(self.stream.encode(login_frame(session).encode()))
        self.pump()
        self.assertEqual([e['method'] for e in self.events if e['event'] == 'combat_response'],
                         ['connect_reply', 'ConnectCombatSuccCb', 'NotifyInitCombatGame'])
        self.assertIn('combat_boundary_packet_ignored', [e['event'] for e in self.events])
        self.gateway.stop_at = time.monotonic() - 1
        self.gateway.poll()
        self.assertIsNone(session.bootstrap)
        self.assertEqual(self.gateway.hall.allocations.current.state, 'HANDED_OFF')

    def test_wrong_login_map_sends_no_bootstrap(self):
        session = self.gateway.sessions.current
        self.client.sendall(self.stream.encode(login_frame(session, {'map_guid': 'other'}).encode()))
        self.pump()
        self.assertIsNone(self.gateway.sessions.current)
        self.assertEqual(len([e for e in self.events if e['event'] == 'combat_response']), 2)

    def test_stale_hall_allocation_sends_no_bootstrap(self):
        session = self.gateway.sessions.current
        self.gateway.hall.allocations.current = None
        self.client.sendall(self.stream.encode(login_frame(session).encode()))
        self.pump()
        self.assertIsNone(self.gateway.sessions.current)
        self.assertEqual(len([e for e in self.events if e['event'] == 'combat_response']), 2)
