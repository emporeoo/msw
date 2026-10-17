from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from server.combat_gateway.combat_damage import CombatDamage, DATA, UnsupportedCombat
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway.sync import Sync
from server.combat_gateway.tests.test_movement import moving_session
from server.combat_gateway.tests.test_phase7e1_entities import lifecycle
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tests.test_static_world import world_session
from server.combat_gateway.tests.test_paired_match import selecting_pair
from server.combat_gateway.static_world import DATA as STARTUP

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7f1-direct-damage'


def fixture():
    engine = CombatDamage([dict(guid=11 + i, unit_id=1001, actor_guid=i + 1,
        faction=1 if i < 5 else 2, x=-500. if i else 0., z=-500. if i else -10.)
        for i in range(10)], {11}, RuntimeGuids())
    context = engine.context(11)
    target = engine.create_target(context, 0., 0., .5)
    return engine, context, target


def packets(engine, cursor=0):
    return [unpack(f) for _, f in engine.frames_since(cursor)[1]]


def lethal(engine, context, target):
    engine.schedule_damage('kill', 66, context, target, 1226)
    engine.advance(66)


class ConstructionTests(unittest.TestCase):
    def test_source_derivation_hp_reward_and_template(self):
        spec = importlib.util.spec_from_file_location('damage_reader', PHASE / 'extract_damage_data.py')
        reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reader)
        data, derivation = reader.derive()
        self.assertEqual(json.loads(json.dumps(data)), DATA)
        self.assertEqual((data['max_health'], data['gold'], data['exp']), (1226, 38, 52))
        self.assertEqual(derivation['constructor_health'], 122600)
        self.assertEqual(derivation['level_up_threshold'], 180)
        self.assertEqual(derivation['omitted_soldier_passives'], [204303])
        self.assertFalse(derivation['learn_spell'])

    def test_constructor_identity_ordinary_245_and_no_hero_base_fields(self):
        e, c, v = fixture()
        row = packets(e)[0]
        self.assertEqual(row[:3], [66, 4039, 2])
        self.assertEqual(row[3:7], [0., 0., .5, [True, True]])
        self.assertEqual((row[7][2], row[7][10], row[7][8], row[7][7]), (122600, 4, 42, 2))
        self.assertNotIn(0, row[7])
        self.assertEqual((v.level, v.actor_guid, v.health, v.max_health), (0, 0, 1226, 1226))
        self.assertEqual(row[10:13], [0, True, []])
        self.assertEqual(row[-1], 245)

    def test_only_one_fixture_and_stationary_mapper(self):
        e, c, v = fixture()
        with self.assertRaises(UnsupportedCombat): e.create_target(c, 10, 10, 0)
        before = deepcopy(e.mapper_units)
        e.advance(15000)
        self.assertEqual(e.mapper_units, before)
        self.assertFalse(e.mapper_units[v.guid]['moving'])

    def test_invalid_constructor_values_rejected_before_allocation(self):
        for p in ((float('nan'), 0, 0), (0, float('inf'), 0), (True, 0, 0)):
            e, c, _ = fixture()
            e.target = None
            old = e.guids.next_guid
            with self.assertRaises(UnsupportedCombat): e.create_target(c, *p)
            self.assertEqual(e.guids.next_guid, old)
        for layer in (1, 3, True):
            e, c, _ = fixture()
            e.target = None
            old = e.guids.next_guid
            with self.assertRaises(UnsupportedCombat): e.create_target(c, 0, 0, 0, layer=layer)
            self.assertEqual(e.guids.next_guid, old)

    def test_guid_allocator_cures_and_soldier_never_collide(self):
        buildings = lifecycle()
        e, c, _ = fixture()
        e.guids = buildings.guids
        e.target = None
        v = e.create_target(c, 0, 0, 0)
        buildings.advance(13000)
        ids = [v.guid, *buildings.cures.values()]
        self.assertEqual(len(set(ids)), 7)
        self.assertTrue(all(n > 65 for n in ids))
        lethal(e, c, v)
        e.advance(132)
        self.assertEqual(e.guids.allocate(), 73)

    def test_allocator_does_not_rewind_after_subsystem_cleanup(self):
        b = lifecycle()
        b.advance(13000)
        last = b.guids.next_guid
        b.close()
        self.assertEqual(b.guids.allocate(), last)

    def test_context_pinned_identity_and_flags_are_provenance_only(self):
        e, c, _ = fixture()
        self.assertEqual((c.caster.guid, c.spell_id, c.spell_type, c.is_normal_attack, c.is_passive),
                         (11, 100101, 1, True, False))
        self.assertEqual(DATA['contexts']['1001']['configured_damage_types'], [1])
        self.assertIn('controlled direct action', c.origin)


