import json
from pathlib import Path
import selectors
import socket
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

import msgpack

from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.rpc import CALLBACK_INDEX, LOGIN_INDEX, player_login, session_callback
from server.combat_gateway.session import Sessions, connect_request
from server.combat_gateway.transport import CombatTransport
from server.combat_gateway import server
from server.dev_gateway.activities import rpc_index
from server.dev_gateway.allocation import Allocation, CombatEndpoint
from server.dev_gateway.framing import Frame, FrameParser, MAX_BODY
from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.protocol import bytes_field, decode, encode_varint, serialize_connect_reply
from server.dev_gateway.transport import CompressedStream
from server.persistence.guests import GuestPlayer, initial_profile


def connect_frame(**changes):
    values = dict(type=0, deviceid=b'a' * 24, entityid=PLAYER_ENTITY_ID,
                  authmsg=b'synthetic-udid', dstn=b'game_1')
    values.update(changes)
    payload = b'\x10' + encode_varint(values.pop('type'))
    for number, key in ((3, 'deviceid'), (4, 'entityid'), (5, 'authmsg'), (6, 'dstn')):
        payload += bytes_field(number, values[key])
    return Frame(2, payload)


def hall():
    allocation = Allocation('4d53574d4150303030303031', 6, 'team', [PLAYER_ENTITY_ID.hex()],
                            CombatEndpoint(1, '127.0.0.1', 22105), state='HANDED_OFF')
    return SimpleNamespace(allocations=SimpleNamespace(current=allocation),
                           player=GuestPlayer(2, 2, 4, initial_profile()))


def login_frame(session, data_changes=None, service_subid=1, entity_id=PLAYER_ENTITY_ID, method=LOGIN_INDEX):
    data = dict(map_guid=session.allocation.map_guid, is_reconnect=False, is_watch=False,
                watch_guid=None, d_i={'udid': session.udid}, hs=0, use_kcp=False)
    data.update(data_changes or {})
    entity = bytes_field(2, entity_id) + bytes_field(3, b'\x10' + encode_varint(method << 1))
    entity += bytes_field(4, msgpack.packb({b'data': data}, use_bin_type=True))
    service = bytes_field(1, b'CombatService') + b'\x10' + encode_varint(service_subid)
    return Frame(4, bytes_field(1, entity) + bytes_field(2, service) + b'\x18\x00')


def new_session():
    return Sessions(hall()).connect(connect_request(connect_frame()))


