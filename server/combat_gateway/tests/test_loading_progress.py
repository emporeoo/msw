import copy
import math
import time
import unittest

import msgpack

from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.loading import Loading
from server.combat_gateway.tests import test_selection_accept as acceptance
from server.combat_gateway.tests.test_loading_boundary import complete, progress
from server.combat_gateway.tests.test_selection_accept import confirmation, request_frame_guid, unpack
from server.combat_gateway.tests.test_hero_select import request_frame
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field


def loading_session():
    _, session, hall = complete()
    loading, _ = Loading.start(session, hall, 27000)
    return loading, session, hall


def finish():
    return progress([request_frame_guid(), 487])


class LoadingProgressTests(unittest.TestCase):
    def test_integer_float_and_exact_bin_guid_227(self):
        loading, session, hall = loading_session()
        for pct in (0, 1, 33.5, 99, 100):
            with self.subTest(pct=pct):
                request, frame = loading.receive(progress([request_frame_guid(), pct, 486]), session, hall)
                self.assertEqual((frame.method_index, unpack(frame)), (8, [request_frame_guid(), pct, 227]))
                self.assertTrue(request['acknowledged'])
                self.assertEqual(loading.progress[request_frame_guid()], min(99, pct))
                self.assertFalse(loading.all_loaded(session, hall))
        self.assertEqual(frame.encode().hex(),
            '2200000008000a1e93c41834643533353734633466343734393465333033303330333164cce3')

    def test_repeats_and_regressions_follow_original_handler(self):
        loading, session, hall = loading_session()
        for pct in (50, 50, 30, 99, 100, 0):
            _, response = loading.receive(progress([request_frame_guid(), pct, 486]), session, hall)
            self.assertIsNotNone(response)
            self.assertEqual(loading.progress[request_frame_guid()], min(99, pct))

    def test_invalid_percentages_do_not_mutate(self):
        for pct in (True, False, None, '1', b'1', [], -1, 100.001, math.nan, math.inf, -math.inf):
            loading, session, hall = loading_session()
            before = loading.snapshot()
            with self.subTest(pct=pct), self.assertRaises(ValueError):
                loading.receive(progress([request_frame_guid(), pct, 486]), session, hall)
            self.assertEqual(loading.snapshot(), before)

    def test_stale_owner_allocation_map_and_roster_rejected(self):
        for change in ('owner', 'allocation', 'player', 'map', 'status', 'state', 'detached',
                       'roster', 'ai', 'role', 'handedoff', 'human'):
            loading, session, hall = loading_session()
            guid = request_frame_guid()
            if change == 'owner': session = copy.copy(session)
            if change == 'allocation': hall.allocations.current = copy.copy(session.allocation)
            if change == 'player': hall.player = copy.copy(session.player)
            if change == 'map': session.bootstrap.game_info[b'guid'] = b'other'
            if change == 'status': session.bootstrap.game_info[b'stat'] = 4
            if change == 'state': session.state = 'CLOSED'
            if change == 'detached': session.loading = None
            if change == 'roster': session.bootstrap.game_info[b'mem'].remove(session.selection.members[guid])
            if change == 'ai': session.selection.members[guid][4] = 2
            if change == 'role': session.selection.members[guid][28] += 1
            if change == 'handedoff': session.allocation.state = 'CANCELLED'
            if change == 'human': session.allocation.humans = ['other']
            before = loading.snapshot()
            for request in (progress(), finish()):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    loading.receive(request, session, hall, complete=True)
                self.assertEqual(loading.snapshot(), before)

    def test_malformed_wrappers_and_parameters_rejected(self):
        guid = request_frame_guid()
        for values in ([guid, 486], [guid, 0, 0, 486], [guid.decode(), 0, 486],
                       [b'other', 0, 486], [msgpack.ExtType(47, guid), 0, 486],
                       [guid, 0, 487], [guid.decode(), 487], [b'other', 487],
                       [guid, True], [], {}, [[guid, 0, 486], 486]):
            loading, session, hall = loading_session()
            with self.subTest(values=values), self.assertRaises(ValueError):
                loading.receive(progress(values), session, hall, complete=True)
            self.assertIsNone(loading.completion)

    def test_duplicate_protobuf_and_concatenated_msgpack_rejected(self):
        valid = progress()
        for payload in (valid.payload * 2, bytes_field(1, b'\xc1'),
                        bytes_field(1, b'\x92'),
                        bytes_field(1, msgpack.packb([request_frame_guid(), 0, 486]) + b'\x00')):
            loading, session, hall = loading_session()
            before = loading.snapshot()
            with self.assertRaises(ValueError):
                loading.receive(Frame(7, payload), session, hall)
            self.assertEqual(loading.snapshot(), before)

    def test_ai_ready_without_ai_packets_or_227(self):
        loading, session, hall = loading_session()
        ai = [g for g, m in session.selection.members.items() if m[4] == 2]
        self.assertEqual(len(ai), 9)
        self.assertTrue(all(loading.progress[g] == 100 for g in ai))
        for opcode, args in ((486, [1]), (487, [])):
            with self.assertRaises(ValueError):
                loading.receive(progress([ai[0], *args, opcode]), session, hall, complete=True)
        loading.progress[ai[0]] = 0
        self.assertFalse(loading.all_loaded(session, hall))
        loading.receive(finish(), session, hall, complete=True)
        self.assertTrue(loading.all_loaded(session, hall))

    def test_capture_completion_leaves_human_99_and_not_created(self):
        loading, session, hall = loading_session()
        loading.receive(progress([request_frame_guid(), 100, 486]), session, hall)
        request, response = loading.receive(finish(), session, hall)
        self.assertEqual(request['parameters'], [request_frame_guid().decode()])
        self.assertFalse(request['acknowledged'])
        self.assertIsNone(response)
        self.assertFalse(loading.all_loaded(session, hall))
        self.assertEqual(loading.created_players, set())

    def test_completion_sets_100_created_with_no_extra_broadcast(self):
        loading, session, hall = loading_session()
        request, response = loading.receive(finish(), session, hall, complete=True)
        self.assertTrue(request['acknowledged'])
        self.assertIsNone(response)
        self.assertEqual(loading.progress[request_frame_guid()], 100)
        self.assertEqual(loading.created_players, {request_frame_guid()})
        self.assertTrue(loading.all_loaded(session, hall))
        self.assertEqual(session.bootstrap.game_info[b'stat'], 3)

    def test_completion_is_terminal_for_bounded_session(self):
        loading, session, hall = loading_session()
        loading.receive(finish(), session, hall, complete=True)
        for request in (finish(), progress()):
            with self.assertRaises(ValueError): loading.receive(request, session, hall, complete=True)
            self.assertEqual(loading.progress[request_frame_guid()], 100)

    def test_disconnect_clears_completion_and_created_flags(self):
        loading, session, hall = loading_session()
        loading.receive(finish(), session, hall, complete=True)
        session.close()
        self.assertEqual(loading.progress, {})
        self.assertEqual(loading.created_players, set())
        self.assertIsNone(loading.completion)
        self.assertIsNone(session.loading)

    def test_loading_never_mutates_persistent_player_or_allocation(self):
        loading, session, hall = loading_session()
        player = copy.deepcopy(session.player)
        allocation = copy.deepcopy(session.allocation)
        loading.receive(progress([request_frame_guid(), 100, 486]), session, hall)
        loading.receive(finish(), session, hall, complete=True)
        self.assertEqual(session.player, player)
        self.assertEqual(session.allocation, allocation)
        self.assertFalse(loading.snapshot()['persisted'])

    def test_non_loading_traffic_does_not_mutate(self):
        loading, session, hall = loading_session()
        before = loading.snapshot()
        for frame in (Frame(4, b''), progress([None, False, 574]), progress([409])):
            self.assertEqual(loading.receive(frame, session, hall), (None, None))
        self.assertEqual(loading.snapshot(), before)

    def test_409_has_only_integer_opcode_and_no_payload(self):
        frame = notify_frame(409)
        self.assertEqual(frame.encode().hex(), '0800000008000a0491cd0199')
        self.assertEqual(unpack(frame), [409])


