import copy
import time
import unittest

import msgpack

from server.combat_gateway.map_init import map_init_frame
from server.combat_gateway.pregame import (BATTLE_SETTINGS, COMPONENT_ORDER, DATA, POST_MAP_INIT_STEPS,
                                           REDUNDANCY_INDEX, Pregame, start_game_go_frame)
from server.combat_gateway.tests.test_loading_boundary import progress
from server.combat_gateway.tests.test_loading_progress import finish
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tests import test_startup as startup_tests
from server.combat_gateway.tests.test_static_world import world_session

MAIN = msgpack.ExtType(43, b'11')
EQUIPS = [1060, 1051, 1071, 1075, 1093, 1076]


def py2_order(keys):
    """CPython 2.7 64-bit string hash and dict probe order (see phase py2dict.py)."""
    word = (1 << 64) - 1

    def h(s):
        x = (ord(s[0]) << 7) & word
        for c in s:
            x = ((1000003 * x) & word) ^ ord(c)
        return (x ^ len(s)) & word

    def insert(table, key):
        mask, perturb = len(table) - 1, h(key)
        i = perturb & mask
        while table[i & mask] is not None:
            i, perturb = ((i << 2) + i + perturb + 1) & word, perturb >> 5
        table[i & mask] = key

    table, fill = [None] * 8, 0
    for key in keys:
        insert(table, key)
        fill += 1
        if fill * 3 >= len(table) * 2:
            size = 8
            while size <= fill * 4:
                size <<= 1
            old, table = [k for k in table if k], [None] * size
            for k in old:
                insert(table, k)
    return [k for k in table if k]


def mapped_session():
    world, startup, session, hall = world_session()
    world.create_heroes(session, hall)
    world.create_buildings(session, hall)
    world.init_grasses(session, hall)
    map_init_frame(session, hall)
    return startup, session, hall


def pregame_session():
    startup, session, hall = mapped_session()
    pregame = Pregame.create(session, hall)
    return pregame, pregame.continue_startup(session, hall), startup, session, hall


def service_frame(session, parameters, method=REDUNDANCY_INDEX, subid=1):
    from server.dev_gateway.framing import Frame
    from server.dev_gateway.player import PLAYER_ENTITY_ID
    from server.dev_gateway.protocol import bytes_field, encode_varint
    entity = bytes_field(2, PLAYER_ENTITY_ID) + bytes_field(3, b'\x10' + encode_varint(method << 1))
    entity += bytes_field(4, msgpack.packb(parameters, use_bin_type=True))
    service = bytes_field(1, b'CombatService') + b'\x10' + encode_varint(subid)
    return Frame(4, bytes_field(1, entity) + bytes_field(2, service))


