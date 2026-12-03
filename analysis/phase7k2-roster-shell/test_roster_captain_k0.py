"""Captain America K0 integration candidate; no K1, live or passive-kit claim."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'analysis/phase7k1a-shared-core'))
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.hero_attributes import HeroAttributes
from server.combat_gateway.match_economy import CODES
from server.combat_gateway.movement import Movement
from server.combat_gateway.combat_damage import CombatDamage
from server.combat_gateway.match_runtime import MatchRuntime
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway import kit_input
from server.combat_gateway.tests.test_phase7h1_hero_death import hero_rows, StubLifecycle
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, stop, at
from test_kit_core_v2 import request

ROSTER = json.loads(Path(__file__).with_name('roster_templates_v2.json').read_text())


class CaptainK0(unittest.TestCase):
    def test_registered_birth_max_level_regen_attack_death_reborn_buy_sell(self):
        rows, humans = hero_rows(victim_position=(20., -10.), extra_human={16})
        combat = CombatDamage(rows, humans, RuntimeGuids(), roster_shells=True)
        runtime = MatchRuntime(combat, 0, lifecycle=StubLifecycle(), gold_rows=combat.gold_rows())
        combat.runtime = runtime
        hero, enemy = combat.heroes[11], combat.heroes[16]
        movement = Movement(11, hero.actor_guid, hero.x, hero.z, 36)
        combat.attacks.bind_owner(movement)
        runtime.register_lane(movement, hero.faction)
        try:
            combat.enable_kits()
            row = ROSTER['heroes']['1001']
            self.assertIs(combat.heroes[11], hero)
            self.assertEqual((hero.level, hero.health, hero.mana, hero.resource),
                             tuple(row['initial'][key] for key in ('level', 'health', 'mana', 'resource')))
            self.assertEqual(hero.current_atk1, row['basic_attack']['spell_id'])
            for slot, spell in row['spells'].items():
                if spell['need_lv'] is not None:
                    self.assertEqual(hero.spell_lv_dict[slot], int(spell['need_lv'] == 0))
            self.assertIs(runtime.lanes[11].movement, movement)
            born = hero.max_health
            combat.economy.add_unit_exp(hero, 10 ** 8)
            combat.economy.add_unit_exp(enemy, 10 ** 8)
            expected = HeroAttributes.from_row(row, ROSTER['unit_max_level'], CODES)
            self.assertEqual(hero.level, 18)
            self.assertGreater(hero.max_health, born)
            self.assertEqual(hero.attributes.mods, expected.mods)
            self.assertEqual(hero.health, hero.max_health)
            self.assertTrue(hero.attributes.matches(hero))

            for slot in ('spl1', 'spl2', 'spl4'):
                while slot in hero.spell_up_lv:
                    result = kit_input.receive(request(unit_ref(11), slot, 124), movement, combat)
                    self.assertTrue(result['applied'])
                self.assertGreater(hero.spell_lv_dict[slot], 0)

            base_attack = hero.attack_damage
            initial_gold = hero.gold
            bought = combat.equipment.receive(request(unit_ref(11), 1001, 496), movement)
            self.assertTrue(bought['applied'])
            self.assertGreater(hero.attack_damage, base_attack)
            self.assertLess(hero.gold, initial_gold)
            before = enemy.health
            self.assertTrue(send_attack(combat, movement, enemy)['queued'])
            at(runtime, 1000)
            self.assertLess(enemy.health, before)
            self.assertTrue(stop(combat, movement)['applied'])
            at(runtime, 1100)

            sold = combat.equipment.receive(request(unit_ref(11), 0, 497), movement)
            self.assertTrue(sold['applied'])
            self.assertEqual(hero.attack_damage, base_attack)
            self.assertEqual(combat.equipment.slots(11), [None] * 6)
            self.assertTrue(hero.attributes.matches(hero))

            enemy_movement = Movement(16, enemy.actor_guid, enemy.x, enemy.z, 36)
            combat.attacks.bind_owner(enemy_movement)
            runtime.register_lane(enemy_movement, enemy.faction)
            self.assertTrue(send_attack(combat, enemy_movement, hero)['queued'])
            at(runtime, 2200)
            self.assertLess(hero.health, hero.max_health)
            self.assertTrue(stop(combat, enemy_movement)['applied'])
            at(runtime, 3300)
            health = hero.health
            combat.economy.modify_mana(hero, -20)
            mana = hero.mana
            at(runtime, 8300)
            self.assertGreater(hero.health, health)
            self.assertLessEqual(hero.health, hero.max_health)
            self.assertEqual(hero.res_type, 0)
            self.assertEqual(hero.mana, mana)

            self.assertTrue(send_attack(combat, enemy_movement, hero)['queued'])
            for now in range(8400, 120001, 100):
                at(runtime, now)
                if hero.is_dead:
                    break
            self.assertTrue(hero.is_dead, 'full-health normal attacks must reach real death')
            self.assertIn(hero.guid, combat.reborn)
            death_tick = combat.tick
            for now in range(death_tick + 100, death_tick + 71001, 100):
                at(runtime, now)
                if not hero.is_dead:
                    break
            self.assertFalse(hero.is_dead)
            self.assertNotIn(hero.guid, combat.reborn)
            self.assertEqual((hero.health, hero.mana), (hero.max_health, hero.max_mana))
            self.assertEqual((movement.x, movement.z), (hero.x, hero.z))
            self.assertEqual(hero.attributes.mods, expected.mods)
            self.assertTrue(hero.attributes.matches(hero))
            self.assertFalse(combat.attacks.repeat.get(hero.guid))
            self.assertIsNone(combat.kits.heroes[hero.guid].cur_spell)
            self.assertFalse(combat.kits.heroes[hero.guid].buffs)
            names = [name for _, _, name, _ in runtime.journal]
            for name in ('NotifySpellLvState', 'NotifyUnitDie', 'NotifyUnitReborn',
                         'NotifyModifyEquipment', 'NotifyPlaySpellImpl'):
                self.assertIn(name, names)
            for result in combat.attacks.results:
                self.assertFalse(result.get('rejected'), result)
                self.assertNotEqual(result['event'], 'repeat_rejected', result)
                if result['event'] == 'command':
                    self.assertIn(result['result'], ('started', 'cooldown'), result)
            self.evidence = dict(hero=1001, level=hero.level, death_tick=death_tick,
                                 reborn_tick=combat.tick, birth_health=born,
                                 max_health=hero.max_health, max_mana=hero.max_mana,
                                 res_type=hero.res_type, attack_hits=sum(
                                     row['event'] == 'hit' for row in combat.attacks.results),
                                 learned_slots={slot: hero.spell_lv_dict[slot]
                                                for slot in ('spl1', 'spl2', 'spl4')},
                                 notifications=sorted(set(names)), unsupported_refusals=0)
        finally:
            combat.close()
        self.assertTrue(combat.closed)
        self.assertFalse(combat.kits.timers)
        self.assertFalse(combat.kits.coroutines.tasks)


if __name__ == '__main__':
    unittest.main()