class LoadingProgressSocketTests(unittest.TestCase):
    setUp = acceptance.AcceptanceSocketTests.setUp
    tearDown = acceptance.AcceptanceSocketTests.tearDown
    pump = acceptance.AcceptanceSocketTests.pump
    start = acceptance.AcceptanceSocketTests.start
    read = acceptance.AcceptanceSocketTests.read

    def start_loading(self, stage):
        self.gateway.stage = stage
        self.start()
        self.client.sendall(self.stream.encode(request_frame().encode()))
        self.pump()
        self.read(1)
        self.client.sendall(self.stream.encode(confirmation().encode()))
        self.pump()
        self.read(1)
        selection = self.session.selection
        for guid in selection.ai_due: selection.ai_due[guid] = 0
        self.gateway.poll()
        self.read(9)
        for guid in selection.ai_due: selection.ai_due[guid] = 0
        self.gateway.poll()
        self.read(10)
        selection.deadline_ms = 0
        self.gateway.poll()
        self.assertEqual([unpack(f)[-1] for f in self.read(2)], [225, 1402])

    def test_progress_227_and_capture_genuine_completion_boundary(self):
        self.start_loading('progress')
        for pct in (0, 1, 33.5, 99, 100):
            self.client.sendall(self.stream.encode(progress([request_frame_guid(), pct, 486]).encode()))
            self.pump()
            self.assertEqual(unpack(self.read(1)[0]), [request_frame_guid(), pct, 227])
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.assertEqual(self.gateway.stop_reason, 'loading_completion_captured')
        self.assertFalse(self.saved['map_init_boundary.json']['all_required_loaded'])
        self.assertFalse(self.saved['loading_complete_request.json']['acknowledged'])

    def test_complete_stops_before_tick_actor_map_and_gameplay(self):
        self.start_loading('complete')
        self.client.sendall(self.stream.encode(progress([request_frame_guid(), 100, 486]).encode()))
        self.pump()
        self.assertEqual(unpack(self.read(1)[0])[-2:], [100, 227])
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.assertEqual(self.gateway.stop_reason, 'map_init_dependency_captured')
        boundary = self.saved['map_init_boundary.json']
        self.assertTrue(boundary['all_required_loaded'])
        self.assertEqual(boundary['opcode'], 235)
        self.assertFalse(boundary['map_init_sent'])
        before = len([e for e in self.events if e['event'] == 'combat_response'])
        for frame in (finish(), progress([409]), progress([b'invalid-map', 409])):
            self.client.sendall(self.stream.encode(frame.encode()))
            self.pump()
            self.gateway.poll()
        self.assertEqual(len([e for e in self.events if e['event'] == 'combat_response']), before)
        sent = [unpack(Frame(8, bytes.fromhex(e['plain_frame_hex'])[6:]))[-1]
                for e in self.events if e['event'] == 'combat_response' and e['gate_index'] == 8]
        self.assertFalse(set(sent) & {222, 228, 235, 409})
        self.gateway.stop_at = time.monotonic() - 1
        loading = self.session.loading
        self.gateway.poll()
        self.assertIsNone(self.gateway.sessions.current)
        self.assertEqual(loading.created_players, set())