class CombatRequestTests(unittest.TestCase):
    def test_decode_fresh_combat_connect(self):
        request = connect_request(connect_frame())
        self.assertEqual(request['entityid'], PLAYER_ENTITY_ID)
        self.assertEqual(request['dstn'], b'game_1')
        self.assertEqual(request['authmsg'], b'synthetic-udid')

    def test_entity_player_device_and_type_validation(self):
        for change in ({'entityid': b'OTHERPLAYER1'}, {'deviceid': b'bad'}, {'authmsg': b''},
                       {'type': 1}, {'type': 2}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                connect_request(connect_frame(**change))

    def test_malformed_protobuf_and_wrong_gate(self):
        for frame in (Frame(3, b''), Frame(2, b''), Frame(2, b'\x1a\x10x'),
                      Frame(2, connect_frame().payload + b'\x10\x00')):
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                connect_request(frame)

    def test_no_active_allocation_is_rejected(self):
        owner = hall()
        owner.allocations.current = None
        with self.assertRaises(ValueError):
            Sessions(owner).connect(connect_request(connect_frame()))

    def test_destination_and_membership_bind_to_hall_allocation(self):
        with self.assertRaises(ValueError):
            Sessions(hall()).connect(connect_request(connect_frame(dstn=b'game_2')))
        owner = hall()
        owner.allocations.current.humans.clear()
        with self.assertRaises(ValueError):
            Sessions(owner).connect(connect_request(connect_frame()))

    def test_session_player_and_match_association(self):
        session = new_session()
        value = session.snapshot()
        self.assertEqual((value['aid'], value['role_guid'], value['region']), (2, 2, 4))
        self.assertEqual((value['match_id'], value['subid'], value['group_guid']), (6, 1, 'team'))
        self.assertFalse(value['persisted'])
        self.assertNotIn('synthetic-udid', json.dumps(value))

    def test_duplicate_connect_rejected_and_disconnect_releases_state(self):
        registry = Sessions(hall())
        session = registry.connect(connect_request(connect_frame()))
        with self.assertRaises(ValueError):
            registry.connect(connect_request(connect_frame()))
        registry.close()
        self.assertIsNone(registry.current)
        self.assertEqual(session.state, 'CLOSED')
        self.assertEqual(session.udid, b'')
        self.assertEqual(session.verify_code, b'')
        self.assertEqual(registry.hall.allocations.current.state, 'HANDED_OFF')


class CombatTransportTests(unittest.TestCase):
    def test_plain_first_frame_fragmented_at_every_split(self):
        raw = connect_frame().encode()
        for split in range(len(raw) + 1):
            transport = CombatTransport()
            self.assertEqual(transport.feed(raw[:split]) + transport.feed(raw[split:]), [connect_frame()])
            self.assertTrue(transport.active)

    def test_first_reply_is_compressed_connected(self):
        transport = CombatTransport()
        with self.assertRaises(ValueError):
            transport.encode(Frame(2, serialize_connect_reply()))
        transport.feed(connect_frame().encode())
        reply = Frame(2, serialize_connect_reply())
        self.assertEqual(reply.encode().hex(), '0400000002001001')
        wire = transport.encode(reply)
        self.assertEqual(wire.hex(), '4889626160606062106004000000ffff')
        self.assertEqual(zlib.decompressobj().decompress(wire), reply.encode())
        self.assertEqual(decode(reply.payload, 'ConnectServerReply'), {'type': 1})

    def test_coalesced_plain_and_compressed_data(self):
        writer = CompressedStream()
        later = Frame(4, b'following-rpc')
        raw = connect_frame().encode() + writer.encode(later.encode())
        for split in range(len(raw) + 1):
            transport = CombatTransport()
            self.assertEqual(transport.feed(raw[:split]) + transport.feed(raw[split:]), [connect_frame(), later])

    def test_hall_and_combat_compressors_are_independent_and_persistent(self):
        transport, hall_writer = CombatTransport(), CompressedStream()
        transport.feed(connect_frame().encode())
        combat_reader, hall_reader = CompressedStream(), CompressedStream()
        for frame in (Frame(2, b'\x10\x01'), Frame(5, b'a' * 200), Frame(5, b'b' * 300)):
            self.assertEqual(combat_reader.decode(transport.encode(frame)), frame.encode())
            self.assertEqual(hall_reader.decode(hall_writer.encode(frame.encode())), frame.encode())

    def test_malformed_frame_lengths_and_streams(self):
        for size in (0, 1, MAX_BODY + 1):
            with self.subTest(size=size), self.assertRaises(ValueError):
                CombatTransport().feed(struct.pack('<I', size))
        transport = CombatTransport()
        transport.feed(connect_frame().encode())
        with self.assertRaises(zlib.error):
            transport.feed(b'not-zlib')

    def test_incomplete_disconnect(self):
        for raw in (b'\x04', connect_frame().encode()[:-1]):
            transport = CombatTransport()
            transport.feed(raw)
            with self.assertRaises(ValueError):
                transport.finish()


class CombatRpcTests(unittest.TestCase):
    def test_indices_and_callback_parameter_names_types(self):
        self.assertEqual(CALLBACK_INDEX, 81488578)
        self.assertEqual(LOGIN_INDEX, 1790729274)
        session = new_session()
        frame = session_callback(session, 1700000000000)
        fields = decode(frame.payload, 'EntityMessage')
        self.assertEqual(fields['id'], PLAYER_ENTITY_ID)
        self.assertEqual(fields['method'], {'index': CALLBACK_INDEX})
        values = msgpack.unpackb(fields['parameters'], raw=False)
        self.assertEqual(set(values), {'map', 'stub', 'code', 'time'})
        self.assertEqual(values['map'], session.allocation.map_guid.encode())
        self.assertEqual(values['stub'], 1)
        self.assertIsInstance(values['code'], bytes)
        self.assertNotIn(b'-', values['code'])
        self.assertEqual(values['time'], 1700000000000)

    def test_verification_code_is_session_owned_and_deterministic(self):
        first, second = new_session(), new_session()
        self.assertEqual(first.verify_code, second.verify_code)
        self.assertNotIn(first.udid, first.verify_code)

    def test_decode_first_login_service_routing_and_binary_keys(self):
        session = new_session()
        session.state = 'SESSION_SENT'
        value = player_login(login_frame(session), session)
        self.assertEqual((value['method'], value['method_index']), ('PlayerLoginCombat', LOGIN_INDEX))
        self.assertEqual((value['service_type'], value['service_subid']), ('CombatService', 1))
        self.assertEqual(value['parameters']['data']['map_guid'], session.allocation.map_guid)
        self.assertEqual(session.state, 'LOGIN_CAPTURED')

    def test_login_requires_callback_and_rejects_duplicates(self):
        session = new_session()
        with self.assertRaises(ValueError):
            player_login(login_frame(session), session)
        session.state = 'SESSION_SENT'
        player_login(login_frame(session), session)
        with self.assertRaises(ValueError):
            player_login(login_frame(session), session)

    def test_login_rejects_wrong_instance_entity_map_and_device(self):
        for changes in ({'service_subid': 2}, {'entity_id': b'OTHERPLAYER1'},
                        {'data_changes': {'map_guid': 'wrong'}},
                        {'data_changes': {'d_i': {'udid': 'other'}}},
                        {'data_changes': {'is_reconnect': True}}):
            session = new_session()
            session.state = 'SESSION_SENT'
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                player_login(login_frame(session, **changes), session)

    def test_unrelated_rpc_is_not_login(self):
        session = new_session()
        self.assertIsNone(player_login(Frame(3, b''), session))
        self.assertIsNone(player_login(login_frame(session, method=rpc_index('Other')), session))

    def test_native_service_guid_is_int32_not_zigzag(self):
        self.assertEqual(decode(b'\x0a\x01x\x10\x01', 'ServiceId')['service_guid'], 1)
        self.assertEqual(decode(b'\x0a\x01x\x10' + encode_varint(0xffffffffffffffff), 'ServiceId')['service_guid'], -1)


class CombatSocketTests(unittest.TestCase):
    def start(self, stage):
        self.selector = selectors.DefaultSelector()
        self.events, self.saved = [], {}
        self.gateway = CombatGateway('127.0.0.1', 0, hall(),
            lambda event, **values: self.events.append(dict(event=event, **values)) or self.events[-1],
            lambda name, value: self.saved.update({name: value}), stage)
        self.gateway.open(self.selector)
        self.client = socket.create_connection(self.gateway.tcp.getsockname())
        self.client.settimeout(1)
        self.pump()

    def pump(self):
        for key, _ in self.selector.select(.05):
            self.gateway.handle(self.selector, key.fileobj, key.data)

    def tearDown(self):
        if hasattr(self, 'client'):
            self.client.close()
            self.gateway.close()
            self.selector.close()

    def test_connect_only_sends_one_reply_no_speculative_callback(self):
        self.start('connect')
        self.client.sendall(connect_frame().encode())
        self.pump()
        self.assertEqual(CompressedStream().decode(self.client.recv(1024)), Frame(2, b'\x10\x01').encode())
        self.assertEqual([e['method'] for e in self.events if e['event'] == 'combat_response'], ['connect_reply'])
        self.assertEqual(self.gateway.sessions.current.state, 'CONNECTED')

    def test_session_callback_then_login_is_captured_unanswered(self):
        self.start('session')
        self.client.sendall(connect_frame().encode())
        self.pump()
        stream, parser = CompressedStream(), FrameParser()
        frames = parser.feed(stream.decode(self.client.recv(4096)))
        while len(frames) < 2:
            frames.extend(parser.feed(stream.decode(self.client.recv(4096))))
        self.assertEqual([f.method_index for f in frames], [2, 5])
        session = self.gateway.sessions.current
        self.client.sendall(stream.encode(login_frame(session).encode()))
        self.pump()
        self.assertEqual(self.gateway.stop_reason, 'player_login_combat_captured')
        self.assertIn('player_login_combat_private.json', self.saved)
        self.assertEqual(len([e for e in self.events if e['event'] == 'combat_response']), 2)

    def test_malformed_connection_closes_only_combat(self):
        self.start('connect')
        self.client.sendall(connect_frame(entityid=b'OTHERPLAYER1').encode())
        self.pump()
        self.assertIsNone(self.gateway.client)
        self.assertEqual(self.gateway.hall.allocations.current.state, 'HANDED_OFF')
        self.assertIsNone(self.gateway.sessions.current)

    def test_duplicate_socket_is_rejected(self):
        self.start('connect')
        with socket.create_connection(self.gateway.tcp.getsockname()) as duplicate:
            self.pump()
            duplicate.settimeout(1)
            self.assertEqual(duplicate.recv(1), b'')
        self.assertIn('combat_duplicate_connection_rejected', [e['event'] for e in self.events])

    def test_duplicate_connect_frame_closes_combat_and_clears_session(self):
        self.start('connect')
        self.client.sendall(connect_frame().encode())
        self.pump()
        self.client.recv(1024)
        stream = CompressedStream()
        self.client.sendall(stream.encode(connect_frame().encode()))
        self.pump()
        self.assertIsNone(self.gateway.client)
        self.assertIsNone(self.gateway.sessions.current)

    def test_client_disconnect_clears_session_and_preserves_allocation(self):
        self.start('connect')
        self.client.sendall(connect_frame().encode())
        self.pump()
        session = self.gateway.sessions.current
        self.client.close()
        self.pump()
        self.assertEqual(session.state, 'CLOSED')
        self.assertIsNone(self.gateway.sessions.current)
        self.assertEqual(self.gateway.hall.allocations.current.state, 'HANDED_OFF')

    def test_no_application_dispatch_after_captured_login(self):
        self.start('session')
        self.client.sendall(connect_frame().encode())
        self.pump()
        self.client.recv(4096)
        stream = CompressedStream()
        session = self.gateway.sessions.current
        self.client.sendall(stream.encode(login_frame(session).encode()))
        self.pump()
        self.client.sendall(stream.encode(login_frame(session).encode()))
        with patch('server.combat_gateway.gateway.player_login', side_effect=AssertionError('past boundary')):
            self.pump()
        self.assertIsNotNone(self.gateway.client)
        self.assertIn('combat_boundary_packet_ignored', [e['event'] for e in self.events])


class CombatCliTests(unittest.TestCase):
    def test_dedicated_cli_injects_separate_gateway_and_retains_hall_flow(self):
        args = ['combat-gateway', '--bind', '127.0.0.1', '--project-guest-device', 'test', '--stage', 'session',
                '--out', str(server.ROOT / 'analysis/phase7b-combat-login/private/cli-test')]
        with patch('sys.argv', args), patch.object(server, 'database_url', return_value='test'), \
                patch.object(server, 'migrate'), patch.object(server, 'GuestBridge'), \
                patch.object(server.hall_server, 'run', return_value=0) as run:
            self.assertEqual(server.main(), 0)
            self.assertEqual(run.call_args.kwargs['match'], ('handoff', 22105))
            self.assertTrue(callable(run.call_args.kwargs['combat_factory']))


if __name__ == '__main__':
    unittest.main()