class DamageTests(unittest.TestCase):
    def test_separate_frame_proof_exact_values_and_packet_order(self):
        e, c, v = fixture()
        for event, tick, base, health in [('a', 66, 100, 1126), ('b', 132, 100, 1026), ('c', 198, 1026, 0)]:
            e.schedule_damage(event, tick, c, v, base)
            e.advance(tick)
            self.assertEqual(v.health, health)
        rows = packets(e)
        self.assertEqual([r[-1] for r in rows], [245, 252, 252, 253, 258, 248])
        self.assertEqual(rows[1], [[[11, 66, 0, 7, 100, False, False, False, True]], [[66, 1126]], 252])
        self.assertEqual(rows[2], [[[11, 66, 0, 7, 100, False, False, False, True]], [[66, 1026]], 252])
        self.assertEqual(rows[3], [unit_ref(11), unit_ref(66), 0, 7, 1026, False, False, False, True, 253])

    def test_invalid_damage_numbers_fail_without_hp_mutation(self):
        for base in (0, -1, True, 1., float('nan'), float('inf'), '100', None, 2147483648):
            e, c, v = fixture()
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, base)
            self.assertEqual(v.health, 1226)

    def test_missing_and_cross_match_contexts(self):
        e, c, v = fixture()
        other, foreign, _ = fixture()
        for context in (None, foreign, deepcopy(c)):
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(context, v, 100)
        with self.assertRaises(UnsupportedCombat): e.context(123)
        with self.assertRaises(UnsupportedCombat): e.context(12)

    def test_missing_cross_match_and_unregistered_victims(self):
        e, c, v = fixture()
        for victim in (None, fixture()[2], deepcopy(v)):
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, victim, 100)
        e.units.clear()
        with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)

    def test_wrong_victim_config_type_subtype_actor(self):
        for name, value in [('unit_id', 4999), ('unit_type', 1), ('sub_type', 43), ('actor_guid', 1)]:
            e, c, v = fixture()
            setattr(v, name, value)
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)

    def test_gameover_and_no_die_guards(self):
        for guard in ('game_over', 'is_no_die'):
            e, c, v = fixture()
            setattr(e, guard, True)
            self.assertFalse(e.apply_direct_damage(c, v, 100)['applied'])
            self.assertEqual(v.health, 1226)

    def test_invincible_and_immune_damage(self):
        for guard in ('invincible', 'immune_damage'):
            e, c, v = fixture()
            setattr(v, guard, True)
            self.assertEqual(e.apply_direct_damage(c, v, 100)['reason'], guard)
            self.assertFalse(e.damage_batch or e.death_queue)

    def test_type7_is_not_type3_true_damage(self):
        e, c, v = fixture()
        v.immune_true_damage = True
        self.assertEqual(e.apply_direct_damage(c, v, 100)['health'], 1126)
        with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100, damage_type=3)

    def test_different_space_noop_and_cross_layer_explicit_rejection(self):
        e, c, v = fixture()
        v.in_different_space = 1
        self.assertEqual(e.apply_direct_damage(c, v, 100)['reason'], 'different_space')
        v.in_different_space = 0
        v.layer = 3
        with self.assertRaisesRegex(UnsupportedCombat, 'cross-layer'): e.apply_direct_damage(c, v, 100)

    def test_hp_floor_is_source_health_reduction_not_requested_damage(self):
        e, c, v = fixture()
        v.immune_health_pct = .5
        result = e.apply_direct_damage(c, v, 1000)
        self.assertEqual((v.health, result['reduction']), (613, 613))
        result = e.apply_direct_damage(c, v, 1000)
        self.assertFalse(result['applied'])
        e.advance(66)
        self.assertEqual(packets(e)[-1][1], [[66, 613]])
        self.assertFalse(v.is_dead)

    def test_invalid_hp_floor_rejected(self):
        for floor in (-.1, 1.1, True, float('nan'), float('inf')):
            e, c, v = fixture()
            v.immune_health_pct = floor
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)

    def test_make_death_false_leaves_one_hp(self):
        e, c, v = fixture()
        e.apply_direct_damage(c, v, 1226, make_death=False)
        e.advance(66)
        self.assertEqual(v.health, 1)
        self.assertFalse(e.deaths)
        self.assertEqual(packets(e)[-1][1], [[66, 1]])

    def test_unsupported_bonuses_shields_and_interceptors_fail_closed(self):
        for flag in ('shield', 'health_callbacks', 'fatal_proxy', 'before_kill_proxy'):
            e, c, v = fixture()
            setattr(v, flag, True)
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 1226)
            self.assertEqual(v.health, 1226)
        for opts in ({'bonuses': [1]}, {'expose_vision': True}, {'make_death': None}):
            e, c, v = fixture()
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100, **opts)

    def test_unsupported_attacker_owner_and_dead_state(self):
        for name, value in [('exclusive_owner', 12), ('is_dead', True), ('human', False)]:
            e, c, v = fixture()
            setattr(c.caster, name, value)
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)

    def test_attacker_identity_cannot_drift_from_registered_actor(self):
        for name, value in [('unit_id', 1002), ('actor_guid', 0), ('faction', 2)]:
            e, c, v = fixture()
            setattr(c.caster, name, value)
            with self.assertRaisesRegex(UnsupportedCombat, 'unit/actor identity'):
                e.apply_direct_damage(c, v, 100)
            self.assertEqual(v.health, 1226)


