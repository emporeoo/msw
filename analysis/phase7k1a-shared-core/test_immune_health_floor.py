"""``DoModifyHealth`` ``immune_health_pct`` floor through the accepted health path.

Source clamps ``health_reduce`` to the floor but ``Action_DealDamage`` still accumulates
the *unclamped* ``real_damage``, so the returned total is the pre-floor amount. These tests
pin both halves of that split. The registered-hero guard requires the cached ``max_health``
to match the authoritative attribute model, so the floor is scaled against the real maximum.
"""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage

PHYSIC = 1


class ImmuneHealthFloor(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.damage = KitDamage(self.combat.kits)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = Spell(100121, 'spl2', 999)
        self.maximum = self.victim.max_health
        self.floor = self.maximum * .3

    def tearDown(self):
        self.combat.close()

    def test_spell_damage_stops_at_the_floor_but_reports_the_unclamped_total(self):
        self.victim.immune_health_pct = .3
        self.victim.health = self.floor + 100
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=100000), self.hero, self.spell,
                                          [self.victim])
        self.assertAlmostEqual(self.victim.health, self.floor)
        # Source ``Action_DealDamage`` accumulates ``real_damage``, not ``health_reduce``.
        self.assertGreater(made, 100)

    def test_damage_below_the_floor_is_applied_in_full(self):
        self.victim.immune_health_pct = .3
        self.victim.health = self.floor + 400
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=100), self.hero, self.spell,
                                          [self.victim])
        self.assertGreater(made, 0)
        self.assertGreater(self.victim.health, self.floor)
        self.assertLess(self.victim.health, self.floor + 400)

    def test_zero_floor_is_inert(self):
        self.victim.immune_health_pct = 0
        self.victim.health = 500
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=200), self.hero, self.spell,
                                          [self.victim])
        self.assertGreater(made, 0)
        self.assertLess(self.victim.health, 500)

    def test_victim_already_below_the_floor_takes_no_health_change(self):
        self.victim.immune_health_pct = .3
        self.victim.health = self.floor - 50
        before = self.victim.health
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=100), self.hero, self.spell,
                                          [self.victim])
        # ``max(victim.health - min_health, 0)`` is 0, so health is untouched even though the
        # action still reports its computed total.
        self.assertAlmostEqual(self.victim.health, before)
        self.assertGreater(made, 0)


if __name__ == '__main__':
    unittest.main()
