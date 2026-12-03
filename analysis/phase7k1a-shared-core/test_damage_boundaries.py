"""DoModifyHealth cross-space boundary and registered spell/cure participants."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat


class DamageBoundaries(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.damage = KitDamage(self.combat.kits)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def test_cross_space_keeps_action_calculation_but_no_health_vision_or_death(self):
        self.victim.in_different_space = 1
        self.victim.health = 10
        before = self.victim.health, len(self.combat.events), self.hero.damage_made
        made, origin = self.damage.deal_damage(dict(type=3, base=100), self.hero, self.spell, [self.victim])
        self.assertEqual((made, origin), (100, 100))
        self.assertEqual((self.victim.health, len(self.combat.events), self.hero.damage_made), before)
        self.assertEqual((self.combat.death_queue, self.combat.contexts, self.combat.damage_batch), ([], {}, []))

    def test_same_nonzero_space_applies_without_structural_layer_gate(self):
        self.hero.in_different_space = self.victim.in_different_space = 1
        self.hero.layer, self.victim.layer = 2, 3
        before = self.victim.health
        made, _ = self.damage.deal_damage(dict(type=3, base=10), self.hero, self.spell, [self.victim])
        self.assertEqual((made, before - self.victim.health), (10, 10))

    def test_foreign_hero_copy_refuses_damage_or_cure_before_mutation(self):
        for foreign in (replace(self.hero), replace(self.victim)):
            before = self.hero.health, self.victim.health, len(self.combat.events), self.combat.kits.random.draws
            args = (foreign, self.victim) if foreign.guid == self.hero.guid else (self.hero, foreign)
            with self.assertRaises(UnsupportedCombat):
                self.damage.deal_damage(dict(type=3, base=100), args[0], self.spell, [args[1]])
            with self.assertRaises(UnsupportedCombat):
                self.damage.deal_cure(dict(type=5, base=100, cure_can_crit=True), args[0], self.spell, [args[1]])
            self.assertEqual((self.hero.health, self.victim.health, len(self.combat.events), self.combat.kits.random.draws), before)

    def test_unported_tower_immunity_refuses_numeric_path(self):
        self.hero.immune_tower = True
        towers = self.combat.towers
        protos = towers.spell_row(24)['damage']
        with self.assertRaises(UnsupportedCombat):
            towers.tower_damage(towers.spells[24], self.hero, protos[4], protos[5], 1)

    def test_registered_identity_or_cached_attribute_drift_refuses_before_health(self):
        for field in ('unit_id', 'attack_damage'):
            original = getattr(self.victim, field)
            before = self.victim.health, len(self.combat.events)
            setattr(self.victim, field, original + 1)
            try:
                with self.assertRaises(UnsupportedCombat):
                    self.damage.deal_damage(dict(type=3, base=10), self.hero, self.spell, [self.victim])
                self.assertEqual((self.victim.health, len(self.combat.events)), before)
            finally:
                setattr(self.victim, field, original)


if __name__ == '__main__':
    unittest.main()