class DeathTests(unittest.TestCase):
    def test_exact_zero_is_immediate_before_death_drain(self):
        e, c, v = fixture()
        e.apply_direct_damage(c, v, 1226)
        self.assertEqual(v.health, 0)
        self.assertFalse(v.is_dead)
        self.assertEqual(packets(e)[-1][-1], 253)
        self.assertEqual(len(e.death_queue), 1)
        self.assertEqual(c.caster.gold, 300)
        e.advance(66)
        self.assertTrue(v.is_dead)
        self.assertEqual(v.status, 1)

    def test_overkill_preserves_signed_hp_and_252_until_death(self):
        e, c, v = fixture()
        result = e.apply_direct_damage(c, v, 1300)
        self.assertEqual((v.health, result['real_reduce']), (-74, 1226))
        self.assertEqual([r[-1] for r in packets(e)], [245])
        e.advance(66)
        self.assertEqual(packets(e)[1], [[[11, 66, 0, 7, 1300, False, False, False, True]], [[66, -74]], 252])
        self.assertEqual([r[-1] for r in packets(e)], [245, 252, 258, 248])
        self.assertEqual(v.health, 0)

    def test_same_frame_nonlethal_then_exact_lethal_flush_order(self):
        e, c, v = fixture()
        e.apply_direct_damage(c, v, 100)
        e.apply_direct_damage(c, v, 1126)
        self.assertEqual([r[-1] for r in packets(e)], [245, 253])
        e.advance(66)
        self.assertEqual([r[-1] for r in packets(e)], [245, 253, 252, 258, 248])
        self.assertEqual(packets(e)[2][1], [[66, 0]])

    def test_multiple_lethal_candidates_before_drain_not_discarded(self):
        e, c, v = fixture()
        e.apply_direct_damage(c, v, 1226)
        second = e.apply_direct_damage(c, v, 100)
        self.assertEqual((second['health'], second['real_reduce']), (-100, 0))
        self.assertEqual(len(e.death_queue), 2)
        e.advance(66)
        e.advance(132)
        self.assertEqual([r[-1] for r in packets(e)], [245, 253, 252, 258, 248, 249])
        self.assertEqual(len(e.deaths), 1)
        self.assertEqual(c.caster.gold, 338)

    def test_postdeath_and_postdelete_are_noops(self):
        e, c, v = fixture()
        lethal(e, c, v)
        for tick in (66, 132, 198):
            self.assertEqual(e.apply_direct_damage(c, v, 100)['reason'], 'already_dead')
            e.advance(tick)
        self.assertEqual([r[-1] for r in packets(e)].count(248), 1)
        self.assertEqual([r[-1] for r in packets(e)].count(249), 1)

    def test_deferred_delete_next_scheduler_tick_and_no_clock_replay(self):
        e, c, v = fixture()
        lethal(e, c, v)
        self.assertNotIn(v.guid, e.mapper_units)
        self.assertIn(v.guid, e.units)
        e.advance(66)
        self.assertIn(v.guid, e.units)
        e.advance(67)
        self.assertNotIn(v.guid, e.units)
        self.assertEqual(packets(e)[-1], [unit_ref(66), 249])
        e.advance(66)
        self.assertEqual([r[-1] for r in packets(e)].count(249), 1)

    def test_stale_death_queue_cannot_resurrect_or_pay_again(self):
        e, c, v = fixture()
        lethal(e, c, v)
        e.death_queue.extend([(c.caster, v, c)] * 2)
        e.advance(132)
        self.assertEqual((c.caster.gold, c.caster.exp, len(e.deaths)), (338, 52, 1))

    def test_repeated_controlled_event_id_applies_once(self):
        e, c, v = fixture()
        self.assertTrue(e.schedule_damage('one', 66, c, v, 100))
        self.assertFalse(e.schedule_damage('one', 66, c, v, 100))
        e.advance(66)
        self.assertFalse(e.schedule_damage('one', 132, c, v, 100))
        e.advance(132)
        self.assertEqual(v.health, 1126)

    def test_scheduled_unsupported_state_has_explicit_result(self):
        e, c, v = fixture()
        e.schedule_damage('bad', 66, c, v, 1226)
        v.fatal_proxy = True
        e.advance(66)
        self.assertTrue(e.results[0]['rejected'])
        self.assertEqual((v.health, c.caster.gold), (1226, 300))


