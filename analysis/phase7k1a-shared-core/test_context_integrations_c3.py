"""Damage options through authoritative soldier and structure lifecycle owners."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_nonhero_spell_damage import NonheroDamage
from test_final_damage_impl2 import FinalDamage


class VictimOptions(unittest.TestCase):
    setUp = NonheroDamage.setUp
    tearDown = NonheroDamage.tearDown
    soldier = NonheroDamage.soldier

    def deal(self, victim, **options):
        return self.damage.deal_damage(dict(type=2, base=100000000, is_dot=True),
            self.hero, self.spell, [victim], **options)

    def test_dot_soldier_death_keeps_once_only_rewards_and_wire_options(self):
        soldier = self.soldier()
        self.deal(soldier, is_debuff=True, show_text=False)
        self.assertFalse(self.combat.damage_batch[-1][6])
        self.assertFalse(self.combat.damage_batch[-1][8])
        self.assertNotIn('NotifyVisionBlown', [name for name, _ in self.combat.events])
        self.combat._drain_deaths()
        self.assertTrue(soldier.is_dead)
        self.assertEqual(self.hero.kill_soldier_cnt, 1)
        before = self.hero.gold
        self.deal(soldier)
        self.combat._drain_deaths()
        self.assertEqual(self.hero.gold, before)

    def test_nonlethal_dot_direct_kill_stops_at_one_and_retains_wave_owner(self):
        soldier = self.soldier()
        soldier.health = 10
        self.deal(soldier, make_death=False)
        self.combat._drain_deaths()
        self.assertEqual(soldier.health, 1)
        self.assertFalse(soldier.is_dead)
        self.assertIn(soldier.guid, self.combat.soldier_ai.states)
        self.assertEqual(self.hero.kill_soldier_cnt, 0)

    def test_nonlethal_dot_building_keeps_structure_and_reward_state(self):
        target = self.combat.towers.target(24)
        target.health = 1
        before = self.hero.gold, self.hero.destroy_building_count
        self.deal(target, make_death=False, show_text=False)
        self.combat._drain_deaths()
        self.assertEqual(target.health, 1)
        self.assertFalse(target.is_dead)
        self.assertEqual((self.hero.gold, self.hero.destroy_building_count), before)
        self.assertTrue(self.combat.towers._pre_die_list(25))

    def test_lethal_dot_building_uses_existing_structure_reward_owner(self):
        target = self.combat.towers.target(24)
        target.health = 1
        self.deal(target)
        self.combat._drain_deaths()
        self.assertTrue(target.is_dead)
        self.assertEqual(self.hero.destroy_building_count, 1)
        self.assertFalse(self.combat.towers._pre_die_list(25))


class HeroOptions(unittest.TestCase):
    setUp = FinalDamage.setUp

    def test_nonlethal_option_does_not_enter_unsupported_hero_death_branch(self):
        self.victim.health = 10
        self.victim.fake_dead = True
        self.damage.deal_damage(dict(type=3, base=100), self.attacker,
                                self.spell, [self.victim], make_death=False)
        self.assertEqual(self.victim.health, 1)
        self.assertFalse(self.combat.death_queue)


del NonheroDamage, FinalDamage

if __name__ == '__main__':
    unittest.main()