class PregameContractTests(unittest.TestCase):
    def test_component_order_is_python27_dict_order_not_tuple_order(self):
        source_tuple = ('spawn', 'monster', 'res_occupy', 'river', 'res_buffer', 'building_boom')
        self.assertEqual(list(COMPONENT_ORDER), py2_order(source_tuple))
        self.assertEqual(py2_order(('spawn', 'res_occupy', 'monster', 'building_boom')),
                         ['spawn', 'building_boom', 'res_occupy', 'monster'])
        self.assertEqual([s[0].split('.')[0] for s in POST_MAP_INIT_STEPS[:6]], list(COMPONENT_ORDER))

    def test_exact_post_409_notification_order_and_encodings(self):
        pregame, frames, _, _, _ = pregame_session()
        values = [unpack(f) for _, f in frames]
        self.assertEqual([v[-1] for v in values], [591, 556] * 3 + [245] * 3)
        self.assertEqual(values[:6], [[10007, 52, 398000, 5102, 591], [5102, 10007, 556],
                                      [10008, 51, 248000, 5104, 591], [5104, 10008, 556],
                                      [10009, 51, 1208000, 5105, 591], [5105, 10009, 556]])
        self.assertEqual(frames[0][1].encode().hex(), '1400000008000a1095cd271734ce000612b0cd13eecd024f')
        self.assertEqual(frames[1][1].encode().hex(), '0e00000008000a0a93cd13eecd2717cd022c')
        self.assertEqual([n for n, _ in frames], ['NotifyUpdateSpawnEventStatus', 'NotifyAddBossUnbornHead'] * 3
                         + ['NotifyCreateUnit'] * 3)
        self.assertEqual([s['opcodes'] for s in pregame.steps if s['opcodes']],
                         [[591, 556] * 3, [245, 245], [245]])

    def test_helper_and_god_units_exact_static_constructors(self):
        pregame, frames, startup, _, _ = pregame_session()
        helpers = [unpack(f) for _, f in frames[6:]]
        self.assertEqual([h[:3] for h in helpers], [[63, 4086, 1], [64, 4099, 2], [65, 2085, 0]])
        for h in helpers:
            self.assertEqual(h[3:7], [999.0, 999.0, 1.0, [True, True]])
            self.assertTrue(all(type(v) is float for v in h[3:6]))
            self.assertEqual(h[7][10], 6)
            self.assertEqual(h[7][8], 67)
            self.assertEqual(h[9:], [False, 0, True, [], None, None, 0, None, 0, True, 0, True, 245])
        self.assertEqual(helpers[0][7][2], 0)
        self.assertEqual(helpers[2][7][2], 9999900)
        self.assertEqual(helpers[2][8], {6: 99999000, 1: 0, 8: 99999000, 15: 0})
        guids = [r['guid'] for r in startup.world.heroes + startup.world.buildings + pregame.helpers]
        self.assertEqual(len(set(guids)), 55)
        self.assertEqual([h['source'] for h in pregame.helpers],
                         ['building_boom F1', 'building_boom F2', 'RuleSystem God_Id'])

    def test_data_extraction_is_source_consistent(self):
        self.assertEqual(DATA['event_name'], '5v5_marvel')
        self.assertEqual(DATA['combat_vx_time'], 8000)
        self.assertFalse(DATA['quanshui_has_sfx'])
        self.assertEqual(DATA['map_spell_f1'], [10016])
        self.assertIsNone(DATA['send_gold_sec'])
        self.assertTrue(all(e['next_spawn_time'] == e['start_sec'] + 8000 and not e['immediate_countdown']
                            for e in DATA['boss_events']))

    def test_ordering_guards_and_duplicate_prevention(self):
        world, startup, session, hall = world_session()
        with self.assertRaises(ValueError): Pregame.create(session, hall)
        world.create_heroes(session, hall)
        world.create_buildings(session, hall)
        world.init_grasses(session, hall)
        with self.assertRaises(ValueError): Pregame.create(session, hall)
        map_init_frame(session, hall)
        pregame = Pregame.create(session, hall)
        self.assertIn('post-409 components and StartServerGame subsystems', pregame.start_prerequisites(session, hall))
        with self.assertRaises(ValueError): Pregame.create(session, hall)
        with self.assertRaises(ValueError): pregame.receive(progress([MAIN, EQUIPS, 546]), session, hall)
        pregame.continue_startup(session, hall)
        with self.assertRaises(ValueError): pregame.continue_startup(session, hall)
        with self.assertRaises(ValueError): pregame.continue_startup(copy.copy(session), hall)
        self.assertEqual(len(pregame.helpers), 3)

    def test_start_game_go_exact_encoding_prerequisites_and_withheld(self):
        pregame, _, startup, session, hall = pregame_session()
        self.assertEqual(start_game_go_frame().encode().hex(), '0700000008000a0391cce4')
        self.assertEqual(unpack(start_game_go_frame()), [228])
        self.assertEqual(start_game_go_frame().method_index, 8)
        self.assertEqual(pregame.start_prerequisites(session, hall), [])
        with self.assertRaises(RuntimeError): pregame.release_start_game_go()
        snapshot = startup.snapshot()
        self.assertFalse(snapshot['pregame']['start_game_go_sent'])
        self.assertFalse(snapshot['recurring_sync'])
        self.assertEqual((startup.current_tick, startup.total_tick), (0, 0))
        startup.total_tick = 33
        self.assertIn('server clocks still0', pregame.start_prerequisites(session, hall))


