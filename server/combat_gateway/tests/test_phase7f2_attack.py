from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import msgpack

from server.combat_gateway.attack_input import receive
from server.combat_gateway.basic_attack import COOLDOWN, DATA, RATE, physical_damage
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tests.test_movement import moving_session, intent
from server.combat_gateway.tests.test_paired_match import selecting_pair
from server.combat_gateway.tests.test_static_world import world_session
from server.combat_gateway.static_world import DATA as STARTUP
from server.combat_gateway.sync import Sync
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field

from server.combat_gateway.tests.test_phase7f1_damage import fixture, packets

ROOT = Path(__file__).resolve().parents[3]


def attack_fixture():
    engine, context, target = fixture()
    movement = Movement(11, 1, 0, -10, 36)
    engine.attacks.bind_owner(movement)
    return engine, context.caster, target, movement


def request(*values):
    return Frame(7, bytes_field(1, msgpack.packb(values, use_bin_type=True)))


def attack(movement, target, **changes):
    values = [unit_ref(movement.unit_guid), 3, [1, target.guid], False, None, True, None, 489]
    for key, value in changes.items():
        values[int(key)] = value
    return request(*values)


def start_attack(engine, target, movement):
    result = receive(attack(movement, target), movement, engine)
    assert result['queued']
    engine.advance(66)
    return engine.attacks.casts[movement.unit_guid]


class SourceTests(unittest.TestCase):
    def test_minimal_data_matches_restricted_source_derivation(self):
        spec = importlib.util.spec_from_file_location('attack_data',
            ROOT / 'analysis/phase7f2-organic-basic-attack/extract_attack_data.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.derive(), DATA)
        self.assertEqual((DATA['hero_id'], DATA['level'], DATA['spell_id'], DATA['bonus_source']),
                         (1001, 1, 100101, 20))
        self.assertEqual([DATA['animations'][name]['hit'] for name in ('attack1', 'attack2', 'attack3')],
                         [201, 202, 195])
        self.assertEqual([DATA['animations'][name]['break'] for name in ('attack1', 'attack2', 'attack3')],
                         [300, 301, 300])
        self.assertEqual([DATA['animations'][name]['end'] for name in ('attack1', 'attack2', 'attack3')],
                         [1000, 1000, 1000])
        self.assertEqual((COOLDOWN, int(RATE * 100)), (999, 90))
        self.assertEqual(DATA['secondary_exclusion_radius'], 85)
        self.assertAlmostEqual(RATE, 1000 / (1000 / (0.65 * 1.54) + 100), places=14)

    def test_accepted_test_and_evidence_bytes_unchanged(self):
        phase = ROOT / 'analysis/phase7f2-organic-basic-attack'
        for filename in ('inherited_test_hashes.json', 'baseline_evidence_hashes.json'):
            for name, expected in json.loads((phase / filename).read_text()).items():
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected, name)


