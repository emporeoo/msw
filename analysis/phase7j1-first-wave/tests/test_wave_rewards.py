"""First-wave rewards checked against explicit source formulas and decoded packets."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import ActionContext, CombatDamage, SoldierState, UnsupportedCombat
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.wave_rewards import settle, validate


def engine():
    rows = [dict(guid=11 + index, unit_id=1001, actor_guid=index + 1,
                 faction=1 if index < 5 else 2, x=500., z=500.) for index in range(10)]
    combat = CombatDamage(rows, {11}, RuntimeGuids(), waves_enabled=True)
    combat.heroes[11].x = combat.heroes[11].z = 0
    return combat


def soldier(combat, guid=100, faction=2, ranged=False):
    unit = SoldierState(guid, faction, 0., 0., 0., unit_id=4040 if ranged else 4039,
                        sub_type=41 if ranged else 42, health=0,
                        max_health=765 if ranged else 1226)
    unit.atk_spell = 204000 if ranged else 203900
    combat.units[guid] = combat.wave_units[guid] = unit
    combat.mapper_units[guid] = dict(x=0., z=0., layer=0, moving=True)
    return unit


def kill(combat, attacker, victim, spell=100101):
    context = ActionContext(attacker, spell, 1, True, False)
    victim.immediate_source = attacker.guid
    victim.exclusive_owner = attacker.guid
    victim.last_damage_spell = spell
    return settle(combat, attacker, victim, context)


def level(combat, hero, value):
    hero.level = value
    hero.attributes.grow(value)
    combat.economy._sync_derived(hero)


def die_packet(combat):
    return [unpack(frame) for name, frame in combat.events if name == 'NotifyUnitDie'][-1]


class WaveRewardsTests(unittest.TestCase):
    def test_lone_hero_last_hit_and_source_packet(self):
        combat = engine()
        hero, victim = combat.heroes[11], soldier(combat)
        self.assertTrue(kill(combat, hero, victim))
        self.assertEqual((338, 338, 52, 52, 38, 1, 1),
                         (hero.gold, hero.total_gold, hero.exp, hero.total_exp,
                          hero.cur_shangjin_gold, hero.kill_soldier_cnt, hero.kill_any_unit_cnt))
        self.assertEqual([38] * 5, [hero.cur_enemy_shangjin_gold for hero in combat.heroes.values()
                                    if hero.faction == 2])
        packet = die_packet(combat)
        self.assertEqual([unit_ref(11), unit_ref(100), False], packet[:3])
        self.assertEqual({b'11': [[338, 338], 38]}, packet[3])
        self.assertEqual({b'11': 52}, packet[4])
        self.assertEqual([True, False, False, False, 248], packet[5:])
        self.assertEqual((True, 0, 1, 11), (victim.is_dead, victim.health, victim.status, victim.credited_killer))

    def test_two_heroes_includes_computer_share_before_killer(self):
        combat = engine()
        combat.heroes[12].x = 30
        combat.heroes[12].z = 0
        kill(combat, combat.heroes[11], soldier(combat))
        self.assertFalse(combat.heroes[12].human)
        self.assertEqual((332, 313), (combat.heroes[11].gold, combat.heroes[12].gold))
        self.assertEqual((33, 33), (combat.heroes[11].exp, combat.heroes[12].exp))
        packet = die_packet(combat)
        self.assertEqual([b'12', b'11'], list(packet[3]))
        self.assertEqual({b'12': [[313, 313], 13], b'11': [[332, 332], 32]}, packet[3])

    def test_hero_killer_included_outside_radius(self):
        combat = engine()
        combat.heroes[11].x = 1000
        kill(combat, combat.heroes[11], soldier(combat))
        self.assertEqual((338, 52), (combat.heroes[11].gold, combat.heroes[11].exp))

    def test_soldier_kill_pays_24_gold_to_nearby_human(self):
        combat = engine()
        attacker, victim = soldier(combat, 101, 1), soldier(combat)
        attacker.health = 1226
        kill(combat, attacker, victim, 203900)
        self.assertEqual((324, 52, 24), (combat.heroes[11].gold, combat.heroes[11].exp,
                                       combat.heroes[11].cur_shangjin_gold))
        self.assertEqual([unit_ref(101), unit_ref(100)], die_packet(combat)[:2])
        self.assertEqual('soldier', combat.deaths[-1]['killer_kind'])

    def test_no_recipient_pools_exp_and_drops_gold(self):
        combat = engine()
        combat.heroes[11].x = 200
        attacker, victim = soldier(combat, 101, 1), soldier(combat)
        kill(combat, attacker, victim, 203900)
        self.assertEqual({1: 52, 2: 0}, combat.exp_soldier_pool)
        self.assertEqual([300] * 10, [hero.gold for hero in combat.heroes.values()])
        self.assertEqual([{}, {}], die_packet(combat)[3:5])

    def test_pool_bonus_uses_average_level_and_debits_pool(self):
        combat = engine()
        hero = combat.heroes[11]
        for other in combat.heroes.values():
            if other is not hero:
                level(combat, other, 3)
        combat.economy.calc_average_level()
        self.assertEqual(2.8, combat.economy.hero_average_level)
        combat.exp_soldier_pool[1] = 52
        kill(combat, hero, soldier(combat))
        self.assertEqual((91, 13), (hero.total_exp, combat.exp_soldier_pool[1]))
        self.assertEqual(39, combat.deaths[-1]['rewards'][0]['exp_pool_bonus'])

    def test_last_hit_pool_bonus_rounds_separate_from_base(self):
        combat = engine()
        hero = combat.heroes[11]
        combat.economy.hero_average_level = 2
        combat.exp_soldier_pool[1] = 100
        kill(combat, hero, soldier(combat, ranged=True))
        self.assertEqual(68, hero.total_exp)
        self.assertEqual(70.75, combat.exp_soldier_pool[1])
        self.assertEqual(29.25, combat.deaths[-1]['rewards'][0]['exp_pool_bonus'])

    def test_share_exp_combines_fractional_pool_before_rounding(self):
        combat = engine()
        hero = combat.heroes[11]
        combat.heroes[12].x = combat.heroes[12].z = 0
        combat.economy.hero_average_level = 2
        combat.exp_soldier_pool[1] = 100
        kill(combat, soldier(combat, 101, 1), soldier(combat, ranged=True), 203900)
        self.assertEqual((44, 44), (hero.total_exp, combat.heroes[12].total_exp))
        self.assertAlmostEqual(61.975, combat.exp_soldier_pool[1])

    def test_active_level_difference_rows_keep_high_level_reward(self):
        combat = engine()
        hero = combat.heroes[11]
        level(combat, hero, 5)
        combat.economy.calc_average_level()
        kill(combat, hero, soldier(combat))
        self.assertEqual(1, combat.deaths[-1]['rewards'][0]['exp_ratio'])
        self.assertEqual(52, hero.total_exp)

    def test_ratio_is_applied_before_pool_bonus_and_rounding(self):
        combat = engine()
        combat.economy.hero_average_level = 2
        combat.exp_soldier_pool[1] = 100
        with patch.object(combat.economy, 'level_diff_exp_ratio', return_value=0.6):
            kill(combat, combat.heroes[11], soldier(combat))
        self.assertEqual(54, combat.heroes[11].total_exp)
        self.assertAlmostEqual(76.6, combat.exp_soldier_pool[1])
        self.assertAlmostEqual(23.4, combat.deaths[-1]['rewards'][0]['exp_pool_bonus'])

    def test_tower_kill_pays_nearby_hero_and_names_tower(self):
        combat = engine()
        attacker = SimpleNamespace(guid=27, unit_id=4053, faction=1, unit_type=6,
                                   in_different_space=0)
        combat._tower_casters = {27: attacker}
        combat.towers = SimpleNamespace(buildings=SimpleNamespace(units={
            27: dict(unit_id=4053, faction=1)}))
        kill(combat, attacker, soldier(combat), 205000)
        self.assertEqual((324, 52), (combat.heroes[11].gold, combat.heroes[11].exp))
        self.assertEqual(unit_ref(27), die_packet(combat)[0])
        self.assertEqual('tower', combat.deaths[-1]['killer_kind'])

    def test_radius_103_inclusive_dead_ally_excluded(self):
        for distance, dead, expected in ((103, False, 324), (103.001, False, 300), (0, True, 300)):
            with self.subTest(distance=distance, dead=dead):
                combat = engine()
                hero = combat.heroes[11]
                hero.x, hero.z, hero.is_dead = distance, 0, dead
                kill(combat, soldier(combat, 101, 1), soldier(combat), 203900)
                self.assertEqual(expected, hero.gold)

    def test_cleanup_and_delete_are_distinct_frames(self):
        combat = engine()
        victim = soldier(combat)
        calls = []
        for name in ('soldier_ai', 'soldier_combat', 'wave_sight', 'ai_movement'):
            setattr(combat, name, SimpleNamespace(remove=lambda guid, n=name: calls.append((n, guid))))
        kill(combat, combat.heroes[11], victim)
        self.assertEqual([('soldier_ai', 100), ('soldier_combat', 100),
                          ('wave_sight', 100), ('ai_movement', 100)], calls)
        self.assertNotIn(100, combat.mapper_units)
        self.assertIn(100, combat.units)
        self.assertIn(100, combat.wave_units)
        self.assertEqual([100], combat.pending_delete)
        self.assertFalse(any(name == 'NotifyDelUnit' for name, _ in combat.events))
        self.assertFalse(kill(combat, combat.heroes[11], victim))
        self.assertEqual(338, combat.heroes[11].gold)

    def test_unknown_or_unsupported_state_refuses_without_mutation(self):
        for mutate in (lambda c, v: setattr(v, 'unit_id', 4999),
                       lambda c, v: setattr(v, 'layer', 2),
                       lambda c, v: setattr(c.heroes[12], 'support_equipment', True),
                       lambda c, v: setattr(c.heroes[11], 'actor_guid', 99),
                       lambda c, v: c.exp_soldier_pool.update({1: -1})):
            with self.subTest(mutate=mutate):
                combat = engine()
                victim = soldier(combat)
                mutate(combat, victim)
                before = (deepcopy(combat.exp_soldier_pool), [hero.gold for hero in combat.heroes.values()],
                          len(combat.events), len(combat.deaths), victim.is_dead)
                with self.assertRaises(UnsupportedCombat):
                    validate(combat, combat.heroes[11], victim)
                self.assertEqual(before, (combat.exp_soldier_pool, [hero.gold for hero in combat.heroes.values()],
                                         len(combat.events), len(combat.deaths), victim.is_dead))

    def test_damage_provenance_refuses_without_rewards(self):
        combat = engine()
        victim = soldier(combat)
        with self.assertRaisesRegex(UnsupportedCombat, 'provenance'):
            settle(combat, combat.heroes[11], victim,
                   ActionContext(combat.heroes[11], 100101, 1, True, False))
        self.assertEqual((300, False, []), (combat.heroes[11].gold, victim.is_dead, combat.pending_delete))


if __name__ == '__main__':
    unittest.main()
