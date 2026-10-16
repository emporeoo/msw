import copy
import time
import unittest

from server.combat_gateway.startup import Startup
from server.combat_gateway.tests.test_loading_progress import loading_session, finish
from server.combat_gateway.tests import test_loading_progress as progress_tests
from server.combat_gateway.tests.test_selection_accept import unpack


def ready_session():
    loading, session, hall = loading_session()
    loading.receive(finish(), session, hall, complete=True)
    return loading, session, hall


class StartupTests(unittest.TestCase):
    def test_all_loaded_transition_resets_ticks_and_exact_initial_packet(self):
        _, session, hall = ready_session()
        startup = Startup.create(session, hall)
        startup.current_tick, startup.total_tick = 200, 300
        self.assertEqual(session.state, 'LOADING')
        frame = startup.start(session, hall)
        self.assertEqual(session.state, 'PLAYING')
        self.assertEqual(session.bootstrap.game_info[b'stat'], 4)
        self.assertEqual((startup.current_tick, startup.total_tick), (0, 0))
        self.assertEqual(unpack(frame), [0, [], True, 1, 235])
        self.assertEqual(frame.encode().hex(), '0b00000008000a07950090c301cceb')
        self.assertFalse(startup.snapshot()['recurring_sync'])

    def test_no_start_before_real_completion(self):
        loading, session, hall = loading_session()
        with self.assertRaises(ValueError): Startup.create(session, hall)
        loading.progress = {g: 100 for g in loading.progress}
        with self.assertRaises(ValueError): Startup.create(session, hall)
        self.assertIsNone(session.startup)

    def test_one_shot_and_stale_owner_guards(self):
        _, session, hall = ready_session()
        startup = Startup.create(session, hall)
        with self.assertRaises(ValueError): Startup.create(session, hall)
        with self.assertRaises(ValueError): startup.start(copy.copy(session), hall)
        startup.start(session, hall)
        with self.assertRaises(ValueError): startup.start(session, hall)

    def test_lost_readiness_does_not_enter_playing(self):
        loading, session, hall = ready_session()
        startup = Startup.create(session, hall)
        human = next(g for g, m in session.selection.members.items() if m[4] == 1)
        loading.progress[human] = 99
        with self.assertRaises(ValueError): startup.start(session, hall)
        self.assertEqual(session.state, 'LOADING')
        self.assertFalse(startup.startup_started)

    def test_cleanup_and_no_persistent_mutation(self):
        _, session, hall = ready_session()
        player, allocation = copy.deepcopy(session.player), copy.deepcopy(session.allocation)
        startup = Startup.create(session, hall)
        startup.start(session, hall)
        self.assertEqual(session.player, player)
        self.assertEqual(session.allocation, allocation)
        session.close()
        self.assertIsNone(session.startup)
        self.assertFalse(startup.startup_started)


class StartupSocketTests(unittest.TestCase):
    setUp = progress_tests.LoadingProgressSocketTests.setUp
    tearDown = progress_tests.LoadingProgressSocketTests.tearDown
    pump = progress_tests.LoadingProgressSocketTests.pump
    start = progress_tests.LoadingProgressSocketTests.start
    read = progress_tests.LoadingProgressSocketTests.read
    start_loading = progress_tests.LoadingProgressSocketTests.start_loading

    def test_tick_starts_on_later_poll_once_and_stops_before_actors(self):
        self.start_loading('tick')
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.assertEqual(self.gateway.stop_reason, 'startup_pending')
        self.assertEqual(self.session.state, 'LOADING')
        self.gateway.poll()
        self.assertEqual(unpack(self.read(1)[0]), [0, [], True, 1, 235])
        self.assertEqual(self.gateway.stop_reason, 'initial_tick_sync_sent')
        sent = len([r for r in self.events if r['event'] == 'combat_response'])
        for _ in range(8):
            self.gateway.poll()
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.assertEqual(len([r for r in self.events if r['event'] == 'combat_response']), sent)
        self.gateway.stop_at = time.monotonic() - 1
        self.gateway.poll()
        self.assertIsNone(self.gateway.sessions.current)

    def test_actor_stage_sends_ten_after_single_tick_and_freezes(self):
        self.start_loading('actors')
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.gateway.poll()
        frames = self.read(11)
        values = [unpack(frame) for frame in frames]
        self.assertEqual([v[-1] for v in values], [235] + [222] * 10)
        self.assertEqual([v[0] for v in values[1:]], list(range(1, 11)))
        self.assertEqual(len(self.session.startup.actors), 10)
        self.assertEqual(self.gateway.stop_reason, 'startup_actors_sent')
        sent = len([r for r in self.events if r['event'] == 'combat_response'])
        for _ in range(5): self.gateway.poll()
        self.assertEqual(len([r for r in self.events if r['event'] == 'combat_response']), sent)
        self.assertFalse({228, 245, 409} & {v[-1] for v in values})

    def test_mapinit_stage_static_order_one_shot_and_no_simulation(self):
        self.start_loading('mapinit')
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.gateway.poll()
        values = [unpack(f) for f in self.read(166)]
        opcodes = [v[-1] for v in values]
        self.assertEqual(opcodes, [235] + [222] * 10 + [245, 246] + [245] * 9
                         + [245] * 42 + [350] + [325] * 100 + [409])
        self.assertEqual(values[-1], [409])
        self.assertEqual(self.gateway.stop_reason, 'map_visual_init_sent')
        startup = self.session.startup
        self.assertEqual((len(startup.actors), len(startup.world.heroes), len(startup.world.buildings)), (10, 10, 42))
        sent = len([r for r in self.events if r['event'] == 'combat_response'])
        for _ in range(10): self.gateway.poll()
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.assertEqual(len([r for r in self.events if r['event'] == 'combat_response']), sent)
        self.assertEqual((startup.current_tick, startup.total_tick), (0, 0))
        self.assertNotIn(228, opcodes)
        self.assertEqual(opcodes.count(235), 1)
