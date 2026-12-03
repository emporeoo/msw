"""Captain K0 candidate through real actor creation, world birth and tower-owned death."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'analysis/phase7k1a-shared-core'))
from server.combat_gateway import kit_input
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.collision import f32
from server.combat_gateway.hero_attributes import HeroAttributes
from server.combat_gateway.hero_lifecycle import well_position
from server.combat_gateway.match_economy import CODES
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_static_world import world_session
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, stop
from server.combat_gateway.tests.test_phase7i1_tower import drive
from test_kit_core_v2 import request

ROSTER = json.loads(Path(__file__).with_name('roster_templates_v2.json').read_text())


class CaptainWorld(unittest.TestCase):
    def test_actor_birth_packets_and_same_world_k0_lifecycle(self):
        world, startup, session, hall = world_session()
        player, allocation = deepcopy(session.player), deepcopy(session.allocation)
        combat = None
        try:
            frames = world.create_heroes(session, hall, roster_shells=True)
            birth = next(unpack(frame) for name, frame in frames
                         if name == 'NotifyCreateUnit' and unpack(frame)[0] == 11)
            row = ROSTER['heroes']['1001']
            actor = startup.actors[1]
            self.assertFalse(actor.is_computer)
            self.assertEqual((actor.hero_id, actor.member_guid), (1001, session.member_guid))
            self.assertEqual((birth[0], birth[1], birth[2], birth[10], birth[-1]),
                             (11, actor.hero_id, actor.faction, actor.guid, 245))
            self.assertIn([unit_ref(11), 246], [unpack(frame) for _, frame in frames])
            world.create_buildings(session, hall)
            world.init_grasses(session, hall)
            combat = world.init_combat(session, hall)
            runtime = combat.runtime
            hero, target = combat.heroes[11], combat.heroes[16]
            initial = row['initial']
            self.assertEqual((hero.level, hero.health, hero.mana, hero.resource),
                             tuple(initial[key] for key in ('level', 'health', 'mana', 'resource')))
            self.assertEqual((birth[7][0], birth[7][2], birth[7][3], birth[7][13]),
                             (hero.level, int(hero.health * 100), hero.mana, hero.resource))
            self.assertEqual(tuple(birth[3:6]), tuple(map(f32, (hero.x, hero.z, hero.orientation))))
            self.assertEqual(birth[8][6], int(hero.max_health * 1000))
            self.assertIs(world.combat, combat)
            self.assertIs(runtime.combat, combat)
            self.assertIs(combat.towers.buildings, world.lifecycle)
            combat.enable_kits()
            movement = Movement(11, actor.guid, hero.x, hero.z, 36)
            combat.attacks.bind_owner(movement)
            runtime.register_lane(movement, hero.faction)

            def place(x, z):
                hero.x = movement.x = x
                hero.z = movement.z = z
                hero.pos_snapshot.clear()
                hero.pos_snapshot.append((x, z))

            # Reuse the historical organic-attack arena as an offline position fixture.
            place(0., -10.)
            target.x, target.z = 20., -10.
            target.pos_snapshot.clear()
            target.pos_snapshot.append((target.x, target.z))
            combat.economy.add_unit_exp(hero, 10 ** 8)
            expected = HeroAttributes.from_row(row, 18, CODES)
            self.assertEqual((hero.level, hero.attributes.mods), (18, expected.mods))
            for slot in ('spl1', 'spl2', 'spl4'):
                while slot in hero.spell_up_lv:
                    self.assertTrue(kit_input.receive(request(unit_ref(11), slot, 124),
                                                     movement, combat)['applied'])
            base_attack = hero.attack_damage
            self.assertTrue(combat.equipment.receive(request(unit_ref(11), 1001, 496), movement)['applied'])
            self.assertGreater(hero.attack_damage, base_attack)
            hp = target.health
            self.assertTrue(send_attack(combat, movement, target)['queued'])
            drive(runtime, 1000)
            self.assertLess(target.health, hp)
            self.assertTrue(stop(combat, movement)['applied'])
            drive(runtime, 2000)
            self.assertTrue(combat.equipment.receive(request(unit_ref(11), 0, 497), movement)['applied'])
            self.assertEqual(hero.attack_damage, base_attack)
            self.assertEqual(combat.equipment.slots(11), [None] * 6)

            tower = world.lifecycle.units[24]
            self.assertEqual(tower['faction'], 2)
            place(tower['x'] + 30, tower['z'])
            for now in range(2100, 20001, 100):
                drive(runtime, now)
                if hero.health < hero.max_health:
                    break
            self.assertFalse(hero.is_dead)
            self.assertLess(hero.health, hero.max_health)
            place(0., -10.)
            drive(runtime, now + 2000)
            injured = hero.health
            combat.economy.modify_mana(hero, -20)
            mana = hero.mana
            drive(runtime, now + 7000)
            self.assertGreater(hero.health, injured)
            self.assertEqual(hero.mana, mana)
            place(tower['x'] + 30, tower['z'])
            start = runtime.last_seen_ms
            for tick in range(start + 100, start + 90001, 100):
                drive(runtime, tick)
                if hero.is_dead:
                    break
            self.assertTrue(hero.is_dead)
            self.assertIn(11, combat.reborn)
            self.assertEqual((combat.deaths[-1]['killer_kind'], combat.deaths[-1]['attacker']), ('tower', 24))
            death_tick = combat.tick
            for tick in range(runtime.last_seen_ms + 100, runtime.last_seen_ms + 71001, 100):
                drive(runtime, tick)
                if not hero.is_dead:
                    break
            self.assertFalse(hero.is_dead)
            self.assertNotIn(11, combat.reborn)
            self.assertEqual((hero.x, hero.z), well_position(hero.faction))
            self.assertEqual((hero.x, hero.z), (movement.x, movement.z))
            self.assertEqual((hero.health, hero.mana), (hero.max_health, hero.max_mana))
            self.assertEqual(hero.attributes.mods, expected.mods)
            self.assertFalse(combat.kits.heroes[11].buffs)
            names = {name for _, _, name, _ in runtime.journal}
            self.assertLessEqual({'NotifyUnitDie', 'NotifyUnitReborn', 'NotifyModifyEquipment',
                                 'NotifySpellLvState', 'NotifyPlaySpellImpl'}, names)
            for result in combat.attacks.results:
                self.assertFalse(result.get('rejected'), result)
                self.assertNotEqual(result['event'], 'repeat_rejected', result)
                if result['event'] == 'command':
                    self.assertIn(result['result'], ('started', 'cooldown'), result)
            self.evidence = dict(hero=1001, source_world_birth=True, birth_opcode=245,
                                 death_tick=death_tick, reborn_tick=combat.tick,
                                 death_owner='tower24', level=hero.level,
                                 attack_hits=sum(r['event'] == 'hit' for r in combat.attacks.results))
            self.assertEqual(session.player, player)
            self.assertEqual(session.allocation, allocation)
        finally:
            session.close()
        self.assertTrue(combat.closed)
        self.assertIsNone(world.combat)
        self.assertFalse(world.heroes)
        self.assertFalse(combat.kits.timers)


if __name__ == '__main__':
    unittest.main()
