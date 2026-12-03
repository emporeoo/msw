"""Independent incoming-review probes for source DoModifyHealth observer boundaries."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
import test_nonhero_spell_damage as nonhero_fixture
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage


class PostDamageReview(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.attacker = self.combat.heroes[16]
        self.victim = self.combat.heroes[11]
        self.spell = Spell(100121, 'spl2', 999)
        self.seen = []
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_DAMAGE', 'review',
                            lambda **args: self.seen.append(args))

    def tearDown(self):
        self.combat.close()

    def hit(self, damage):
        KitDamage(self.core).deal_damage(dict(type=3, base=damage), self.attacker,
                                        self.spell, [self.victim])

    def test_lethal_hit_publishes_before_death_drain(self):
        self.victim.health = 1
        self.hit(10)
        self.assertEqual(self.victim.health, 0)
        self.assertEqual(len(self.seen), 1)
        self.assertFalse(self.victim.is_dead)
        self.assertEqual(self.seen[0]['event_real_damage'], 10)

    def test_immune_floor_does_not_replace_resolved_damage_with_hp_loss(self):
        self.victim.immune_health_pct = .3
        self.victim.health = self.victim.max_health * .3 + 1
        self.hit(100)
        self.assertEqual(self.seen[0]['event_real_damage'], 100)

    def test_attacker_observes_soldier_hit(self):
        fixture = nonhero_fixture.NonheroDamage()
        fixture.setUp()
        try:
            seen = []
            core = fixture.combat.kits
            core.subscribe(core.heroes[11], 'ON_MAKE_DAMAGE', 'review',
                           lambda **args: seen.append(args))
            soldier = fixture.soldier()
            fixture.hit(soldier, kind=3, base=10)
            self.assertEqual(len(seen), 1)
            self.assertIs(seen[0]['event_target'], soldier)
        finally:
            fixture.tearDown()

    def test_attacker_observes_building_hit(self):
        fixture = nonhero_fixture.NonheroDamage()
        fixture.setUp()
        try:
            seen = []
            core = fixture.combat.kits
            core.subscribe(core.heroes[11], 'ON_MAKE_DAMAGE', 'review',
                           lambda **args: seen.append(args))
            tower = fixture.combat.towers.target(24)
            made, _ = fixture.hit(tower, kind=3, base=10)
            self.assertEqual(len(seen), 1)
            self.assertIs(seen[0]['event_target'], tower)
            self.assertEqual(seen[0]['event_real_damage'], made)
        finally:
            fixture.tearDown()

    def test_critical_origin_and_resolved_damage_are_distinct(self):
        KitDamage(self.core).deal_damage(dict(type=1, base=100), self.attacker,
                                        self.spell, [self.victim], force_crit=True)
        args = self.seen[0]
        self.assertTrue(args['event_is_crit'])
        self.assertEqual(args['event_origin_damage'], 100)
        armor = self.victim.attributes.effective('phy_armor')
        self.assertEqual(args['event_real_damage'], int(200 * 500 / (500 + armor)))

    def test_lethal_addition_publishes_only_addition_before_death(self):
        addition = []
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_ADDITION_DAMAGE', 'review',
                            lambda **args: addition.append(args))
        self.victim.health = 1
        KitDamage(self.core).deal_damage(dict(type=3, base=10), self.attacker,
                                        self.spell, [self.victim], sub_type=5)
        self.assertFalse(self.seen)
        self.assertEqual(len(addition), 1)
        self.assertEqual(addition[0]['event_real_damage'], 10)
        self.assertEqual(addition[0]['event_sub_type'], 5)
        self.assertFalse(self.victim.is_dead)


if __name__ == '__main__':
    unittest.main()
