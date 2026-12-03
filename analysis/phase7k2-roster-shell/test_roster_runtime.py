"""All91 offline pre-passive states; attack and complete K0 coverage remain open."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.combat_damage import CombatDamage, UnsupportedCombat
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway.hero_attributes import HeroAttributes
from server.combat_gateway.match_economy import CODES

DATA = json.loads((HERE / 'roster_templates_v2.json').read_text())


def combat_for(ids, *, enabled=True):
    heroes = [dict(guid=11 + i, unit_id=hid, actor_guid=i + 1, faction=1 if i == 0 else 2,
                   x=0., z=float(i * 10)) for i, hid in enumerate(ids)]
    return CombatDamage(heroes, {row['guid'] for row in heroes}, RuntimeGuids(), roster_shells=enabled)


class RosterRuntime(unittest.TestCase):
    def setUp(self):
        self.combat = combat_for(DATA['accepted_heroes'])

    def tearDown(self):
        self.combat.close()

    def test_every_source_birth_state_and_auto_learned_slot(self):
        for hero in self.combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                row = DATA['heroes'][str(hero.unit_id)]
                self.assertEqual((hero.level, hero.gold, hero.total_gold, hero.exp), (1, 300, 300, 0))
                self.assertEqual(hero.health, hero.max_health)
                self.assertEqual(hero.mana, hero.max_mana)
                self.assertEqual(hero.resource, 0 if hero.res_type in (4, 6) else hero.max_res)
                self.assertEqual(hero.current_atk1, row['basic_attack']['spell_id'] or 0)
                self.assertEqual(hero.model_radius, row['model_radius'])
                self.assertTrue(hero.attributes.matches(hero))
                for slot, spell in row['spells'].items():
                    if spell['need_lv'] is not None:
                        self.assertEqual(hero.spell_lv_dict[slot], int(spell['need_lv'] == 0))
                self.assertIsNone(self.combat.kits)

    def test_existing_levelup_pipeline_reaches_source_max_stats_for_every_hero(self):
        for hero in self.combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                self.combat.economy.add_unit_exp(hero, 10 ** 8)
                expected = HeroAttributes.from_row(DATA['heroes'][str(hero.unit_id)], 18, CODES)
                self.assertEqual(hero.level, 18)
                self.assertEqual(hero.attributes.mods, expected.mods)
                self.assertEqual(hero.spell_point, 18)
                self.assertTrue(hero.attributes.matches(hero))
                self.assertEqual(hero.health, hero.max_health)
        self.combat.economy.flush_mods()
        self.assertFalse(self.combat.economy.mod_queue)

    def test_regen_uses_each_source_resource_type_without_invented_mana(self):
        previous = {}
        for hero in self.combat.heroes.values():
            hero.health = max(0, hero.max_health - 100)
            hero.mana = max(0, hero.max_mana - 50)
            hero.resource = max(0, hero.max_res - 50)
            previous[hero.guid] = (hero.health, hero.mana, hero.resource)
        self.combat.economy.regen(5000)
        for hero in self.combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                health, mana, resource = previous[hero.guid]
                attr = hero.attributes
                self.assertEqual(hero.health, min(hero.max_health, health + attr.effective('health_regen')))
                self.assertEqual(hero.mana, min(hero.max_mana, mana + attr.effective('mana_regen'))
                                 if hero.res_type == 1 else mana)
                self.assertEqual(hero.resource, min(hero.max_res, resource + attr.effective('res_regen'))
                                 if hero.res_type not in (0, 1) else resource)

    def test_respawn_reset_preserves_nonenergy_resource_and_restores_energy(self):
        for hero in self.combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                hero.health = hero.mana = 0
                hero.resource = hero.max_res / 2
                hero.is_dead = True
                self.combat._reborn_unit(hero.guid)
                self.assertFalse(hero.is_dead)
                self.assertEqual(hero.health, hero.max_health)
                self.assertEqual(hero.mana, hero.max_mana)
                self.assertEqual(hero.resource, hero.max_res if hero.res_type == 2 else hero.max_res / 2)
                self.assertEqual(len(hero.pos_snapshot), 1)

    def test_unported_attack_consumers_refuse_casters_and_targets(self):
        captain = next(h for h in self.combat.heroes.values() if h.unit_id == 1001)
        target = next(h for h in self.combat.heroes.values() if h.unit_id == 1094)
        for caster, victim in ((target, captain), (captain, target)):
            with self.assertRaises(UnsupportedCombat):
                self.combat.attacks.validate(caster, victim)

    def test_roster_is_internal_optin_and_unknown_templates_refuse(self):
        with self.assertRaises(UnsupportedCombat):
            combat_for([1094], enabled=False)
        with self.assertRaises(UnsupportedCombat):
            combat_for([999999])
        self.assertEqual(len(self.combat.heroes), 91)
        self.assertEqual(self.combat.heroes[11].current_atk1, 100101)


if __name__ == '__main__':
    unittest.main()