class RewardTests(unittest.TestCase):
    def test_exact_258_248_flags_and_guid_string_reward_maps(self):
        e, c, v = fixture()
        lethal(e, c, v)
        rows = packets(e)
        self.assertEqual(rows[-2], [unit_ref(11), 52, 52, 258])
        self.assertEqual(rows[-1], [unit_ref(11), unit_ref(66), False,
            {b'11': [[338, 338], 38]}, {b'11': 52}, True, False, False, False, 248])
        self.assertEqual(e.deaths[0]['assists'], [])
        self.assertEqual((v.immediate_source, v.exclusive_owner, v.credited_killer), (11, 11, 11))

    def test_reward_sync_gold_and_both_bounty_counters_persist(self):
        e, c, v = fixture()
        sync = Sync(e.gold_rows(), combat=e)
        lethal(e, c, v)
        for tick in (1000, 2000, 3000):
            rows = unpack(sync.update(1000, tick, 1))[1]
            self.assertEqual(rows[0], [11, 33800, 33800, 3800, 0])
            self.assertEqual(rows[1], [12, 30000, 30000, 0, 0])
            self.assertEqual(rows[-1], [20, 30000, 30000, 0, 3800])
        self.assertEqual((c.caster.exp, c.caster.total_exp), (52, 52))
        self.assertFalse(e.snapshot()['persisted'])

    def test_reward_preconditions_fail_before_any_hp_mutation(self):
        for flag in ('support_equipment', 'reward_proxy', 'chengjie_penalty'):
            e, c, v = fixture()
            setattr(c.caster, flag, True)
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)
            self.assertEqual(v.health, 1226)
        for name, value in [('reward_proxy', True), ('fake_dead', True), ('level', 1)]:
            e, c, v = fixture()
            setattr(v, name, value)
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)

    def test_nonempty_exp_pool_and_hero_level_transition_rejected(self):
        for attr in ('pool', 'level', 'exp', 'settlement'):
            e, c, v = fixture()
            if attr == 'pool': e.exp_soldier_pool[1] = 1
            elif attr == 'level': c.caster.level = 2
            elif attr == 'exp': c.caster.exp = 128
            else: e.settlement_salary = False
            with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)

    def test_nearby_second_recipient_rejected_at_source_center_distance(self):
        e, c, v = fixture()
        e.heroes[12].x, e.heroes[12].z = 103, 0
        with self.assertRaisesRegex(UnsupportedCombat, 'multi-recipient'): e.apply_direct_damage(c, v, 100)
        e.heroes[12].x = 103.01
        self.assertTrue(e.apply_direct_damage(c, v, 100)['applied'])

    def test_soldier_only_statistics_and_one_mapper_release(self):
        e, c, v = fixture()
        lethal(e, c, v)
        e.advance(132)
        self.assertEqual((c.caster.kill_soldier_cnt, c.caster.kill_any_unit_cnt), (1, 1))
        self.assertTrue(e.deaths[0]['mapper_removed'])
        self.assertNotIn(v.guid, e.mapper_units)
        self.assertEqual(len(e.deaths), 1)