class PregameRequestTests(unittest.TestCase):
    def test_546_recommended_equipment_applies_in_memory_without_reply(self):
        pregame, _, _, session, hall = pregame_session()
        request = pregame.receive(progress([MAIN, EQUIPS, 546]), session, hall)
        self.assertEqual((request['method'], request['unit_guid'], request['parameters']),
                         ('NotifySetRecommendEquipments', 11, [EQUIPS]))
        self.assertIsNone(request['reply'])
        self.assertEqual((pregame.recommend_equips, pregame.recommend_over), (EQUIPS, False))
        pregame.receive(progress([MAIN, [], 546]), session, hall)
        self.assertEqual((pregame.recommend_equips, pregame.recommend_over), ([], True))

    def test_546_validation(self):
        pregame, _, _, session, hall = pregame_session()
        for values in ([msgpack.ExtType(43, b'12'), EQUIPS, 546], [MAIN, [1060, 'x'], 546],
                       [MAIN, 1060, 546], [MAIN, EQUIPS, 1, 546], [MAIN, [0], 546], [b'11', EQUIPS, 546]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    pregame.receive(progress(values), session, hall)
        self.assertIsNone(pregame.recommend_equips)

    def test_515_four_independent_settings(self):
        pregame, _, _, session, hall = pregame_session()
        captured = [(b'low_health_first', True), (b'free_target_mod', True),
                    (b'cast_spell_by_rocker', True), (b'accurate_select', False)]
        for key, value in captured:
            request = pregame.receive(progress([MAIN, key, value, 515]), session, hall)
            self.assertEqual(request['method'], 'NotifyBattleSettingChange')
            self.assertIsNone(request['reply'])
        self.assertEqual(pregame.battle_settings, dict(low_health_first=True, free_target_mod=True,
                                                       cast_spell_by_rocker=True, accurate_select=False))
        pregame.receive(progress([MAIN, b'free_target_mod', False, 515]), session, hall)
        self.assertEqual(pregame.battle_settings['free_target_mod'], False)
        self.assertEqual(pregame.battle_settings['low_health_first'], True)
        self.assertEqual(list(BATTLE_SETTINGS), [k.decode() for k, _ in captured])

    def test_515_validation(self):
        pregame, _, _, session, hall = pregame_session()
        for values in ([MAIN, b'unknown', True, 515], [MAIN, b'low_health_first', 1, 515],
                       [MAIN, 'low_health_first', True, 515], [MAIN, b'low_health_first', 515],
                       [msgpack.ExtType(43, b'63'), b'low_health_first', True, 515]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    pregame.receive(progress(values), session, hall)
        self.assertEqual(pregame.battle_settings, {})

    def test_set_redundancy_service_call_and_unrelated_frames(self):
        pregame, _, _, session, hall = pregame_session()
        request = pregame.receive(service_frame(session, {b'rdcnt': 0}), session, hall)
        self.assertEqual((request['method'], request['parameters'], request['reply']),
                         ('CombatService.SetRedundancyCnt', {'rdcnt': 0}, None))
        self.assertEqual(pregame.redundancy_cnt, 0)
        for params in ({b'rdcnt': 2}, {b'other': 0}, [0]):
            with self.assertRaises(ValueError):
                pregame.receive(service_frame(session, params), session, hall)
        with self.assertRaises(ValueError):
            pregame.receive(service_frame(session, {b'rdcnt': 1}, subid=9), session, hall)
        self.assertIsNone(pregame.receive(service_frame(session, {b'time': 1}, method=994814091), session, hall))
        self.assertIsNone(pregame.receive(progress([b'x', 486]), session, hall))
        self.assertIsNone(pregame.receive(progress([409]), session, hall))

    def test_no_persistent_mutation_and_disconnect_cleanup(self):
        startup, session, hall = mapped_session()
        player, allocation = copy.deepcopy(session.player), copy.deepcopy(session.allocation)
        pregame = Pregame.create(session, hall)
        pregame.continue_startup(session, hall)
        pregame.receive(progress([MAIN, EQUIPS, 546]), session, hall)
        pregame.receive(progress([MAIN, b'accurate_select', False, 515]), session, hall)
        self.assertEqual(session.player, player)
        self.assertEqual(session.allocation, allocation)
        self.assertFalse(startup.snapshot()['pregame']['persisted'])
        session.close()
        self.assertIsNone(startup.pregame)
        self.assertEqual((pregame.helpers, pregame.requests, pregame.battle_settings), ([], [], {}))
        self.assertIsNone(pregame.recommend_equips)


class PregameSocketTests(unittest.TestCase):
    setUp = startup_tests.StartupSocketTests.setUp
    tearDown = startup_tests.StartupSocketTests.tearDown
    pump = startup_tests.StartupSocketTests.pump
    start = startup_tests.StartupSocketTests.start
    read = startup_tests.StartupSocketTests.read
    start_loading = startup_tests.StartupSocketTests.start_loading

    def responses(self):
        return [e for e in self.events if e['event'] == 'combat_response']

    def test_pregame_stage_runs_post_409_chain_once_and_withholds_228(self):
        self.start_loading('pregame')
        hall_player = copy.deepcopy(self.gateway.hall.player)
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.gateway.poll()
        opcodes = [unpack(f)[-1] for f in self.read(175)]
        self.assertEqual(opcodes, [235] + [222] * 10 + [245, 246] + [245] * 9 + [245] * 42 + [350]
                         + [325] * 100 + [409] + [591, 556] * 3 + [245] * 3)
        self.assertEqual(self.gateway.stop_reason, 'pregame_boundary')
        boundary = self.saved['pregame_boundary.json']
        self.assertEqual(boundary['missing_prerequisites'], [])
        self.assertFalse(boundary['start_game_go_sent'])
        self.assertEqual(boundary['start_game_go_plain_frame_hex'], '0700000008000a0391cce4')
        sent = len(self.responses())
        for frame in (progress([MAIN, EQUIPS, 546]), *(progress([MAIN, k.encode(), k != 'accurate_select', 515])
                      for k in BATTLE_SETTINGS), service_frame(self.session, {b'rdcnt': 0}), finish(), progress([409])):
            self.client.sendall(self.stream.encode(frame.encode()))
            self.pump()
        for _ in range(10):
            self.gateway.poll()
        self.assertEqual(len(self.responses()), sent)
        applied = [e for e in self.events if e['event'] == 'pregame_request_applied']
        self.assertEqual([e['method'] for e in applied], ['NotifySetRecommendEquipments'] + ['NotifyBattleSettingChange'] * 4
                         + ['CombatService.SetRedundancyCnt'])
        startup = self.session.startup
        self.assertEqual(startup.pregame.battle_settings['accurate_select'], False)
        self.assertEqual((startup.current_tick, startup.total_tick), (0, 0))
        self.assertNotIn(228, opcodes)
        self.assertEqual(opcodes.count(235), 1)
        self.assertEqual(self.gateway.hall.player, hall_player)
        self.gateway.stop_at = time.monotonic() - 1
        self.gateway.poll()
        self.assertIsNone(self.gateway.sessions.current)
        self.assertIsNone(startup.pregame)

    def test_invalid_post_246_request_disconnects_without_reply(self):
        self.start_loading('pregame')
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.gateway.poll()
        self.read(175)
        sent = len(self.responses())
        self.client.sendall(self.stream.encode(progress([msgpack.ExtType(43, b'12'), EQUIPS, 546]).encode()))
        self.pump()
        self.assertEqual(len(self.responses()), sent)
        self.assertIsNone(self.gateway.sessions.current)

    def test_final_prepare_deadline_race_starts_loading_not_expiry(self):
        from server.combat_gateway.tests.test_hero_select import request_frame
        from server.combat_gateway.tests.test_selection_accept import confirmation
        self.gateway.stage = 'pregame'
        self.start()
        for frame in (request_frame(), confirmation()):
            self.client.sendall(self.stream.encode(frame.encode()))
            self.pump()
            self.read(1)
        selection = self.session.selection
        for _ in range(2):
            for guid in selection.ai_due: selection.ai_due[guid] = 0
            self.gateway.poll()
        self.read(19)
        self.assertEqual(selection.state, 'FINAL_PREPARE')
        # pregame-01: the deadline passed between the loading check's clock read and the expiry check.
        selection.deadline_ms = time.monotonic_ns() // 1000000 + 60000
        self.gateway.stop_at = time.monotonic() - 1
        self.gateway.poll()
        self.assertEqual(self.gateway.stop_reason, 'selection_period_active')
        self.assertIsNotNone(self.gateway.sessions.current)
        selection.deadline_ms = 0
        self.gateway.poll()
        self.assertEqual([unpack(f)[-1] for f in self.read(2)], [225, 1402])
        self.assertEqual(self.gateway.stop_reason, 'loading_active')

    def test_mapinit_stage_is_unchanged_by_pregame(self):
        self.start_loading('mapinit')
        self.client.sendall(self.stream.encode(finish().encode()))
        self.pump()
        self.gateway.poll()
        opcodes = [unpack(f)[-1] for f in self.read(166)]
        self.assertEqual(opcodes[-1], 409)
        self.assertEqual(self.gateway.stop_reason, 'map_visual_init_sent')
        self.assertIsNone(self.session.startup.pregame)
        self.client.sendall(self.stream.encode(progress([MAIN, EQUIPS, 546]).encode()))
        self.pump()
        self.assertFalse([e for e in self.events if e['event'] == 'pregame_request_applied'])
