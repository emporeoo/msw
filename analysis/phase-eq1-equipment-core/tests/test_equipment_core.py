"""EQ-1 assertions live outside owner-protected historical test paths."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
import sys

import msgpack

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.tests.test_movement import moving_session
from server.combat_gateway.tests.test_phase7f2_attack import request
from server.combat_gateway.tests.test_selection_accept import unpack

PHASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PHASE))


def fixture():
    start, startup, session, hall = moving_session()
    combat = startup.world.combat
    combat.heroes[11].gold = 10000.5
    return start, combat, session, hall


def send(start, session, hall, opcode, arg, ref=None):
    return start.receive(request(unit_ref(11) if ref is None else ref, arg, opcode), session, hall)[0]


def notices(combat):
    return [unpack(frame) for _, frame in combat.events]


class EquipmentTests(unittest.TestCase):
    def test_actual_paired_gateways_share_equipment_and_deliver_to_each_owner(self):
        from server.combat_gateway.tests.test_phase7g2a_runtime import paired, clock
        shared, gateways, _, logs = paired()
        first, second = gateways
        session = first.sessions.current
        start = session.gameplay
        combat = session.startup.world.combat
        self.assertIs(second.sessions.current.startup.world.combat, combat)
        self.assertTrue(start.receive(request(unit_ref(11), 1001, 496), session, first.hall)[0]['applied'])
        with clock(66):
            first.update_gameplay()
            second.update_gameplay()
        rows = [[row[2] for row in log if row[2][-1] in (265, 261)] for log in logs]
        self.assertEqual(rows[0], rows[1])
        self.assertEqual([row[-1] for row in rows[0]], [265, 261])
        self.assertEqual(combat.equipment.slots(12), [None] * 6)
        other = second.sessions.current
        self.assertFalse(other.gameplay.receive(request(unit_ref(11), 1001, 496), other, second.hall)[0]['applied'])

    def test_malformed_shapes_are_atomic_and_do_not_emit(self):
        start, combat, session, hall = fixture()
        for values in ((496,), (unit_ref(11), 1001, None, 496), (unit_ref(11), 497), (None, 1001, 496)):
            self.assertFalse(start.receive(request(*values), session, hall)[0]['applied'])
            self.assertEqual(combat.events, [])
            self.assertEqual(combat.equipment.slots(11), [None] * 6)

    def test_source_projection_and_receiver_oracle(self):
        from extract_equipment import encoded
        from wire_oracle import validate
        self.assertEqual(encoded(), (PHASE / 'equipment-derived.json').read_bytes())
        self.assertEqual(encoded(), (PHASE.parents[1] / 'server/combat_gateway/equipment_data.json').read_bytes())
        start, combat, session, hall = fixture()
        for item in (1001, 1004, 1029, 1030, 1027, 1031, 1011):
            send(start, session, hall, 496, item)
        combat.economy.flush_mods()
        for values in notices(combat):
            self.assertTrue(validate(values))

    def test_actual_melee_after_equipment_uses_authoritative_attack(self):
        from server.combat_gateway.tests.test_phase7f2_attack import attack_fixture, start_attack
        for items, damage in (((), 100), ((1001,), 120), ((1001, 1004), 180)):
            engine, hero, victim, movement = attack_fixture()
            hero.gold = 10000
            for item in items:
                self.assertTrue(engine.equipment.apply(movement, 496, unit_ref(11), item)['applied'])
            start_attack(engine, victim, movement)
            engine.advance(333)
            self.assertEqual(victim.health, 1226 - damage)
            self.assertTrue(hero.attributes.matches(hero))

    def test_armor_reduces_existing_hero_melee_damage(self):
        from server.combat_gateway.basic_attack import physical_damage
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        enemy = combat.heroes[16]
        before = physical_damage(enemy, hero)
        send(start, session, hall, 496, 1027)
        after = physical_damage(enemy, hero)
        self.assertEqual(after, int(enemy.attack_damage * 500 / (500 + hero.armor)))
        self.assertLess(after, before)

    def test_equipment_survives_level_up_and_salary(self):
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        send(start, session, hall, 496, 1001)
        combat.economy.add_unit_exp(hero, 180)
        self.assertAlmostEqual(hero.attack_damage, 126.48)
        self.assertTrue(hero.attributes.matches(hero))
        self.assertEqual(combat.equipment.slots(11)[0], 1001)

    def test_over_and_unregistered_lane_refuse_without_mutation(self):
        start, combat, session, hall = fixture()
        start.runtime.unregister_lane(11)
        self.assertFalse(send(start, session, hall, 496, 1001)['applied'])
        self.assertEqual(combat.events, [])
        start.match_end.is_gameover = True
        self.assertFalse(combat.equipment.apply(start.movement, 496, unit_ref(11), 1001)['applied'])
        self.assertEqual(combat.events, [])

    def test_hp_death_energy_cap_and_multi_component_credit(self):
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        hero.death_energy = 100
        send(start, session, hall, 496, 1029)
        self.assertEqual(hero.health, hero.max_health - 100)
        send(start, session, hall, 496, 1001)
        before = hero.gold
        mark = len(combat.events)
        send(start, session, hall, 496, 1011)
        self.assertEqual(hero.gold, before - 265)
        self.assertEqual(combat.equipment.slots(11), [1011] + [None] * 5)
        self.assertEqual(notices(combat)[-1][1], [0, 1])
        self.assertEqual([v[-1] for v in notices(combat)[mark:]], [255, 255, 265])
    def test_buy_compose_sell_and_exact_notice_types(self):
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        hero.gold = 1000.5
        self.assertTrue(send(start, session, hall, 496, 1001)['applied'])
        self.assertEqual((hero.gold, hero.attack_damage), (765.5, 120))
        self.assertEqual(notices(combat)[-1], [unit_ref(11), [], 765, 1001, 0, [], 265])
        combat.economy.flush_mods()
        self.assertEqual(notices(combat)[-1], [[[11, [[1, [100000, 120000]]]]], 261])
        self.assertTrue(send(start, session, hall, 496, 1004)['applied'])
        self.assertEqual((hero.gold, hero.attack_damage), (135.5, 180))
        self.assertEqual(notices(combat)[-1], [unit_ref(11), [0], 135, 1004, 0, [], 265])
        self.assertTrue(send(start, session, hall, 497, 0)['applied'])
        self.assertEqual((hero.gold, hero.attack_damage), (654.5, 100))
        self.assertEqual(notices(combat)[-1], [unit_ref(11), [0], 654.5, 0, -1, [], 265])
        self.assertEqual(combat.equipment.slots(11), [None] * 6)
        self.assertEqual(hero.total_gold, 300)
        combat.economy.flush_mods()
        self.assertEqual(notices(combat)[-1], [[[11, [[1, 100000]]]], 261])

    def test_hp_composition_scales_each_step_and_batches_mods(self):
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        base = hero.max_health
        hero.health = base / 2
        for item, hp in ((1029, 300), (1030, 760)):
            mark = len(combat.events)
            self.assertTrue(send(start, session, hall, 496, item)['applied'])
            self.assertEqual(hero.max_health, base + hp)
            self.assertAlmostEqual(hero.health, (base + hp) / 2)
            rows = notices(combat)[mark:]
            self.assertEqual([v[-1] for v in rows], ([255] if item == 1029 else [255, 255]) + [265])
            self.assertTrue(all(v[2] is True for v in rows[:-1]))
        self.assertEqual(combat.equipment.slots(11), [1030] + [None] * 5)
        combat.economy.flush_mods()
        self.assertEqual([v[-1] for v in notices(combat)].count(261), 1)
        send(start, session, hall, 497, 0)
        self.assertAlmostEqual(hero.health, base / 2)
        self.assertEqual(hero.max_health, base)

    def test_armor_and_multi_attribute_composition(self):
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        armor = hero.armor
        for item in (1027, 1031):
            self.assertTrue(send(start, session, hall, 496, item)['applied'])
        self.assertEqual(hero.armor, armor + 120)
        for item in (1001, 1029, 1011):
            self.assertTrue(send(start, session, hall, 496, item)['applied'])
        self.assertEqual(combat.equipment.slots(11), [1031, 1011, None, None, None, None])
        self.assertEqual(hero.attack_damage, 135)
        self.assertEqual(hero.max_health, 2140 + 400)

    def test_six_slots_duplicates_composition_and_no_double_credit(self):
        start, combat, session, hall = fixture()
        for _ in range(6):
            self.assertTrue(send(start, session, hall, 496, 1001)['applied'])
        before = combat.heroes[11].gold
        self.assertFalse(send(start, session, hall, 496, 1027)['applied'])
        self.assertEqual(combat.heroes[11].gold, before)
        self.assertTrue(send(start, session, hall, 496, 1004)['applied'])
        self.assertEqual(combat.equipment.slots(11), [1004] + [1001] * 5)
        self.assertEqual(combat.heroes[11].gold, before - 630)
        self.assertEqual(combat.heroes[11].attack_damage, 280)

    def test_refusals_leave_gameplay_and_journal_identical(self):
        start, combat, session, hall = fixture()
        for opcode, arg in [(496, x) for x in (-1, 0, True, 10**100, 1002, 2000, 1159, '1001', [], None)] + [(497, x) for x in (-1, 6, True, 10**100, '0', None, 0)]:
            before = (deepcopy(combat.snapshot()), deepcopy(combat.equipment.slots(11)), list(combat.events), deepcopy(combat.economy.mod_queue))
            # Oversized integers cannot exist in MessagePack, so test the component directly.
            if type(arg) is int and arg > 2**64 - 1:
                applied = combat.equipment.apply(start.movement, opcode, unit_ref(11), arg)['applied']
            else:
                applied = send(start, session, hall, opcode, arg)['applied']
            self.assertFalse(applied, (opcode, arg))
            self.assertEqual((combat.snapshot(), combat.equipment.slots(11), combat.events, combat.economy.mod_queue), before)

    def test_foreign_stale_null_owner_and_insufficient_gold(self):
        start, combat, session, hall = fixture()
        for ref in (unit_ref(12), unit_ref(999999), 11, None):
            before = deepcopy(combat.snapshot())
            result = combat.equipment.apply(start.movement, 496, ref, 1001)
            self.assertFalse(result['applied'])
            self.assertEqual(combat.snapshot(), before)
        owner = deepcopy(start.movement)
        self.assertFalse(combat.equipment.apply(owner, 496, unit_ref(11), 1001)['applied'])
        combat.heroes[11].gold = 234.99
        self.assertFalse(send(start, session, hall, 496, 1001)['applied'])
        self.assertEqual(combat.equipment.slots(11), [None] * 6)

    def test_bans_forbid_and_unsupported_effects(self):
        start, combat, session, hall = fixture()
        state = combat.equipment.inventories[11]
        state.banned = (1001,)
        self.assertFalse(send(start, session, hall, 496, 1001)['applied'])
        state.banned = ()
        state.forbid_buy = True
        self.assertFalse(send(start, session, hall, 496, 1001)['applied'])
        state.forbid_buy = False
        state.forbid_effect = [1]
        self.assertFalse(send(start, session, hall, 496, 1001)['applied'])
        self.assertEqual(combat.events, [])

    def test_dead_purchase_allowed_without_healing(self):
        start, combat, session, hall = fixture()
        hero = combat.heroes[11]
        hero.is_dead, hero.health = True, 0
        self.assertTrue(send(start, session, hall, 496, 1029)['applied'])
        self.assertEqual(hero.health, 0)
        self.assertEqual([v[-1] for v in notices(combat)], [265])
        self.assertTrue(send(start, session, hall, 497, 0)['applied'])

    def test_concurrent_buys_and_empty_sell_are_serialized(self):
        start, combat, session, hall = fixture()
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: combat.equipment.apply(start.movement, 496, unit_ref(11), 1001), range(12)))
        self.assertEqual(sum(r['applied'] for r in results), 6)
        self.assertEqual(combat.heroes[11].gold, 10000.5 - 6 * 235)
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: combat.equipment.apply(start.movement, 497, unit_ref(11), 0), range(12)))
        self.assertEqual(sum(r['applied'] for r in results), 1)

    def test_both_factions_receive_ordered_equipment_and_stat_frames(self):
        start, combat, session, hall = fixture()
        send(start, session, hall, 496, 1001)
        start.runtime.advance_to(66)
        first = start.runtime.drain(0, 1, 11)[1]
        enemy = start.runtime.drain(0, 2, 16)[1]
        a = [(n, f.encode()) for n, f in first if unpack(f)[-1] in (265, 261)]
        b = [(n, f.encode()) for n, f in enemy if unpack(f)[-1] in (265, 261)]
        self.assertEqual(a, b)
        self.assertEqual([n for n, _ in a], ['NotifyModifyEquipment', 'NotifyCombineUnitMod'])

    def test_result_slots_copy_and_close_release(self):
        start, combat, session, hall = fixture()
        send(start, session, hall, 496, 1001)
        result = start.match_end.build_result(1000, 1)
        human = next(row for row in result['hero_data'].values() if row['hero_guid'] == 11)
        self.assertEqual(human['equipments'], [1001] + [None] * 5)
        send(start, session, hall, 497, 0)
        self.assertEqual(human['equipments'], [1001] + [None] * 5)
        equipment, movement = combat.equipment, start.movement
        combat.close()
        self.assertEqual(equipment.inventories, {})
        self.assertFalse(equipment.apply(movement, 496, unit_ref(11), 1001)['applied'])
        _, other, _, _ = fixture()
        self.assertEqual(other.equipment.slots(11), [None] * 6)