class IntegrationTests(unittest.TestCase):
    def test_gameplay_schedule_drains_in_runtime_and_sync_uses_rewards(self):
        start, startup, session, hall = moving_session()
        e = startup.world.combat
        c = e.context(start.movement.unit_guid)
        v = e.create_target(c, 0., 0., 0.)
        for key, due, base in [('a', 66, 100), ('b', 132, 100), ('c', 198, 1026)]:
            e.schedule_damage(key, due, c, v, base)
        frames = []
        for tick in (66, 132, 198, 264, 1200, 2400):
            frames.extend(start.update(session, hall, tick))
        rows = [unpack(f) for _, f in frames]
        combat_rows = [r for r in rows if r[-1] in (245, 252, 253, 258, 248, 249)]
        self.assertEqual([r[-1] for r in combat_rows], [245, 252, 252, 253, 258, 248, 249])
        self.assertEqual([r for r in rows if r[-1] == 235][-1][1][0], [11, 33800, 33800, 3800, 0])
        session.close()
        self.assertTrue(e.closed)

    def test_source_deadlines_match_independent_7e1_inventory(self):
        e = lifecycle()
        inventory = json.loads((ROOT / 'analysis/phase7e1-combat-entity-lifecycle/delay_show_inventory.json').read_text())
        self.assertEqual(dict(unpack(e.start_frame())[0]), {r['guid']: r['delay_ms'] for r in inventory})

    def test_static_collision_sources_and_masks_unchanged(self):
        pins = json.loads((ROOT / 'analysis/phase7e1-combat-entity-lifecycle/collision_source_hashes.json').read_text())
        for name, expected in pins.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)

    def test_closed_state_clears_queues_and_rejects_stale_context(self):
        e, c, v = fixture()
        e.schedule_damage('later', 10000, c, v, 100)
        e.close()
        self.assertFalse(e.heroes or e.units or e.mapper_units or e.scheduled or e.events or e.contexts)
        with self.assertRaises(UnsupportedCombat): e.apply_direct_damage(c, v, 100)
        with self.assertRaises(UnsupportedCombat): e.advance(66)

    def test_match_state_isolation(self):
        a, ca, va = fixture()
        b, cb, vb = fixture()
        lethal(a, ca, va)
        self.assertEqual((vb.health, cb.caster.gold, cb.caster.exp), (1226, 300, 0))
        self.assertEqual([r[-1] for r in packets(b)], [245])

    def test_real_paired_registration_positions_cursors_survival_and_teardown(self):
        shared, gateways = selecting_pair()
        w, _, session, hall = world_session()
        w.create_heroes(session, hall)
        w.create_buildings(session, hall)
        shared.bind_building_entities(w.buildings, STARTUP['buildings'])
        e = shared.bind_combat(w.heroes, {11, 12})
        self.assertIs(shared.bind_combat(w.heroes, {11, 12}), e)
        c = e.context(11)
        v = e.create_target(c, 0, 0, 0)
        for i, gw in enumerate(gateways):
            gw.sessions.current.gameplay = SimpleNamespace(movement=SimpleNamespace(
                unit_guid=11+i, x=-10. if not i else -300., z=0.), intro_layers=None)
        e.schedule_damage('one-kill', 66, c, v, 1226)
        shared.update_lifecycle(66, [dict(h) for h in w.heroes])
        cursor, early = e.frames_since(0)
        shared.update_lifecycle(66, [dict(h) for h in w.heroes])
        self.assertEqual(len(e.deaths), 1)
        self.assertEqual((e.heroes[11].x, e.heroes[12].x), (-10., -300.))
        shared.update_lifecycle(132, [dict(h) for h in w.heroes])
        end, tail = e.frames_since(cursor)
        _, delayed = e.frames_since(0)
        self.assertEqual([unpack(f) for _, f in early+tail], [unpack(f) for _, f in delayed])
        self.assertEqual(e.frames_since(end)[1], [])
        self.assertEqual([unpack(f)[-1] for _, f in delayed], [245, 253, 258, 248, 249])
        shared.disconnect_gateway(gateways[0], None)
        self.assertFalse(e.closed)
        shared.update_lifecycle(198, [dict(h) for h in w.heroes])
        self.assertEqual((e.heroes[11].x, e.heroes[11].gold), (-10., 338))
        shared.disconnect_gateway(gateways[1], None)
        self.assertTrue(e.closed)
        self.assertIsNone(shared.combat)
        self.assertFalse(e.events or e.units or e.contexts)

    def test_frames_are_delivered_after_locks_released(self):
        e, c, v = fixture()
        lethal(e, c, v)
        _, frames = e.frames_since(0)
        self.assertFalse(e.lock._is_owned())
        self.assertTrue(frames)


if __name__ == '__main__':
    unittest.main()