class InputTests(unittest.TestCase):
    def test_real_stopped_sender_shape_queues_without_mutating_combat(self):
        e, h, v, m = attack_fixture()
        result = receive(attack(m, v), m, e)
        self.assertTrue(result['queued'])
        self.assertEqual((v.health, e.attacks.casts, e.attacks.cooldowns), (1226, {}, {}))
        e.advance(66)
        self.assertEqual(len(e.attacks.casts), 1)

    def test_slot_mapping_string_bytes_and_optional_no_chase_metadata(self):
        for slot in (1, 'atk1', b'atk1'):
            for custom in (None, {'btn_info': {'nc': False}}, {b'btn_info': {b'nc': False}}):
                e, h, v, m = attack_fixture()
                self.assertTrue(receive(attack(m, v, **{'2': [slot, v.guid], '4': custom}), m, e)['queued'])
                e.advance(66)
                self.assertEqual(len(e.attacks.casts), 1)

    def test_invalid_flags_guid_and_metadata_rejected(self):
        for index, value in ((1, True), (2, [1, unit_ref(66)]), (2, [True, 66]),
                             (2, [1, float('nan')]), (3, 0), (4, {'bad': True}), (5, 1), (6, [])):
            e, h, v, m = attack_fixture()
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                receive(attack(m, v, **{str(index): value}), m, e)
            self.assertFalse(e.attacks.commands or e.attacks.casts)

    def test_well_formed_unsupported_forms_do_not_disconnect_or_queue(self):
        for data in ([2, 66], [1, None], [1, '66'], [100101, 1, 66, b''], [1]):
            e, h, v, m = attack_fixture()
            result = receive(attack(m, v, **{'2': data}), m, e)
            self.assertFalse(result['queued'])
            self.assertEqual(result['ignored_reason'], 'unsupported_attack_form')

    def test_null_unit_resend_is_inert(self):
        e, h, v, m = attack_fixture()
        self.assertEqual(receive(attack(m, v, **{'0': None}), m, e)['ignored_reason'], 'null_unit_resend')
        receive(request(None, 297), m, e)
        e.advance(66)
        self.assertFalse(e.attacks.casts)

    def test_foreign_detached_and_cross_match_ownership(self):
        e, h, v, m = attack_fixture()
        with self.assertRaises(ValueError): receive(attack(m, v, **{'0': unit_ref(12)}), m, e)
        other = Movement(11, 1, 0, -10, 36)
        with self.assertRaises(UnsupportedCombat): receive(attack(other, v), other, e)
        foreign = attack_fixture()[3]
        with self.assertRaises(UnsupportedCombat): receive(attack(foreign, v), foreign, e)
        with self.assertRaises(ValueError): receive(request(unit_ref(12), 297), m, e)

    def test_real_297_stops_repeats_and_preserves_pending_hit(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        receive(request(unit_ref(11), 297), m, e)
        for tick in range(132, 2200, 66): e.advance(tick)
        self.assertEqual(v.health, 1126)
        self.assertEqual(len([r for r in e.attacks.results if r['event'] == 'start']), 1)
        self.assertFalse(e.attacks.repeat or e.attacks.casts)


class TargetTests(unittest.TestCase):
    def test_unsupported_caster_state_never_starts_or_spends_cooldown(self):
        for name, value in (('unit_id', 1002), ('level', 2), ('faction', 2), ('current_atk1', 100102),
                            ('attack_enabled', False), ('is_dead', True), ('health', 0),
                            ('active_combat_effects', True), ('attack_damage', 101), ('attack_speed', 1.2),
                            ('layer', 3), ('in_different_space', 1), ('support_equipment', True)):
            e, h, v, m = attack_fixture()
            setattr(h, name, value)
            receive(attack(m, v), m, e)
            e.advance(66)
            self.assertFalse(e.attacks.casts or e.attacks.cooldowns, name)
            self.assertEqual((v.health, h.gold), (1226, 300))

    def test_unsupported_target_state_never_starts(self):
        for name, value in (('faction', 1), ('unit_id', 4999), ('unit_type', 6), ('sub_type', 43),
                            ('level', 1), ('actor_guid', 1), ('is_dead', True), ('health', 0),
                            ('selectable', False), ('visible', False), ('in_grass', True), ('no_select', True),
                            ('immune_spell_select', True), ('immune_attack_select', True),
                            ('immune_special_attack_select', True), ('immune_physical', True),
                            ('invincible', True), ('immune_damage', True), ('active_combat_effects', True),
                            ('armor', 1), ('shield', 1), ('health_callbacks', True), ('fatal_proxy', True),
                            ('before_kill_proxy', True), ('layer', 3), ('in_different_space', 1),
                            ('model_radius', 3), ('model_radius', 4), ('max_health', 1000)):
            e, h, v, m = attack_fixture()
            setattr(v, name, value)
            receive(attack(m, v), m, e)
            e.advance(66)
            self.assertFalse(e.attacks.casts or e.attacks.cooldowns, name)

    def test_missing_deregistered_and_stale_target_rejected(self):
        for mode in ('missing', 'deregistered', 'stale'):
            e, h, v, m = attack_fixture()
            if mode == 'missing': e.units.clear()
            elif mode == 'deregistered': e.mapper_units.clear()
            else: e.units[v.guid] = deepcopy(v)
            receive(attack(m, v), m, e)
            e.advance(66)
            self.assertFalse(e.attacks.casts)
            self.assertEqual(v.health, 1226)

    def test_secondary_enemy_rejected_before_any_cast_effect(self):
        e, h, v, m = attack_fixture()
        e.heroes[16].x, e.heroes[16].z = 0, -5
        receive(attack(m, v), m, e)
        e.advance(66)
        self.assertEqual([p[-1] for p in packets(e)], [245])
        self.assertIn('isolation', e.attacks.results[-1]['result'])

    def test_range_start_strict_275_model_radius_only(self):
        for distance, allowed in ((27.499999, True), (27.5, False), (27.500001, False), (28, False)):
            e, h, v, m = attack_fixture()
            h.x, h.z = 0, 0
            v.x, v.z = distance, 0
            receive(attack(m, v), m, e)
            e.advance(66)
            self.assertEqual(bool(e.attacks.casts), allowed)
            self.assertEqual(v.health, 1226)
            self.assertIsNone(m.direction)

    def test_hit_distance_has_separate_inclusive_525_bound(self):
        for distance, expected in ((28, 1126), (52.5, 1126), (52.500001, 1226)):
            e, h, v, m = attack_fixture()
            start_attack(e, v, m)
            h.x, h.z, v.x, v.z = 0, 0, distance, 0
            receive(request(unit_ref(11), 297), m, e)
            e.advance(333)
            self.assertEqual(v.health, expected)


class TimingTests(unittest.TestCase):
    def test_source_integer_crossing_oracle_uses_actual_frame_deltas(self):
        e, h, v, m = attack_fixture()
        cast = start_attack(e, v, m)
        self.assertEqual(cast.anim_time, 1)
        progress = 1
        previous_tick = 66
        for tick in (133, 200, 266, 333):
            previous = progress
            progress = int(progress + (tick - previous_tick) * (1000 / (1000 / 1.001 + 100)))
            if progress == previous: progress += 1
            e.advance(tick)
            self.assertEqual(cast.anim_time, progress)
            self.assertEqual(v.health, 1126 if progress >= 201 else 1226)
            previous_tick = tick
        self.assertEqual(len([r for r in e.attacks.results if r['event'] == 'hit']), 1)

    def test_equal_lagging_and_large_advances_cannot_duplicate_hits(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        receive(request(unit_ref(11), 297), m, e)
        for tick in (66, 1, 4000, 4000, 3999, 9000): e.advance(tick)
        self.assertEqual(v.health, 1126)
        self.assertEqual(len([r for r in e.attacks.results if r['event'] == 'hit']), 1)

    def test_stall_drops_movement_time_without_replaying_missed_attacks(self):
        e, h, v, m = attack_fixture()
        cast = start_attack(e, v, m)
        e.advance(10000, delta_ms=66)
        self.assertEqual((cast.anim_time, v.health), (61, 1226))
        self.assertEqual(len(e.attacks.casts), 1)

    def test_combo_cycles_and_resets_only_after_strict_3000_gap(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        for tick in range(132, 3301, 66): e.advance(tick)
        starts = [r for r in e.attacks.results if r['event'] == 'start']
        self.assertEqual([r['index'] for r in starts], [0, 1, 2, 0])
        for a, b in zip(starts, starts[1:]): self.assertGreaterEqual(b['tick'] - a['tick'], 999)
        receive(request(unit_ref(11), 297), m, e)
        e.advance(4400)
        e.advance(8000)
        receive(attack(m, v), m, e)
        e.advance(8066)
        self.assertEqual(e.attacks.casts[11].index, 0)

    def test_repeated_clicks_do_not_accelerate_or_parallelize(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        for tick in (132, 198, 264, 330, 396):
            for _ in range(10): receive(attack(m, v), m, e)
            e.advance(tick)
        self.assertEqual(v.health, 1126)
        self.assertEqual(len(e.attacks.casts), 1)
        self.assertEqual(len([r for r in e.attacks.results if r['event'] == 'start']), 1)

    def test_invalid_retarget_does_not_redirect_pending_cast(self):
        e, h, v, m = attack_fixture()
        cast = start_attack(e, v, m)
        receive(attack(m, v, **{'2': [1, 16]}), m, e)
        e.advance(333)
        self.assertIs(cast.target, v)
        self.assertEqual(v.health, 1126)

    def test_target_death_or_deregistration_during_windup_cannot_hit(self):
        for mode in ('dead', 'deregistered'):
            e, h, v, m = attack_fixture()
            start_attack(e, v, m)
            if mode == 'dead': v.is_dead = True
            else: e.units.clear()
            e.advance(333)
            self.assertEqual(v.health, 1226)
            self.assertFalse(e.deaths)


class PhysicalTests(unittest.TestCase):
    def test_real_physical_entry_and_flags_without_type7(self):
        e, h, v, m = attack_fixture()
        with patch.object(e, 'apply_direct_damage', side_effect=AssertionError('type7 used')):
            cast = start_attack(e, v, m)
            e.advance(333)
        row = next(p for p in packets(e) if p[-1] == 252)
        self.assertEqual(row, [[[11, v.guid, 0, 1, 100, False, True, False, True]], [[v.guid, 1126]], 252])
        hit = next(r for r in e.attacks.results if r['event'] == 'hit')
        self.assertEqual((hit['cast_guid'], hit['hit_event'], hit['damage_type']), (cast.context.cast_guid, 'hit', 1))
        self.assertEqual((v.immediate_source, v.exclusive_owner, v.last_damage_spell), (11, 11, 100101))

    def test_direct_kill_threshold_is_strict_and_pre_hit(self):
        e, h, v, m = attack_fixture()
        threshold = 1226 * .2
        inside = math.nextafter(threshold, 0)
        for hp, damage in ((345.2, 100), (threshold, 100), (inside, inside), (226, 226)):
            v.health = hp
            self.assertEqual(physical_damage(h, v), damage)

    def test_formula_integer_truncation_and_clamp(self):
        e, h, v, m = attack_fixture()
        for ad, armor, damage in ((100.9, 0, 100), (0, 0, 1), (100, 500, 50)):
            h.attack_damage, v.armor = ad, armor
            self.assertEqual(physical_damage(h, v), damage)

    def test_every_nondefault_modifier_is_rejected_before_cast_effects(self):
        for name in DATA['defaults']:
            for who in ('caster', 'target'):
                e, h, v, m = attack_fixture()
                getattr(h if who == 'caster' else v, 'modifiers')[name] += 1
                receive(attack(m, v), m, e)
                e.advance(66)
                self.assertEqual([p[-1] for p in packets(e)], [245])

    def test_full_eleven_hits_execute_226_and_settle_once(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        for tick in range(132, 13000, 66): e.advance(tick)
        hits = [r for r in e.attacks.results if r['event'] == 'hit' and r.get('applied')]
        self.assertEqual([r['health'] for r in hits], [1126, 1026, 926, 826, 726, 626, 526, 426, 326, 226, 0])
        self.assertEqual([r['reduction'] for r in hits], [100] * 10 + [226])
        self.assertEqual((h.gold, h.exp, len(e.deaths)), (338, 52, 1))
        rows = packets(e)
        for opcode in (253, 258, 248, 249): self.assertEqual([p[-1] for p in rows].count(opcode), 1)
        receive(attack(m, v), m, e)
        receive(request(unit_ref(11), 297), m, e)
        e.advance(14000)
        self.assertEqual(len(e.deaths), 1)
        sync = Sync(e.gold_rows(), combat=e)
        for tick in (15000, 16000, 17000):
            self.assertEqual(unpack(sync.update(1000, tick, 1))[1][0], [11, 33800, 33800, 3800, 0])

    def test_same_frame_controlled_and_physical_preserve_shared_order(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        e.schedule_damage('controlled', 333, e.context(11), v, 100)
        e.advance(333)
        rows = next(p for p in packets(e) if p[-1] == 252)
        self.assertEqual([hit[3] for hit in rows[0]], [7, 1])
        self.assertEqual(rows[1], [[v.guid, 1026]])


class PacketTests(unittest.TestCase):
    def test_exact_start_play_end_and_resource_state(self):
        e, h, v, m = attack_fixture()
        cast = start_attack(e, v, m)
        rows = packets(e)
        self.assertEqual(rows[-3], [unit_ref(11), [0, 0, 0], {1: unit_ref(v.guid)}, 16])
        self.assertEqual(rows[-2], [unit_ref(11), cast.context.cast_guid, 100101, 0,
            214000, 33000, 0, {1: True, 5: v.guid}, struct.unpack('f', struct.pack('f', math.pi / 2))[0], 85])
        self.assertEqual(rows[-1], [unit_ref(11), cast.context.cast_guid, 100101, 999, {4: 90}, 183])
        receive(request(unit_ref(11), 297), m, e)
        e.advance(1300)
        end = next(p for p in packets(e) if p[-1] == 84)
        self.assertEqual(end, [unit_ref(11), cast.context.cast_guid, 2, 0,
            struct.unpack('f', struct.pack('f', math.pi / 2))[0], 0, 84])

    def test_vision_recipient_filter_preserves_divergent_cursors(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        cursor, first = e.frames_since(0, 1)
        e.advance(333)
        end, tail = e.frames_since(cursor, 1)
        _, delayed = e.frames_since(0, 1)
        self.assertEqual(first + tail, delayed)
        self.assertNotIn(238, [unpack(f)[-1] for _, f in delayed])
        _, hostile = e.frames_since(0, 2)
        vision = next(unpack(f) for _, f in hostile if unpack(f)[-1] == 238)
        self.assertEqual(vision[:2], [unit_ref(11), 2])
        self.assertEqual(vision[3:], [2000, 238])
        self.assertEqual(e.frames_since(end, 1)[1], [])
        self.assertFalse(e.lock._is_owned())

    def test_hit_fx_index_follows_combo_and_fallback(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        for tick in range(132, 3000, 66): e.advance(tick)
        fx = [p[0][0] for p in packets(e) if p[-1] == 58]
        self.assertEqual([row[-1] for row in fx], [0, 1, 0])

    def test_interleaved_cast_sight_and_entity_guids_do_not_reuse(self):
        e, h, v, m = attack_fixture()
        cast = start_attack(e, v, m)
        extra = e.guids.allocate()
        e.advance(333)
        vision = next(p for p in packets(e) if p[-1] == 238)
        self.assertEqual(len({v.guid, cast.context.cast_guid, extra, vision[2]}), 4)


class MovementTests(unittest.TestCase):
    def test_main_cast_blocks_movement_and_post_cast_can_break(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        m.direction, m.last_input_ms = 0, 100
        e.attacks.enqueue(m, 'move')
        e.advance(132)
        e.attacks.update_movement(m, 66, 198, 198)
        self.assertEqual((m.x, m.z), (0, -10))
        self.assertTrue(e.attacks.repeat)
        e.advance(500)
        e.attacks.enqueue(m, 'move')
        e.advance(566)
        self.assertFalse(e.attacks.casts or e.attacks.repeat)
        e.attacks.update_movement(m, 66, 632, 632)
        self.assertGreater(m.x, 0)
        self.assertEqual(next(p for p in packets(e) if p[-1] == 84)[3], 1)

    def test_early_rocker_exception_and_later_down_cancels_repeat(self):
        for accepted, repeats in ((132, True), (235, True), (236, False), (300, False)):
            e, h, v, m = attack_fixture()
            start_attack(e, v, m)
            e.advance(accepted)
            e.attacks.enqueue(m, 'move')
            e.advance(accepted + 1)
            self.assertEqual(bool(e.attacks.repeat), repeats)

    def test_attack_start_stops_existing_movement_once(self):
        e, h, v, m = attack_fixture()
        m.direction = .5
        start_attack(e, v, m)
        self.assertIsNone(m.direction)
        self.assertEqual([p[-1] for p in packets(e)], [245, 16, 1, 85, 183])
        self.assertEqual(packets(e)[2], [unit_ref(11), 0, -10, 1])

    def test_actual_gameplay_input_preserves_existing_steering_and_scheduler(self):
        start, startup, session, hall = moving_session()
        e = startup.world.combat
        h = e.heroes[11]
        # The fixture is explicitly placed after the retained intro layer protection.
        start.update(session, hall, 8000)
        start.movement.x = start.movement.z = 0
        h.x, h.z = start.movement.x, start.movement.z
        v = e.create_target(e.context(11), h.x + 20, h.z, 0)
        result, _ = start.receive(attack(start.movement, v), session, hall)
        self.assertTrue(result['queued'])
        start.update(session, hall, 8066)
        self.assertTrue(e.attacks.casts)
        start.receive(intent(action=1, data=[0, 0]), session, hall)
        start.update(session, hall, 8133)
        self.assertEqual(v.health, 1226)
        start.receive(request(unit_ref(11), 297), session, hall)
        for tick in (8200, 8266, 8333): start.update(session, hall, tick)
        self.assertEqual(v.health, 1126)
        session.close()


class ConcurrentTests(unittest.TestCase):
    def test_actual_concurrent_advances_cannot_duplicate_hit_or_reward(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        with ThreadPoolExecutor(max_workers=8) as pool:
            for tick in range(132, 12500, 66):
                list(pool.map(e.advance, [tick] * 8))
        self.assertEqual((h.gold, h.exp, len(e.deaths)), (338, 52, 1))
        self.assertEqual(len([r for r in e.attacks.results if r['event'] == 'hit' and r.get('applied')]), 11)

    def test_disconnect_invalidates_current_callback_and_repeat(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        e.attacks.disconnect(11)
        e.advance(333)
        self.assertEqual(v.health, 1226)
        self.assertFalse(e.attacks.casts or e.attacks.repeat or e.attacks.commands)
        with self.assertRaises(UnsupportedCombat): receive(attack(m, v), m, e)

    def test_registered_pair_advances_once_and_preserves_survivor_state(self):
        shared, gateways = selecting_pair()
        shared.gameplay_clock(0)
        world, _, session, hall = world_session()
        world.create_heroes(session, hall)
        world.create_buildings(session, hall)
        shared.bind_building_entities(world.buildings, STARTUP['buildings'])
        engine = shared.bind_combat(world.heroes, {11, 12})
        movements = []
        for index, gateway in enumerate(gateways):
            hero = engine.heroes[11 + index]
            movement = Movement(hero.guid, hero.actor_guid, 0 if not index else -300, -10, 36)
            gateway.sessions.current.gameplay = SimpleNamespace(movement=movement, intro_layers=None)
            engine.attacks.bind_owner(movement)
            movements.append(movement)
        target = engine.create_target(engine.context(11), 0, 0, 0)
        with self.assertRaises(ValueError): receive(attack(movements[0], target), movements[1], engine)
        receive(attack(movements[0], target), movements[0], engine)

        def advance(tick):
            shared.update_lifecycle(tick, [dict(h) for h in world.heroes])

        cursor = 0
        early = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            for tick in range(66, 13000, 66):
                list(pool.map(advance, [tick] * 8))
                if tick < 1000:
                    cursor, frames = engine.frames_since(cursor, 1)
                    early.extend(frames)
        _, tail = engine.frames_since(cursor, 1)
        _, delayed = engine.frames_since(0, 1)
        self.assertEqual(early + tail, delayed)
        self.assertEqual((len(engine.deaths), engine.heroes[11].gold, engine.heroes[11].exp), (1, 338, 52))
        self.assertFalse(shared.lock._is_owned() or engine.lock._is_owned())
        first_session = gateways[0].sessions.current
        shared.disconnect_gateway(gateways[0], first_session)
        self.assertFalse(engine.closed)
        self.assertNotIn(11, engine.attacks.owners)
        advance(14000)
        self.assertEqual(engine.heroes[11].gold, 338)
        shared.disconnect_gateway(gateways[1], gateways[1].sessions.current)
        self.assertTrue(engine.closed)
        self.assertFalse(engine.attacks.casts or engine.attacks.commands or engine.attacks.owners)
        self.assertFalse(engine.death_queue or engine.events)


class AdditionalContractTests(unittest.TestCase):
    def test_exact_combo_gap_equality_and_just_over(self):
        for tick, index in ((3066, 1), (3067, 0)):
            e, h, v, m = attack_fixture()
            start_attack(e, v, m)
            receive(request(unit_ref(11), 297), m, e)
            e.advance(3000)
            receive(attack(m, v), m, e)
            e.advance(tick)
            self.assertEqual(e.attacks.casts[11].index, index)

    def test_stale_callback_after_post_cast_replacement_cannot_apply(self):
        e, h, v, m = attack_fixture()
        old = start_attack(e, v, m)
        e.advance(500)
        e.advance(1066)
        current = e.attacks.casts[11]
        self.assertIsNot(current, old)
        self.assertEqual(next(p for p in packets(e) if p[-1] == 84)[3], 5)
        with self.assertRaises(UnsupportedCombat): e.apply_physical_damage(old)
        self.assertEqual(v.health, 1126)

    def test_hit_does_not_repeat_visibility_or_selection_filter(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        v.visible = False
        v.no_select = True
        v.in_grass = True
        e.advance(333)
        self.assertEqual(v.health, 1126)
        e.advance(1066)
        self.assertEqual(len([r for r in e.attacks.results if r['event'] == 'start']), 1)
        self.assertFalse(e.attacks.repeat)

    def test_new_modifier_during_windup_rejects_hit_without_fx_or_vision(self):
        e, h, v, m = attack_fixture()
        start_attack(e, v, m)
        v.immune_physical = True
        e.advance(333)
        self.assertEqual(v.health, 1226)
        self.assertFalse([p for p in packets(e) if p[-1] in (252, 253, 58, 238)])

    def test_full_resource_state_is_preserved_by_start(self):
        e, h, v, m = attack_fixture()
        h.health, h.mana, h.resource = 2000.25, 299.5, 2
        start_attack(e, v, m)
        row = next(p for p in packets(e) if p[-1] == 85)
        self.assertEqual(row[4:7], [200025, 29950, 200])
        self.assertEqual((h.health, h.mana, h.resource), (2000.25, 299.5, 2))

    def test_physical_entry_requires_one_actual_animation_crossing(self):
        e, h, v, m = attack_fixture()
        cast = start_attack(e, v, m)
        with self.assertRaises(UnsupportedCombat): e.apply_physical_damage(cast)
        e.advance(333)
        with self.assertRaises(UnsupportedCombat): e.apply_physical_damage(cast)
        self.assertEqual(v.health, 1126)


class DeathDrainTests(unittest.TestCase):
    def test_reward_change_retains_candidate_and_later_settles_once(self):
        engine, context, victim = fixture()
        engine.apply_direct_damage(context, victim, 1226)
        engine.heroes[12].x, engine.heroes[12].z = 10, 0
        engine.advance(66)
        self.assertEqual((victim.health, victim.is_dead, context.caster.gold), (0, False, 300))
        self.assertEqual(len(engine.death_queue), 1)
        self.assertTrue(engine.death_drain_blocked['retained'])
        blocked = deepcopy(engine.death_drain_blocked)
        for tick in range(132, 4000, 66):
            engine.advance(tick)
        self.assertEqual(engine.death_drain_blocked, blocked)
        self.assertEqual(len(engine.death_queue), 1)
        self.assertFalse(engine.deaths or engine.pending_delete)
        engine.heroes[12].x = 104
        engine.advance(4100)
        engine.advance(4166)
        self.assertEqual((context.caster.gold, context.caster.exp), (338, 52))
        self.assertEqual([p[-1] for p in packets(engine)].count(248), 1)
        self.assertEqual([p[-1] for p in packets(engine)].count(249), 1)
        self.assertFalse(engine.death_queue or engine.death_drain_blocked)

    def test_invalid_drain_preserves_following_queue_order_and_teardown(self):
        engine, context, victim = fixture()
        engine.apply_direct_damage(context, victim, 1226)
        engine.apply_direct_damage(context, victim, 100)
        queued = list(engine.death_queue)
        context.caster.support_equipment = True
        engine.advance(66)
        self.assertEqual(engine.death_queue, queued)
        self.assertEqual(context.caster.total_gold, 300)
        self.assertIn(victim.guid, engine.mapper_units)
        context.caster.support_equipment = False
        engine.advance(132)
        self.assertEqual(len(engine.deaths), 1)
        self.assertFalse(engine.death_queue)
        engine.close()
        self.assertFalse(engine.death_queue or engine.death_drain_blocked)


if __name__ == '__main__':
    unittest.main()
